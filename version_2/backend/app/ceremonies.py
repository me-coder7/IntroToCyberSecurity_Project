import base64
import secrets
import time
from fastapi import HTTPException
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

def encode(value):
    return base64.urlsafe_b64encode(value).rstrip(b'=').decode('ascii')

def decode(value):
    return base64.urlsafe_b64decode(value + '=' * (-len(value) % 4))

class Ephemeral:
    """Bounded, expiring, single-use ceremony tickets; sessions never contain client secrets."""
    def __init__(self):
        self.items = {}

    def issue(self, purpose, ttl=300, **data):
        now = time.monotonic()
        self.items = {k: v for k, v in self.items.items() if v['expires'] > now}
        if len(self.items) >= 2000:
            raise HTTPException(429, 'Too many pending ceremonies')
        token = secrets.token_urlsafe(32)
        self.items[token] = dict(purpose=purpose, expires=now + ttl, **data)
        return token

    def get(self, token, purpose, consume=False):
        item = self.items.get(token)
        if not item or item['expires'] <= time.monotonic() or item['purpose'] != purpose:
            raise HTTPException(401, 'Expired or invalid ceremony')
        if consume:
            self.items.pop(token)
        return item

def verify_proof(public_key, signature, challenge):
    try:
        Ed25519PublicKey.from_public_bytes(decode(public_key)).verify(decode(signature), decode(challenge))
    except Exception:
        raise HTTPException(401, 'Root authorization proof rejected') from None
