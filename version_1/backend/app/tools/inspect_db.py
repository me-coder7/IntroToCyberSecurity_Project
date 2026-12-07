from __future__ import annotations

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

from app.config import DEFAULT_DATABASE_PATH


PROHIBITED_COLUMN_TERMS = {
    "master_password",
    "master_password_hash",
    "master_password_verifier",
    "password",
    "pepper",
    "totp",
    "email",
    "normalized_domain",
    "previous_salt",
}


def inspect_database(path: Path) -> int:
    if not path.exists():
        print(f"Database does not exist: {path}")
        return 1

    detected: set[str] = set()
    with closing(sqlite3.connect(path)) as connection:
        connection.row_factory = sqlite3.Row
        tables = [
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]
        print(f"Database: {path.resolve()}")
        for table in tables:
            columns = [row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')]
            print(f"\n{table} columns: {', '.join(columns)}")
            rows = connection.execute(f'SELECT * FROM "{table}"').fetchall()
            for row in rows:
                print(dict(row))
            lowered = {column.lower() for column in columns}
            for term in PROHIBITED_COLUMN_TERMS:
                if term in lowered:
                    detected.add(f"{table}.{term}")

    print("\nStorage audit:")
    if detected:
        print("FAIL - prohibited columns found: " + ", ".join(sorted(detected)))
        return 2
    print("PASS - no master password, verifier, generated password, pepper, TOTP, email,")
    print("       normalized-domain, old-salt, or rollback columns exist.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect Version 1 SQLite storage")
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE_PATH)
    arguments = parser.parse_args()
    return inspect_database(arguments.database)


if __name__ == "__main__":
    raise SystemExit(main())

