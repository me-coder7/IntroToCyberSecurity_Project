import os
import secrets
import sqlite3
import time
import threading
import logging
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from .storage import Database
from .ceremonies import Ephemeral, encode, verify_proof
from .webauthn_service import WebAuthnService
from .schemas import Handle, Ticket, Proof, DeviceVerify, DeviceProbe, Complete, Account, AccountUpdate, Rotate, DeleteAccount, LoginStart, SMSSend, SMSVerify
from .otp import configured_provider, OTPRateLimiter, phone_number, RESEND_SECONDS
from .sms_factor import configured_protector
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / '.env', override=False)

def create_app(database_path=None, webauthn_service=None, otp_provider=None, sms_protector=None):
    db = Database(database_path or os.getenv('V2_DATABASE', str(Path(__file__).resolve().parents[1] / 'data/vault.db')))
    tickets, sessions = Ephemeral(), Ephemeral()
    origin = os.getenv('V2_ORIGIN', 'http://localhost:5174')
    webauthn = webauthn_service or WebAuthnService(os.getenv('V2_RP_ID', 'localhost'), origin)
    otp = otp_provider or configured_provider()
    protector = sms_protector or configured_protector(otp, db.path)
    otp_limits, sms_lock = OTPRateLimiter(), threading.Lock()

    @asynccontextmanager
    async def lifespan(app):
        db.initialize()
        if otp.mode == 'twilio':
            logging.getLogger('uvicorn.error').info('Twilio configuration detected: Yes; Verify Service configured: Yes')
        yield

    app = FastAPI(title='Improved Password Manager V2', lifespan=lifespan)
    app.state.database, app.state.tickets, app.state.sessions = db, tickets, sessions
    app.state.otp_provider = otp
    app.add_middleware(CORSMiddleware, allow_origins=[origin], allow_methods=['GET','POST','PUT','DELETE'], allow_headers=['Authorization','Content-Type'])

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        # Do not reflect rejected request bodies, which could accidentally contain secrets.
        detail = 'Invalid request fields or unsupported version'
        if request.url.path == '/api/sms/verify': detail = 'Enter a six-digit verification code and start a valid SMS verification session.'
        elif request.url.path == '/api/sms/send': detail = 'Provide a valid country code/mobile number and SMS verification session.'
        return JSONResponse(status_code=422, content={'detail':detail})

    @app.middleware('http')
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response

    def user(uid):
        u = db.one('SELECT * FROM users WHERE id=?', (uid,))
        if not u: raise HTTPException(404, 'User not found')
        return u

    def credential(uid):
        return db.one('SELECT * FROM credentials WHERE user_id=?', (uid,))

    def auth(authorization: str = Header(default='')):
        if not authorization.startswith('Bearer '): raise HTTPException(401, 'Not authenticated')
        token = authorization[7:]
        session = sessions.get(token, 'session')
        u = user(session['uid'])
        if session['epoch'] != u['security_epoch']: raise HTTPException(401, 'Session revoked')
        return u

    def session_for(u):
        return {'token': sessions.issue('session', ttl=1800, uid=u['id'], epoch=u['security_epoch']), 'user_id': u['id'], 'handle': u['handle']}

    def response_ticket(t, record):
        return {'ticket': t, 'user_id': record['uid'], 'challenge': record['proof_challenge']}

    def new_flow(purpose, uid, **data):
        t = tickets.issue(purpose, uid=uid, proof_challenge=encode(secrets.token_bytes(32)), **data)
        return t, tickets.get(t, purpose)

    def flow(t):
        item = tickets.items.get(t)
        if not item or item['purpose'] not in ('register','recover'):
            raise HTTPException(401, 'Wrong ceremony')
        return tickets.get(t, item['purpose'])

    @app.get('/api/health')
    def health(): return {'status': 'ok', 'version': 2}

    @app.get('/api/auth/config')
    def auth_config():
        return {'otp_provider': otp.mode, 'real_sms': otp.mode == 'twilio',
                'resend_after_seconds': RESEND_SECONDS,
                'label': 'REAL SMS MODE — Twilio Verify' if otp.mode == 'twilio' else 'DEVELOPMENT OTP MODE — backend terminal only; no SMS sent'}

    def sms_flow(token):
        raw = tickets.items.get(token)
        if not raw or raw['purpose'] not in ('register', 'recover', 'login'):
            raise HTTPException(401, 'Wrong SMS ceremony')
        item = tickets.get(token, raw['purpose'])
        if item['purpose'] == 'login':
            u = user(item['uid'])
            if item.get('method') != 'sms' or u['auth_method'] not in ('sms', 'both'):
                raise HTTPException(400, 'SMS is not enabled for this login')
            if item['epoch'] != u['security_epoch']:
                raise HTTPException(409, 'Security settings changed; start again')
        return item

    @app.post('/api/sms/send')
    def sms_send(payload: SMSSend, request: Request):
        with sms_lock:
            item = sms_flow(payload.ticket)
            if item.get('sms_verified'):
                raise HTTPException(409, 'SMS already verified for this ceremony')
            if item['purpose'] == 'login':
                if payload.country_code is not None or payload.mobile_number is not None:
                    raise HTTPException(400, 'Login SMS can only use the enrolled phone; no replacement destination allowed')
                stored = db.one('SELECT * FROM sms_factors WHERE user_id=?', (item['uid'],))
                if not stored: raise HTTPException(400, 'SMS not enrolled')
                factor, phone = protector.open(item['uid'], stored['protected_factor'], stored['factor_nonce'])
            else:
                phone = phone_number(payload.country_code or '', payload.mobile_number or '')
                factor = secrets.token_bytes(32)
            ip = request.client.host if request.client else 'unknown'
            otp_limits.take(('ip-send', ip), 20, 3600)
            otp_limits.take(('phone-send', phone), 5, 3600, cooldown=RESEND_SECONDS)
            reference = otp.send(phone)
            item.update(sms_phone=phone, sms_factor=factor, sms_reference=reference,
                        sms_expires=time.monotonic()+300, sms_attempts=0)
            return {'success':True,'status':'pending','resend_after_seconds':RESEND_SECONDS,
                    'provider': otp.mode, 'real_sms': otp.mode == 'twilio', 'destination': '…'+phone[-4:],
                    'message': 'SMS verification requested from Twilio; delivery is not guaranteed.' if otp.mode == 'twilio' else 'No SMS sent. Read the random OTP in the backend development terminal.'}

    @app.post('/api/sms/verify')
    def sms_verify(payload: SMSVerify, request: Request):
        with sms_lock:
            item = sms_flow(payload.ticket)
            if item.get('sms_verified'):
                raise HTTPException(401, 'This verification code was already used. Start again.')
            if not item.get('sms_reference'):
                raise HTTPException(401, 'Request a verification code before checking it.')
            if item.get('sms_attempts', 0) >= 5:
                raise HTTPException(401, 'Too many verification attempts. Request a new code.')
            if item.get('sms_expires', 0) <= time.monotonic():
                raise HTTPException(401, 'The verification code has expired. Request a new one.')
            otp_limits.take(('ip-check', request.client.host if request.client else 'unknown'), 60, 600)
            otp_limits.take(('phone-check', item['sms_phone']), 20, 600)
            item['sms_attempts'] += 1
            if not otp.verify(item['sms_phone'], item['sms_reference'], payload.code):
                raise HTTPException(401, 'Incorrect or expired OTP')
            item['sms_verified'] = True
            factor = item['sms_factor']
            # Factor leaves the backend only after this ticket's OTP was approved.
            return {'verified': True, 'status':'approved', 'sms_factor': encode(factor), 'provider': otp.mode}

    def save_sms(con, uid, item, env):
        con.execute('DELETE FROM sms_factors WHERE user_id=?', (uid,))
        if env.auth_method in ('sms', 'both'):
            ciphertext, nonce = protector.seal(uid, item['sms_factor'], item['sms_phone'])
            con.execute('INSERT INTO sms_factors VALUES (?,?,?)', (uid, ciphertext, nonce))

    @app.post('/api/register/start')
    def register_start(payload: Handle):
        if db.one('SELECT id FROM users WHERE handle=?', (payload.handle,)):
            raise HTTPException(409, 'Identifier already registered')
        t, item = new_flow('register', secrets.token_urlsafe(16), handle=payload.handle)
        return response_ticket(t, item)

    @app.post('/api/device/register/options')
    def device_options(payload: Ticket):
        item = flow(payload.ticket)
        options = webauthn.registration_options(item['uid'], item.get('handle') or user(item['uid'])['handle'])
        item['create_challenge'] = options['challenge']
        return options

    @app.post('/api/device/register/verify')
    def device_verify(payload: DeviceVerify):
        item = flow(payload.ticket)
        try:
            item['credential'] = webauthn.verify_registration(payload.credential, item.pop('create_challenge'))
        except Exception:
            raise HTTPException(400, 'WebAuthn registration rejected') from None
        options = webauthn.authentication_options(item['credential'])
        item['probe_challenge'] = options['challenge']
        return options

    @app.post('/api/device/probe')
    def device_probe(payload: DeviceProbe):
        item = flow(payload.ticket)
        try:
            c = item['credential']
            c['sign_count'] = webauthn.verify_authentication(payload.credential, item.pop('probe_challenge'), c)
            c['prf_supported'] = int(payload.prf_supported)
            item['device_verified'] = True
        except Exception:
            raise HTTPException(400, 'WebAuthn PRF probe assertion rejected') from None
        return {'webauthn_verified': True, 'prf_supported': bool(c['prf_supported'])}

    def save_credential(con, uid, c):
        con.execute('DELETE FROM credentials WHERE user_id=?', (uid,))
        if c:
            con.execute('INSERT INTO credentials VALUES (?,?,?,?,?,?)', (uid, c['credential_id'], c['public_key'], c['sign_count'], c['transports'], c['prf_supported']))

    def validate_device(item, env):
        if env.mode == 'secure' and not (item.get('device_verified') and item.get('credential', {}).get('prf_supported')):
            raise HTTPException(400, 'Secure mode requires verified WebAuthn and observed PRF output')
        if env.auth_method in ('sms', 'both') and not item.get('sms_verified'):
            raise HTTPException(400, 'Verify the enrolled SMS phone before storing its wrapper')

    @app.post('/api/register/complete')
    def register_complete(payload: Complete):
        item = tickets.get(payload.ticket, 'register', consume=True)
        env = payload.envelope
        validate_device(item, env)
        verify_proof(env.auth_public_key, payload.signature, item['proof_challenge'])
        fields = {'id': item['uid'], 'handle': item['handle'], **env.model_dump()}
        try:
            with db.connection() as con:
                con.execute(f"INSERT INTO users ({','.join(fields)}) VALUES ({','.join('?' for _ in fields)})", tuple(fields.values()))
                save_credential(con, item['uid'], item.get('credential') if env.auth_method != 'sms' else None)
                save_sms(con, item['uid'], item, env)
        except sqlite3.IntegrityError:
            raise HTTPException(409, 'Identifier or credential already registered') from None
        return session_for(user(item['uid']))

    @app.post('/api/login/start')
    def login_start(payload: LoginStart):
        u = db.one('SELECT * FROM users WHERE handle=?', (payload.handle,))
        if not u: raise HTTPException(404, 'Identifier not found')
        method = payload.method
        if u['auth_method'] == 'legacy':
            method = 'passkey' if u['mode'] == 'secure' else 'legacy'
            if payload.method == 'sms': raise HTTPException(400, 'SMS is not enrolled; use your existing method or recovery')
        elif method == 'sms' and u['auth_method'] not in ('sms', 'both'):
            raise HTTPException(400, 'SMS is not enrolled')
        elif method == 'passkey' and u['auth_method'] not in ('passkey', 'both'):
            raise HTTPException(400, 'Passkey is not enrolled; choose SMS OTP')
        elif method == 'legacy':
            raise HTTPException(400, 'Development key login is only available to legacy accounts')
        t, item = new_flow('login', u['id'], epoch=u['security_epoch'], method=method)
        c = credential(u['id'])
        options = webauthn.authentication_options(c) if c and method != 'sms' else None
        if options: item['get_challenge'] = options['challenge']
        return {**response_ticket(t, item), 'envelope': u, 'options': options,
                'method': method, 'webauthn_registered': bool(c), 'prf_supported': bool(c and c['prf_supported'])}

    @app.post('/api/login/device')
    def login_device(payload: DeviceVerify):
        item = tickets.get(payload.ticket, 'login')
        if item.get('method') == 'sms': raise HTTPException(400, 'This is an SMS login ceremony')
        c = credential(item['uid'])
        if not c: raise HTTPException(400, 'No WebAuthn credential')
        try: count = webauthn.verify_authentication(payload.credential, item.pop('get_challenge'), c)
        except Exception: raise HTTPException(401, 'WebAuthn authentication rejected') from None
        with db.connection() as con:
            con.execute('UPDATE credentials SET sign_count=? WHERE user_id=?', (count, item['uid']))
        item['device_verified'] = True
        return {'verified': True}

    @app.post('/api/login/complete')
    def login_complete(payload: Proof):
        item = tickets.get(payload.ticket, 'login', consume=True)
        u = user(item['uid'])
        if item['epoch'] != u['security_epoch']: raise HTTPException(409, 'Security settings changed; start again')
        if item.get('method') == 'sms' and not item.get('sms_verified'):
            raise HTTPException(401, 'SMS verification required')
        if item.get('method') != 'sms' and credential(u['id']) and not item.get('device_verified'):
            raise HTTPException(401, 'WebAuthn verification required')
        if item.get('method') != 'sms' and u['mode'] == 'secure' and not item.get('device_verified'):
            raise HTTPException(401, 'WebAuthn verification required')
        verify_proof(u['auth_public_key'], payload.signature, item['proof_challenge'])
        return session_for(u)

    @app.post('/api/recover/start')
    def recover_start(payload: Handle):
        u = db.one('SELECT * FROM users WHERE handle=?', (payload.handle,))
        if not u: raise HTTPException(404, 'Identifier not found')
        t, item = new_flow('recover', u['id'], epoch=u['security_epoch'])
        return {**response_ticket(t, item), 'envelope': u}

    @app.post('/api/security/change/start')
    def change_start(u=Depends(auth)):
        t, item = new_flow('change', u['id'], epoch=u['security_epoch'])
        return {**response_ticket(t, item), 'envelope': u}

    @app.post('/api/security/commit')
    def security_commit(payload: Complete):
        raw = tickets.items.get(payload.ticket)
        if not raw or raw['purpose'] not in ('recover','change'): raise HTTPException(401, 'Wrong ceremony')
        item = tickets.get(payload.ticket, raw['purpose'], consume=True)
        u = user(item['uid'])
        verify_proof(u['auth_public_key'], payload.signature, item['proof_challenge'])
        env = payload.envelope
        if env.auth_public_key != u['auth_public_key'] or env.demo_fingerprint != u['demo_fingerprint']:
            raise HTTPException(400, 'Root identity must remain unchanged')
        if item['purpose'] == 'recover': validate_device(item, env)
        elif env.mode != u['mode'] or env.prf_salt != u['prf_salt'] or env.auth_method != u['auth_method']:
            raise HTTPException(400, 'Use recovery to replace device or mode')
        # Epoch CAS prevents concurrent stale recovery/change operations; old sessions are revoked.
        fields = env.model_dump()
        try:
            with db.connection() as con:
                result = con.execute(f"UPDATE users SET {','.join(k+'=?' for k in fields)}, security_epoch=security_epoch+1 WHERE id=? AND security_epoch=?", (*fields.values(), u['id'], item['epoch']))
                if result.rowcount != 1: raise HTTPException(409, 'Security settings changed; start again')
                if item['purpose'] == 'recover':
                    save_credential(con, u['id'], item.get('credential') if env.auth_method != 'sms' else None)
                    save_sms(con, u['id'], item, env)
        except sqlite3.IntegrityError:
            raise HTTPException(409, 'Credential already used') from None
        return session_for(user(u['id']))

    @app.post('/api/logout')
    def logout(authorization: str = Header(default='')):
        sessions.items.pop(authorization.removeprefix('Bearer '), None)
        return {'ok': True}

    @app.get('/api/accounts')
    def list_accounts(u=Depends(auth)):
        return db.all('SELECT * FROM accounts WHERE owner_user_id=? ORDER BY account_id', (u['id'],))

    @app.post('/api/accounts', status_code=201)
    def add_account(payload: Account, u=Depends(auth)):
        if payload.revision != 0: raise HTTPException(400, 'New accounts start at revision 0')
        fields = {**payload.model_dump(), 'owner_user_id': u['id']}
        try:
            with db.connection() as con:
                con.execute(f"INSERT INTO accounts ({','.join(fields)}) VALUES ({','.join('?' for _ in fields)})", tuple(fields.values()))
        except sqlite3.IntegrityError: raise HTTPException(409, 'Account ID already exists') from None
        return db.one('SELECT * FROM accounts WHERE account_id=? AND owner_user_id=?', (payload.account_id, u['id']))

    def update_account(account_id, payload, u, rotate=False):
        old = db.one('SELECT * FROM accounts WHERE account_id=? AND owner_user_id=?', (account_id, u['id']))
        if not old: raise HTTPException(404, 'Account not found')
        if account_id != payload.account_id or payload.revision != old['revision'] + int(rotate):
            raise HTTPException(409, 'Unexpected account identity or revision')
        if payload.derivation_version != old['derivation_version'] or payload.format_version != old['format_version']:
            raise HTTPException(400, 'Explicit migration required')
        with db.connection() as con:
            result = con.execute('UPDATE accounts SET encrypted_metadata=?,metadata_nonce=?,revision=?,record_version=record_version+1 WHERE account_id=? AND owner_user_id=? AND record_version=?',
                (payload.encrypted_metadata, payload.metadata_nonce, payload.revision, account_id, u['id'], payload.expected_record_version))
            if result.rowcount != 1: raise HTTPException(409, 'Stale account; reload before updating')
        return db.one('SELECT * FROM accounts WHERE account_id=? AND owner_user_id=?', (account_id, u['id']))

    @app.put('/api/accounts/{account_id}')
    def edit_account(account_id: str, payload: AccountUpdate, u=Depends(auth)):
        return update_account(account_id, payload, u)

    @app.post('/api/accounts/{account_id}/rotate')
    def rotate(account_id: str, payload: Rotate, u=Depends(auth)):
        return update_account(account_id, payload, u, rotate=True)

    @app.delete('/api/accounts/{account_id}')
    def delete_account(account_id: str, payload: DeleteAccount, u=Depends(auth)):
        with db.connection() as con:
            old = con.execute('SELECT record_version FROM accounts WHERE account_id=? AND owner_user_id=?', (account_id, u['id'])).fetchone()
            if not old: raise HTTPException(404, 'Account not found')
            result = con.execute('DELETE FROM accounts WHERE account_id=? AND owner_user_id=? AND record_version=?', (account_id, u['id'], payload.expected_record_version))
            if result.rowcount != 1: raise HTTPException(409, 'Stale account; reload before deleting')
        return {'deleted': True}

    return app

app = create_app()
