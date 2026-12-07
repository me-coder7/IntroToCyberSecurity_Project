"""Server-assisted SMS factor encryption, independent from SQLite backups."""
import os
import secrets
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException
from .ceremonies import encode, decode


class SMSFactorProtector:
    def __init__(self, key):
        if len(key) != 32:
            raise ValueError('V2_SMS_FACTOR_KEY must encode exactly 32 random bytes (base64url)')
        self.aes = AESGCM(key)

    def seal(self, uid, factor, phone):
        nonce = secrets.token_bytes(12)
        payload = factor + phone.encode('ascii')
        return encode(self.aes.encrypt(nonce, payload, ('sms-factor-v1:' + uid).encode())), encode(nonce)

    def open(self, uid, ciphertext, nonce):
        try:
            payload = self.aes.decrypt(decode(nonce), decode(ciphertext), ('sms-factor-v1:' + uid).encode())
            return payload[:32], payload[32:].decode('ascii')
        except Exception:
            raise HTTPException(503, 'SMS fallback key unavailable or protected factor was modified. Restore the server key or use passkey/recovery.') from None


def configured_protector(provider, database_path):
    configured = os.getenv('V2_SMS_FACTOR_KEY', '')
    if configured:
        return SMSFactorProtector(decode(configured))
    if provider.mode != 'development':
        raise ValueError('Real SMS requires V2_SMS_FACTOR_KEY outside SQLite. See backend/.env.example')
    # Convenience only for the explicitly labelled local development provider.
    key_path = Path(database_path).parent / 'development-sms-factor.key'
    key_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with key_path.open('xb') as stream:
            stream.write(secrets.token_bytes(32))
        try:
            key_path.chmod(0o600)
        except OSError:
            pass  # Windows ACLs are inherited; documentation requires a private dev directory.
    except FileExistsError:
        pass
    return SMSFactorProtector(key_path.read_bytes())
