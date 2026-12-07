"""Move mistakenly populated .env.example into private runtime config, without revealing values.

Only explicitly running this local migration changes configuration. The app never
loads secrets from the shareable example. Existing server-factor keys are preserved.
"""
import base64
import os
from pathlib import Path
import re
import secrets
import sys
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = '''# Copy to backend/.env; this example must contain placeholders only.
# Real SMS uses the official Twilio SDK. Never put these in Vite/frontend variables.
V2_OTP_PROVIDER=development
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=replace_with_auth_token
TWILIO_VERIFY_SERVICE_SID=VAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# Required for Twilio: a persistent random 32-byte base64url key outside SQLite.
# Generate ONCE: python -c "import secrets; print(secrets.token_urlsafe(32))"
# Existing development vaults: use tools/configure_sms_env.py to preserve their key.
V2_SMS_FACTOR_KEY=
V2_ORIGIN=http://localhost:5174
V2_RP_ID=localhost
'''


def migrate(root=ROOT):
    destination, example = root/'.env', root/'.env.example'
    if destination.exists():
        raise ValueError('A private .env already exists; it was not overwritten.')
    values = dotenv_values(example)
    if not re.fullmatch(r'AC[0-9a-fA-F]{32}', values.get('TWILIO_ACCOUNT_SID') or ''):
        raise ValueError('A valid account SID is required in the local example before migration.')
    if not re.fullmatch(r'VA[0-9a-fA-F]{32}', values.get('TWILIO_VERIFY_SERVICE_SID') or ''):
        raise ValueError('A valid Verify Service SID is required before migration.')
    token = values.get('TWILIO_AUTH_TOKEN') or ''
    if not token or 'replace' in token.lower():
        raise ValueError('An auth token is required before migration.')
    factor = values.get('V2_SMS_FACTOR_KEY')
    if not factor:
        key_path = root/'data/development-sms-factor.key'
        if key_path.exists():
            raw = key_path.read_bytes()
            if len(raw) != 32: raise ValueError('Existing development factor key has an invalid length; no changes made.')
        else:
            raw = secrets.token_bytes(32)
        factor = base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')
    try:
        if len(base64.urlsafe_b64decode(factor+'='*(-len(factor)%4))) != 32: raise ValueError
    except Exception:
        raise ValueError('Server factor key must encode 32 bytes; no changes made.') from None
    # Rename the credential file instead of making another populated example/backup.
    os.rename(example, destination)
    text = destination.read_text(encoding='utf-8-sig')
    for name, value in [('V2_OTP_PROVIDER','twilio'),('V2_SMS_FACTOR_KEY',factor)]:
        line = f'{name}={value}'
        pattern = rf'(?m)^\s*{name}\s*=.*$'
        text = re.sub(pattern, lambda match: line, text) if re.search(pattern,text) else text.rstrip()+'\n'+line+'\n'
    destination.write_text(text,encoding='utf8')
    try: destination.chmod(0o600)
    except OSError: pass
    example.write_text(TEMPLATE,encoding='utf8')
    print('Private .env configured: Yes')
    print('Twilio configuration detected: Yes')
    print('Verify Service configured: Yes')
    print('Existing development factor key preserved: '+('Yes' if (root/'data/development-sms-factor.key').exists() else 'Not present; new key generated'))
    print('Shareable .env.example restored to placeholders: Yes')


if __name__ == '__main__':
    try: migrate()
    except ValueError as exc:
        print(str(exc)); sys.exit(1)
