from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mobile_number TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS website_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_user_id INTEGER NOT NULL,
    website_user_id TEXT NOT NULL,
    domain TEXT NOT NULL,
    salt TEXT NOT NULL,
    password_length INTEGER NOT NULL DEFAULT 10 CHECK(password_length > 0),
    FOREIGN KEY (owner_user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE (owner_user_id, website_user_id, domain)
);

CREATE INDEX IF NOT EXISTS idx_accounts_owner
ON website_accounts(owner_user_id);
"""

UNIQUE_ACCOUNT_INDEX = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_accounts_owner_identity
ON website_accounts(owner_user_id, website_user_id, domain);
"""


class Database:
    """Small parameterized-SQL layer that keeps the baseline schema explicit."""

    def __init__(self, path: Path | str):
        self.path = Path(path)

    def _connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connection() as connection:
            connection.executescript(SCHEMA)
            account_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(website_accounts)")
            }
            if "password_length" not in account_columns:
                # Older builds did not retain L. Its historical value cannot be
                # recovered, so existing accounts start from the paper's default.
                connection.execute(
                    """
                    ALTER TABLE website_accounts
                    ADD COLUMN password_length INTEGER NOT NULL DEFAULT 10
                    CHECK(password_length > 0)
                    """
                )
            duplicate = connection.execute(
                """
                SELECT 1 FROM website_accounts
                GROUP BY owner_user_id, website_user_id, domain
                HAVING COUNT(*) > 1
                LIMIT 1
                """
            ).fetchone()
            # Preserve pre-existing rows from older builds. New exact duplicates are
            # still rejected by the API check below; clean databases also receive a
            # database-level uniqueness guarantee.
            if duplicate is None:
                connection.executescript(UNIQUE_ACCOUNT_INDEX)

    def create_user(self, mobile_number: str) -> dict[str, Any]:
        with self.connection() as connection:
            cursor = connection.execute(
                "INSERT INTO users (mobile_number) VALUES (?)", (mobile_number,)
            )
            row = connection.execute(
                "SELECT id, mobile_number, created_at FROM users WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
        return dict(row)

    def find_user_by_mobile(self, mobile_number: str) -> dict[str, Any] | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT id, mobile_number, created_at FROM users WHERE mobile_number = ?",
                (mobile_number,),
            ).fetchone()
        return dict(row) if row else None

    def get_user(self, user_id: int) -> dict[str, Any] | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT id, mobile_number, created_at FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        return dict(row) if row else None

    def create_account(
        self,
        owner_user_id: int,
        website_user_id: str,
        domain: str,
        salt: str,
        password_length: int,
    ) -> dict[str, Any]:
        with self.connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO website_accounts
                    (owner_user_id, website_user_id, domain, salt, password_length)
                VALUES (?, ?, ?, ?, ?)
                """,
                (owner_user_id, website_user_id, domain, salt, password_length),
            )
            row = connection.execute(
                """
                SELECT id, owner_user_id, website_user_id, domain, salt, password_length
                FROM website_accounts WHERE id = ?
                """,
                (cursor.lastrowid,),
            ).fetchone()
        return dict(row)

    def account_exists(
        self, owner_user_id: int, website_user_id: str, domain: str
    ) -> bool:
        with self.connection() as connection:
            row = connection.execute(
                """
                SELECT 1 FROM website_accounts
                WHERE owner_user_id = ? AND website_user_id = ? AND domain = ?
                LIMIT 1
                """,
                (owner_user_id, website_user_id, domain),
            ).fetchone()
        return row is not None

    def list_accounts(self, owner_user_id: int) -> list[dict[str, Any]]:
        with self.connection() as connection:
            rows = connection.execute(
                """
                SELECT id, owner_user_id, website_user_id, domain, salt, password_length
                FROM website_accounts
                WHERE owner_user_id = ?
                ORDER BY id
                """,
                (owner_user_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_owned_account(
        self, account_id: int, owner_user_id: int
    ) -> dict[str, Any] | None:
        with self.connection() as connection:
            row = connection.execute(
                """
                SELECT id, owner_user_id, website_user_id, domain, salt, password_length
                FROM website_accounts
                WHERE id = ? AND owner_user_id = ?
                """,
                (account_id, owner_user_id),
            ).fetchone()
        return dict(row) if row else None

    def replace_account_salt(
        self,
        account_id: int,
        owner_user_id: int,
        new_salt: str,
        password_length: int,
    ) -> dict[str, Any] | None:
        with self.connection() as connection:
            cursor = connection.execute(
                """
                UPDATE website_accounts SET salt = ?, password_length = ?
                WHERE id = ? AND owner_user_id = ?
                """,
                (new_salt, password_length, account_id, owner_user_id),
            )
            if cursor.rowcount == 0:
                return None
            row = connection.execute(
                """
                SELECT id, owner_user_id, website_user_id, domain, salt, password_length
                FROM website_accounts WHERE id = ?
                """,
                (account_id,),
            ).fetchone()
        return dict(row)

    def update_account_password_length(
        self, account_id: int, owner_user_id: int, password_length: int
    ) -> dict[str, Any] | None:
        with self.connection() as connection:
            cursor = connection.execute(
                """
                UPDATE website_accounts SET password_length = ?
                WHERE id = ? AND owner_user_id = ?
                """,
                (password_length, account_id, owner_user_id),
            )
            if cursor.rowcount == 0:
                return None
            row = connection.execute(
                """
                SELECT id, owner_user_id, website_user_id, domain, salt, password_length
                FROM website_accounts WHERE id = ?
                """,
                (account_id,),
            ).fetchone()
        return dict(row)

