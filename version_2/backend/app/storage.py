from contextlib import contextmanager
from pathlib import Path
import sqlite3

SCHEMA = '''
CREATE TABLE IF NOT EXISTS users (
 id TEXT PRIMARY KEY, handle TEXT NOT NULL UNIQUE,
 auth_salt TEXT NOT NULL, prf_salt TEXT NOT NULL,
 mode TEXT NOT NULL CHECK(mode IN ('secure','compatibility')),
 crypto_version INTEGER NOT NULL CHECK(crypto_version=1),
 encrypted_root_key TEXT NOT NULL, root_nonce TEXT NOT NULL,
 recovery_encrypted_root TEXT NOT NULL, recovery_nonce TEXT NOT NULL,
 recovery_crypto_version INTEGER NOT NULL CHECK(recovery_crypto_version=1),
 auth_public_key TEXT NOT NULL, demo_fingerprint TEXT NOT NULL,
 security_epoch INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS credentials (
 user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
 credential_id TEXT NOT NULL UNIQUE, public_key TEXT NOT NULL,
 sign_count INTEGER NOT NULL, transports TEXT NOT NULL,
 prf_supported INTEGER NOT NULL CHECK(prf_supported IN (0,1))
);
CREATE TABLE IF NOT EXISTS accounts (
 account_id TEXT PRIMARY KEY, owner_user_id TEXT NOT NULL REFERENCES users(id),
 encrypted_metadata TEXT NOT NULL, metadata_nonce TEXT NOT NULL,
 revision INTEGER NOT NULL CHECK(revision BETWEEN 0 AND 4294967295),
 derivation_version INTEGER NOT NULL, format_version INTEGER NOT NULL,
 record_version INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sms_factors (
 user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
 protected_factor TEXT NOT NULL, factor_nonce TEXT NOT NULL
);
'''

class Database:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connection(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        con.execute('PRAGMA foreign_keys=ON')
        try:
            with con:
                yield con
        finally:
            con.close()

    def initialize(self):
        with self.connection() as con:
            con.executescript(SCHEMA)
            # Additive migration preserves existing users, credentials and account IDs.
            columns = {r['name'] for r in con.execute('PRAGMA table_info(users)')}
            for name, declaration in {
                'auth_method': "TEXT NOT NULL DEFAULT 'legacy'",
                'sms_auth_salt': 'TEXT', 'sms_encrypted_root': 'TEXT', 'sms_root_nonce': 'TEXT',
            }.items():
                if name not in columns:
                    con.execute(f'ALTER TABLE users ADD COLUMN {name} {declaration}')

    def one(self, sql, params=()):
        with self.connection() as con:
            row = con.execute(sql, params).fetchone()
            return dict(row) if row else None

    def all(self, sql, params=()):
        with self.connection() as con:
            return [dict(r) for r in con.execute(sql, params)]
