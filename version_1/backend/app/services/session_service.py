from __future__ import annotations

import secrets
import time
from dataclasses import dataclass
from typing import Callable


@dataclass
class Session:
    user_id: int
    expires_at: float


class SessionService:
    """Process-memory-only authentication sessions containing no master password."""

    def __init__(
        self, ttl_seconds: int = 1800, clock: Callable[[], float] = time.time
    ):
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        self._sessions: dict[str, Session] = {}
        self._registration_tokens: dict[str, tuple[str, float]] = {}

    def create_registration_token(self, mobile_number: str) -> str:
        token = secrets.token_urlsafe(32)
        self._registration_tokens[token] = (mobile_number, self.clock() + 300)
        return token

    def consume_registration_token(self, token: str, mobile_number: str) -> bool:
        record = self._registration_tokens.pop(token, None)
        if record is None:
            return False
        verified_mobile, expires_at = record
        return verified_mobile == mobile_number and self.clock() <= expires_at

    def create(self, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        self._sessions[token] = Session(
            user_id=user_id,
            expires_at=self.clock() + self.ttl_seconds,
        )
        return token

    def get(self, token: str) -> Session | None:
        session = self._sessions.get(token)
        if session is None:
            return None
        if self.clock() > session.expires_at:
            self._sessions.pop(token, None)
            return None
        return session

    def delete(self, token: str) -> None:
        self._sessions.pop(token, None)

