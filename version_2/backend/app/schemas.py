import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from .ceremonies import decode

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Handle(Strict):
    handle: str = Field(min_length=3, max_length=128, pattern=r'^[a-zA-Z0-9@._+\-]+$')

class Ticket(Strict):
    ticket: str = Field(min_length=20, max_length=100)

class LoginStart(Handle):
    method: Literal['passkey', 'sms', 'legacy'] = 'passkey'

class SMSSend(Ticket):
    country_code: str | None = Field(default=None, max_length=4)
    mobile_number: str | None = Field(default=None, max_length=16)

class SMSVerify(Ticket):
    code: str = Field(pattern=r'^[0-9]{6}$')

class Proof(Ticket):
    signature: str = Field(max_length=100)

class DeviceOptions(Ticket):
    pass

class DeviceVerify(Ticket):
    credential: dict

class DeviceProbe(Ticket):
    credential: dict
    prf_supported: bool

class Envelope(Strict):
    auth_salt: str
    prf_salt: str
    mode: Literal['secure', 'compatibility']
    crypto_version: Literal[1] = 1
    encrypted_root_key: str
    root_nonce: str
    recovery_encrypted_root: str
    recovery_nonce: str
    recovery_crypto_version: Literal[1] = 1
    auth_public_key: str
    demo_fingerprint: str = Field(pattern=r'^[0-9A-F]{4}(-[0-9A-F]{4}){3}$')
    auth_method: Literal['legacy', 'passkey', 'sms', 'both'] = 'legacy'
    sms_auth_salt: str | None = None
    sms_encrypted_root: str | None = None
    sms_root_nonce: str | None = None

    @model_validator(mode='after')
    def wrappers(self):
        if self.auth_method in ('passkey', 'both') and self.mode != 'secure':
            raise ValueError('Passkey requires Secure PRF Mode')
        if self.auth_method == 'sms' and self.mode != 'compatibility':
            raise ValueError('SMS uses the fallback profile')
        for name, length in [('sms_auth_salt', 16), ('sms_encrypted_root', 48), ('sms_root_nonce', 12)]:
            value = getattr(self, name)
            if self.auth_method in ('sms', 'both'):
                if not value or not re.fullmatch(r'[A-Za-z0-9_-]+', value) or len(decode(value)) != length:
                    raise ValueError('SMS wrapper required')
            elif value is not None:
                raise ValueError('SMS wrapper requires SMS enrollment')
        if self.auth_method == 'sms' and (self.auth_salt != self.sms_auth_salt or self.encrypted_root_key != self.sms_encrypted_root or self.root_nonce != self.sms_root_nonce):
            raise ValueError('SMS-only primary wrapper must match SMS wrapper')
        return self

    @field_validator('auth_salt', 'prf_salt', 'encrypted_root_key', 'root_nonce',
                     'recovery_encrypted_root', 'recovery_nonce', 'auth_public_key')
    @classmethod
    def binary_fields(cls, value, info):
        lengths = dict(auth_salt=16, prf_salt=32, encrypted_root_key=48, root_nonce=12,
                       recovery_encrypted_root=48, recovery_nonce=12, auth_public_key=32)
        if not re.fullmatch(r'[A-Za-z0-9_-]+', value) or len(decode(value)) != lengths[info.field_name]:
            raise ValueError('Invalid encoded field')
        return value

class Complete(Proof):
    envelope: Envelope

class Account(Strict):
    account_id: str = Field(pattern=r'^[A-Za-z0-9_-]{22}$')
    encrypted_metadata: str = Field(min_length=24, max_length=16000, pattern=r'^[A-Za-z0-9_-]+$')
    metadata_nonce: str = Field(pattern=r'^[A-Za-z0-9_-]{16}$')
    revision: int = Field(default=0, ge=0, le=4294967295, strict=True)
    derivation_version: Literal[1] = 1
    format_version: Literal[1] = 1

    @field_validator('account_id')
    @classmethod
    def account_bytes(cls, value):
        if len(decode(value)) != 16:
            raise ValueError('Expected 128-bit ID')
        return value

class AccountUpdate(Account):
    expected_record_version: int = Field(ge=0, strict=True)

class Rotate(AccountUpdate):
    confirmed: Literal[True]

class DeleteAccount(Strict):
    expected_record_version: int = Field(ge=0, strict=True)
    confirmed: Literal[True]
