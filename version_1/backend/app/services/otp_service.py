from __future__ import annotations

import secrets
import time
from dataclasses import dataclass
from typing import Callable, Protocol


class OTPProvider(Protocol):
    def deliver(self, mobile_number: str, otp: str) -> None: ...


class DevelopmentOTPProvider:
    """Development substitute for SMS: display the OTP only in the backend terminal."""

    def deliver(self, mobile_number: str, otp: str) -> None:
        print(f"[development OTP] {mobile_number}: {otp}", flush=True)


class RealSMSProvider:
    """Integration boundary intentionally left credential- and vendor-neutral."""

    def deliver(self, mobile_number: str, otp: str) -> None:
        raise NotImplementedError("Configure a real SMS provider before using this class")


@dataclass
class OTPRecord:
    value: str
    expires_at: float


class OTPService:
    def __init__(
        self,
        provider: OTPProvider,
        digits: int = 6,
        ttl_seconds: int = 300,
        clock: Callable[[], float] = time.time,
    ):
        self.provider = provider
        self.digits = digits
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        self._records: dict[tuple[str, str], OTPRecord] = {}

    def issue(self, purpose: str, mobile_number: str) -> None:
        otp = "".join(secrets.choice("0123456789") for _ in range(self.digits))
        self._records[(purpose, mobile_number)] = OTPRecord(
            value=otp, expires_at=self.clock() + self.ttl_seconds
        )
        self.provider.deliver(mobile_number, otp)

    def verify(self, purpose: str, mobile_number: str, supplied_otp: str) -> bool:
        key = (purpose, mobile_number)
        record = self._records.get(key)
        if record is None:
            return False
        if self.clock() > record.expires_at:
            self._records.pop(key, None)
            return False
        if not secrets.compare_digest(record.value, supplied_otp):
            return False
        self._records.pop(key, None)
        return True

