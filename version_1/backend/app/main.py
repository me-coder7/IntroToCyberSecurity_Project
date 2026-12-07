from __future__ import annotations

import secrets
import sqlite3
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from .config import Settings
from .database import Database
from .schemas import (
    AccountCreate,
    AccountResponse,
    LoginRequest,
    MobileRequest,
    OTPVerification,
    PasswordRequest,
    PasswordResponse,
    RegistrationCompletion,
    SessionResponse,
)
from .services.original_password_generator import generate_password
from .services.otp_service import DevelopmentOTPProvider, OTPService
from .services.session_service import Session, SessionService


def create_app(
    settings: Settings | None = None,
    otp_service: OTPService | None = None,
) -> FastAPI:
    configured = settings or Settings.from_environment()
    database = Database(configured.database_path)
    sessions = SessionService(ttl_seconds=configured.session_ttl_seconds)
    otps = otp_service or OTPService(
        provider=DevelopmentOTPProvider(),
        digits=configured.otp_digits,
        ttl_seconds=configured.otp_ttl_seconds,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        database.initialize()
        yield

    app = FastAPI(
        title="Paper Password Manager - Version 1",
        description="Faithful research baseline; generated passwords are never stored.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.database = database
    app.state.otp_service = otps
    app.state.session_service = sessions

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def authenticated_session(
        authorization: str | None = Header(default=None),
    ) -> Session:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
        token = authorization.removeprefix("Bearer ").strip()
        session = sessions.get(token)
        if session is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
        return session

    def bearer_token(authorization: str | None = Header(default=None)) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
        return authorization.removeprefix("Bearer ").strip()

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": "paper-baseline-v1"}

    @app.post("/api/auth/register/request-otp", status_code=status.HTTP_204_NO_CONTENT)
    def request_registration_otp(payload: MobileRequest) -> None:
        if database.find_user_by_mobile(payload.mobile_number):
            raise HTTPException(status_code=409, detail="Mobile number is already registered")
        otps.issue("register", payload.mobile_number)

    @app.post("/api/auth/register/verify-otp")
    def verify_registration_otp(payload: OTPVerification) -> dict[str, str]:
        if not otps.verify("register", payload.mobile_number, payload.otp):
            raise HTTPException(status_code=400, detail="Invalid or expired OTP")
        return {
            "registration_token": sessions.create_registration_token(payload.mobile_number)
        }

    @app.post("/api/auth/register/complete", response_model=SessionResponse)
    def complete_registration(payload: RegistrationCompletion) -> SessionResponse:
        if not sessions.consume_registration_token(
            payload.registration_token, payload.mobile_number
        ):
            raise HTTPException(status_code=400, detail="Invalid or expired registration token")
        if database.find_user_by_mobile(payload.mobile_number):
            raise HTTPException(status_code=409, detail="Mobile number is already registered")
        try:
            user = database.create_user(payload.mobile_number.strip())
        except sqlite3.IntegrityError as error:
            raise HTTPException(status_code=409, detail="Mobile number is already registered") from error
        token = sessions.create(user["id"])
        return SessionResponse(token=token, user_id=user["id"], mobile_number=user["mobile_number"])

    @app.post("/api/auth/login/request-otp", status_code=status.HTTP_204_NO_CONTENT)
    def request_login_otp(payload: MobileRequest) -> None:
        if database.find_user_by_mobile(payload.mobile_number) is None:
            raise HTTPException(status_code=404, detail="Mobile number is not registered")
        otps.issue("login", payload.mobile_number)

    @app.post("/api/auth/login", response_model=SessionResponse)
    def login(payload: LoginRequest) -> SessionResponse:
        user = database.find_user_by_mobile(payload.mobile_number)
        if user is None:
            raise HTTPException(status_code=404, detail="Mobile number is not registered")
        if not otps.verify("login", payload.mobile_number, payload.otp):
            raise HTTPException(status_code=400, detail="Invalid or expired OTP")
        token = sessions.create(user["id"])
        return SessionResponse(token=token, user_id=user["id"], mobile_number=user["mobile_number"])

    @app.post("/api/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
    def logout(token: str = Depends(bearer_token)) -> None:
        sessions.delete(token)

    @app.get("/api/accounts", response_model=list[AccountResponse])
    def list_accounts(session: Session = Depends(authenticated_session)):
        return database.list_accounts(session.user_id)

    @app.post("/api/accounts", response_model=AccountResponse, status_code=201)
    def add_account(payload: AccountCreate, session: Session = Depends(authenticated_session)):
        if database.account_exists(
            session.user_id, payload.website_user_id, payload.domain
        ):
            raise HTTPException(
                status_code=409,
                detail="This website user ID and domain are already registered",
            )
        # 16 bytes = paper's stated 128-bit per-account salt.
        salt = secrets.token_hex(16)
        try:
            return database.create_account(
                session.user_id,
                payload.website_user_id,
                payload.domain,
                salt,
                payload.password_length,
            )
        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="This website user ID and domain are already registered",
            ) from error

    def load_account(account_id: int, session: Session) -> dict:
        account = database.get_owned_account(account_id, session.user_id)
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
        return account

    @app.post("/api/accounts/{account_id}/generate", response_model=PasswordResponse)
    def generate_account_password(
        account_id: int,
        payload: PasswordRequest,
        session: Session = Depends(authenticated_session),
    ) -> PasswordResponse:
        account = load_account(account_id, session)
        length = payload.length or account["password_length"]
        password = generate_password(
            account["website_user_id"],
            account["domain"],
            payload.master_password,
            account["salt"],
            length,
        )
        if length != account["password_length"]:
            updated_account = database.update_account_password_length(
                account_id, session.user_id, length
            )
            assert updated_account is not None
        return PasswordResponse(
            password=password,
            length=length,
            account_id=account_id,
            salt=account["salt"],
            notice="Generated website passwords are not stored.",
        )

    @app.post("/api/accounts/{account_id}/change-password", response_model=PasswordResponse)
    def change_account_password(
        account_id: int,
        payload: PasswordRequest,
        session: Session = Depends(authenticated_session),
    ) -> PasswordResponse:
        existing_account = load_account(account_id, session)
        length = payload.length or existing_account["password_length"]
        new_salt = secrets.token_hex(16)
        # Paper behavior: immediately replace S1; Version 1 keeps no rollback/history.
        account = database.replace_account_salt(
            account_id, session.user_id, new_salt, length
        )
        assert account is not None
        password = generate_password(
            account["website_user_id"],
            account["domain"],
            payload.master_password,
            account["salt"],
            length,
        )
        return PasswordResponse(
            password=password,
            length=length,
            account_id=account_id,
            salt=new_salt,
            notice=(
                "Update the external website with this newly generated password "
                "before relying on the changed salt. No rollback is stored."
            ),
        )

    return app


app = create_app()

