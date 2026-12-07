from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


DEFAULT_DATABASE_PATH = Path(__file__).resolve().parents[1] / "data" / "password_manager.db"


@dataclass(frozen=True)
class Settings:
    """Engineering settings; none of these alter the paper's derivation algorithm."""

    database_path: Path
    session_ttl_seconds: int = 30 * 60
    otp_ttl_seconds: int = 5 * 60
    otp_digits: int = 6

    @classmethod
    def from_environment(cls) -> "Settings":
        configured_path = os.getenv("PASSWORD_MANAGER_DB")
        database_path = Path(configured_path) if configured_path else DEFAULT_DATABASE_PATH
        return cls(database_path=database_path)

