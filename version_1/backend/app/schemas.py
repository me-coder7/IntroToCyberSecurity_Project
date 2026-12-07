from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class MobileRequest(BaseModel):
    mobile_number: str = Field(min_length=4, max_length=32)

    @field_validator("mobile_number")
    @classmethod
    def trim_mobile_number(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Mobile number is required")
        return value


class OTPVerification(MobileRequest):
    otp: str = Field(min_length=1, max_length=16)


class RegistrationCompletion(MobileRequest):
    registration_token: str = Field(min_length=20)


class LoginRequest(OTPVerification):
    pass


class SessionResponse(BaseModel):
    token: str
    user_id: int
    mobile_number: str


class AccountCreate(BaseModel):
    website_user_id: str = Field(min_length=1, max_length=512)
    domain: str = Field(min_length=1, max_length=2048)
    password_length: int = Field(default=10, gt=0)


class AccountResponse(BaseModel):
    id: int
    owner_user_id: int
    website_user_id: str
    domain: str
    salt: str
    password_length: int


class PasswordRequest(BaseModel):
    master_password: str = Field(min_length=1)
    length: int | None = Field(default=None, gt=0)


class PasswordResponse(BaseModel):
    password: str
    length: int
    account_id: int
    salt: str
    notice: str

