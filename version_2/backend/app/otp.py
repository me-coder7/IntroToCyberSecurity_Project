"""OTP delivery and verification. Development never claims SMS delivery."""
import hmac
import logging
import math
import os
import re
import secrets
import threading
import time
from abc import ABC, abstractmethod
from fastapi import HTTPException
from requests.exceptions import RequestException
from twilio.rest import Client
from twilio.http.http_client import TwilioHttpClient
from twilio.base.exceptions import TwilioRestException, TwilioException

RESEND_SECONDS = 30


class OTPProvider(ABC):
    mode: str

    @abstractmethod
    def send(self, phone: str) -> str: ...

    @abstractmethod
    def verify(self, phone: str, reference: str, code: str) -> bool: ...


class DevelopmentOTPProvider(OTPProvider):
    mode = 'development'

    def __init__(self):
        self.pending = {}
        self.key = secrets.token_bytes(32)

    def digest(self, reference, code):
        return hmac.digest(self.key, (reference + ':' + code).encode(), 'sha256')

    def send(self, phone):
        now = time.monotonic()
        self.pending = {k: v for k, v in self.pending.items() if v['expires'] > now}
        if len(self.pending) >= 2000:
            raise HTTPException(429, 'Too many pending OTP challenges')
        reference, code = secrets.token_urlsafe(24), f'{secrets.randbelow(1000000):06d}'
        self.pending[reference] = dict(phone=phone, digest=self.digest(reference, code), expires=now+300, attempts=0)
        print(f'[DEVELOPMENT OTP — NO SMS SENT] destination=…{phone[-4:]} code={code}', flush=True)
        return reference

    def verify(self, phone, reference, code):
        item = self.pending.get(reference)
        if not item or item['expires'] <= time.monotonic() or item['phone'] != phone or item['attempts'] >= 5:
            return False
        item['attempts'] += 1
        valid = hmac.compare_digest(item['digest'], self.digest(reference, code))
        if valid or item['attempts'] >= 5:
            self.pending.pop(reference, None)
        return valid


class TwilioVerifyProvider(OTPProvider):
    mode = 'twilio'

    def __init__(self, account, token, service, client=None):
        if not re.fullmatch(r'AC[0-9a-fA-F]{32}', account) or not token or not re.fullmatch(r'VA[0-9a-fA-F]{32}', service):
            raise ValueError('Twilio mode requires TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN and TWILIO_VERIFY_SERVICE_SID')
        # A private disabled logger prevents SDK request/response logging, even if
        # the application's root logger is configured at DEBUG later.
        quiet = logging.Logger('v2.twilio.private', level=logging.CRITICAL)
        quiet.disabled, quiet.propagate = True, False
        http = TwilioHttpClient(timeout=15, max_retries=0, logger=quiet)
        self.client = client or Client(account, token, http_client=http)
        self.service = self.client.verify.v2.services(service)

    def call(self, operation, checking=False, **fields):
        try:
            return operation(**fields)
        except TwilioRestException as exc:
            # Map public codes only. Never expose/log exc.msg, uri, details or bodies.
            code, status = exc.code, exc.status
            if code == 21608:
                raise HTTPException(400, 'This Twilio trial account can send OTPs only to pre-verified phone numbers. Verify this number in the Twilio Console first.') from None
            if code == 575001:
                raise HTTPException(403, 'Twilio Verify is not available for this trial account. Check the account status in the Twilio Console.') from None
            if code == 20003 or status in (401, 403):
                raise HTTPException(503, 'Twilio authentication or permission failed. Check the backend Account SID, Auth Token and account permissions.') from None
            if checking and status == 404:
                raise HTTPException(401, 'The verification code has expired or was already used. Request a new one.') from None
            if status == 404:
                raise HTTPException(503, 'Twilio Verify Service was not found. Check the backend Verify Service SID and its account.') from None
            if code == 60202:
                raise HTTPException(429, 'Too many verification attempts. Wait, then request a new code.', headers={'Retry-After':'600'}) from None
            if code in (60203, 60212) or status == 429:
                raise HTTPException(429, 'Twilio verification limit reached. Wait before requesting another code.', headers={'Retry-After':str(600 if code == 60203 else RESEND_SECONDS)}) from None
            if code in (21211, 21614, 60200):
                raise HTTPException(422, 'Twilio rejected the phone number or SMS request. Use the correct country code and a valid mobile number.') from None
            raise HTTPException(502, 'Unable to complete SMS verification. Check Twilio Verify delivery logs, trial eligibility and destination permissions.') from None
        except (RequestException, TimeoutError, OSError):
            raise HTTPException(502, 'Unable to reach Twilio Verify. Please try again; SMS delivery has not been confirmed.') from None
        except (TwilioException, ValueError):
            raise HTTPException(502, 'Twilio Verify returned an unusable response. Please try again or check the service logs.') from None

    def send(self, phone):
        result = self.call(self.service.verifications.create, to=phone, channel='sms')
        if result.status != 'pending' or not re.fullmatch(r'VE[0-9a-fA-F]{32}', result.sid or ''):
            raise HTTPException(502, 'SMS verification was not accepted by the provider')
        logging.getLogger('uvicorn.error').info('Twilio Verify send status: pending')
        return result.sid

    def verify(self, phone, reference, code):
        # SID binds the check to this exact send, rather than another concurrent request.
        result = self.call(self.service.verification_checks.create, checking=True, verification_sid=reference, code=code)
        approved = result.status == 'approved'
        logging.getLogger('uvicorn.error').info('Twilio Verify check approved: %s', 'Yes' if approved else 'No')
        return approved


