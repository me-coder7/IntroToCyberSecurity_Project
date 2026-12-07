from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import Settings
from app.main import create_app
from app.services.otp_service import OTPService


class RecordingOTPProvider:
    def __init__(self):
        self.latest: dict[str, str] = {}

    def deliver(self, mobile_number: str, otp: str) -> None:
        self.latest[mobile_number] = otp


@pytest.fixture
def database_path():
    runtime_directory = BACKEND_ROOT / "tests" / "runtime"
    runtime_directory.mkdir(parents=True, exist_ok=True)
    path = runtime_directory / f"test-{uuid.uuid4().hex}.db"
    yield path
    for suffix in ("", "-shm", "-wal"):
        candidate = Path(f"{path}{suffix}")
        if candidate.exists():
            candidate.unlink()


@pytest.fixture
def test_context(database_path):
    provider = RecordingOTPProvider()
    otp_service = OTPService(provider=provider, digits=6, ttl_seconds=300)
    settings = Settings(database_path=database_path)
    app = create_app(settings=settings, otp_service=otp_service)
    with TestClient(app) as client:
        yield client, provider, app


def register(client: TestClient, provider: RecordingOTPProvider, mobile: str):
    assert client.post(
        "/api/auth/register/request-otp", json={"mobile_number": mobile}
    ).status_code == 204
    otp = provider.latest[mobile]
    verified = client.post(
        "/api/auth/register/verify-otp",
        json={"mobile_number": mobile, "otp": otp},
    )
    assert verified.status_code == 200
    completed = client.post(
        "/api/auth/register/complete",
        json={
            "mobile_number": mobile,
            "registration_token": verified.json()["registration_token"],
        },
    )
    assert completed.status_code == 200
    return completed.json()


def login(client: TestClient, provider: RecordingOTPProvider, mobile: str):
    assert client.post(
        "/api/auth/login/request-otp", json={"mobile_number": mobile}
    ).status_code == 204
    response = client.post(
        "/api/auth/login",
        json={
            "mobile_number": mobile,
            "otp": provider.latest[mobile],
        },
    )
    assert response.status_code == 200
    return response.json()


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}

