from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.otp_service import OTPService
from conftest import RecordingOTPProvider, auth, login, register


def test_backend_restart_preserves_regeneration_but_not_session(database_path):
    settings = Settings(database_path=database_path)
    first_provider = RecordingOTPProvider()
    first_app = create_app(
        settings=settings,
        otp_service=OTPService(first_provider),
    )

    with TestClient(first_app) as first_client:
        mobile = "+91-9000000007"
        master = "restart-master"
        session = register(first_client, first_provider, mobile)
        old_token = session["token"]
        account = first_client.post(
            "/api/accounts",
            headers=auth(old_token),
            json={"website_user_id": "william757", "domain": "axis.bank.in"},
        ).json()
        first_password = first_client.post(
            f"/api/accounts/{account['id']}/generate",
            headers=auth(old_token),
            json={"master_password": master, "length": 10},
        ).json()["password"]

    second_provider = RecordingOTPProvider()
    second_app = create_app(
        settings=settings,
        otp_service=OTPService(second_provider),
    )
    with TestClient(second_app) as second_client:
        assert second_client.get("/api/accounts", headers=auth(old_token)).status_code == 401
        new_session = login(second_client, second_provider, mobile)
        second_password = second_client.post(
            f"/api/accounts/{account['id']}/generate",
            headers=auth(new_session["token"]),
            json={"master_password": master, "length": 10},
        ).json()["password"]

    assert first_password == second_password