class OTPRateLimiter:
    """Single-process demo limiter; deployments need shared counters + provider limits."""
    def __init__(self):
        self.events = {}
        self.lock = threading.Lock()

    def take(self, key, limit, window, cooldown=0):
        now = time.monotonic()
        with self.lock:
            self.events = {k: v for k, v in self.events.items() if v and v[-1] > now-3600}
            rows = [t for t in self.events.get(key, []) if t > now-window]
            if len(rows) >= limit or (rows and now-rows[-1] < cooldown):
                remaining = max(rows[0]+window-now if len(rows)>=limit else 0, rows[-1]+cooldown-now if rows else 0)
                raise HTTPException(429, 'Too many OTP requests. Wait before trying again.', headers={'Retry-After':str(max(1,math.ceil(remaining)))})
            if len(self.events) >= 10000 and key not in self.events:
                raise HTTPException(429, 'OTP service busy')
            rows.append(now)
            self.events[key] = rows


def configured_provider():
    mode = os.getenv('V2_OTP_PROVIDER', 'development').lower()
    if mode == 'development':
        return DevelopmentOTPProvider()
    if mode == 'twilio':
        return TwilioVerifyProvider(os.getenv('TWILIO_ACCOUNT_SID', ''), os.getenv('TWILIO_AUTH_TOKEN', ''), os.getenv('TWILIO_VERIFY_SERVICE_SID', ''))
    raise ValueError('V2_OTP_PROVIDER must be development or twilio')


def phone_number(country_code, mobile_number):
    if not mobile_number:
        raise HTTPException(422, 'Enter your mobile number before sending an OTP')
    if not re.fullmatch(r'\+[1-9][0-9]{0,2}', country_code):
        raise HTTPException(422, 'Use a country code such as +91 and a mobile number containing digits only')
    if mobile_number.startswith('+'):
        if not mobile_number.startswith(country_code):
            raise HTTPException(422, 'The country code does not match the international phone number')
        phone = mobile_number
    elif re.fullmatch(r'[0-9]{6,14}', mobile_number):
        phone = country_code + mobile_number
    else:
        raise HTTPException(422, 'Use digits only, without spaces or punctuation, or a full +country-code number')
    if not re.fullmatch(r'\+[1-9][0-9]{7,14}', phone):
        raise HTTPException(422, 'Phone number must have 8–15 digits in international format')
    if country_code == '+91' and not re.fullmatch(r'\+91[6-9][0-9]{9}', phone):
        raise HTTPException(422, 'For India use +91 followed by the 10-digit mobile number, without a leading 0 or a repeated country code')
    return phone
