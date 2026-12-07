from __future__ import annotations

import sqlite3
from contextlib import closing

from app.database import Database
from conftest import auth, register


def test_registration_otp_login_and_logout(test_context):
    client, provider, app = test_context
    mobile = "+91-9000000001"

    assert client.post(
        "/api/auth/register/request-otp", json={"mobile_number": mobile}
    ).status_code == 204
    bad = client.post(
        "/api/auth/register/verify-otp",
        json={"mobile_number": mobile, "otp": "000000"},
    )
    assert bad.status_code == 400

    otp = provider.latest[mobile]
    verified = client.post(
        "/api/auth/register/verify-otp",
        json={"mobile_number": mobile, "otp": otp},
    )
    token = verified.json()["registration_token"]
    completed = client.post(
        "/api/auth/register/complete",
        json={
            "mobile_number": mobile,
            "registration_token": token,
        },
    )
    assert completed.status_code == 200
    session_token = completed.json()["token"]
    session = app.state.session_service.get(session_token)
    assert session.user_id == completed.json()["user_id"]
    assert not hasattr(session, "master_password")

    assert client.post("/api/auth/logout", headers=auth(session_token)).status_code == 204
    assert app.state.session_service.get(session_token) is None
    assert client.get("/api/accounts", headers=auth(session_token)).status_code == 401


def test_account_creation_salts_generation_change_and_storage(test_context, database_path):
    client, provider, _ = test_context
    session = register(client, provider, "+91-9000000002")
    headers = auth(session["token"])

    accounts = []
    for suffix, password_length in (("a", 12), ("b", 18), ("c", 22)):
        response = client.post(
            "/api/accounts",
            headers=headers,
            json={
                "website_user_id": f"mohan-{suffix}",
                "domain": "www.Example.com/",
                "password_length": password_length,
            },
        )
        assert response.status_code == 201
        accounts.append(response.json())

    salts = [account["salt"] for account in accounts]
    assert len(set(salts)) == 3
    assert all(len(bytes.fromhex(salt)) == 16 for salt in salts)
    assert all(account["domain"] == "www.Example.com/" for account in accounts)
    assert [account["password_length"] for account in accounts] == [12, 18, 22]

    exact_duplicate = client.post(
        "/api/accounts",
        headers=headers,
        json={
            "website_user_id": "mohan-a",
            "domain": "www.Example.com/",
            "password_length": 30,
        },
    )
    assert exact_duplicate.status_code == 409

    same_username_different_domain = client.post(
        "/api/accounts",
        headers=headers,
        json={
            "website_user_id": "mohan-a",
            "domain": "different.example",
            "password_length": 24,
        },
    )
    assert same_username_different_domain.status_code == 201

    account = accounts[0]
    generated = client.post(
        f"/api/accounts/{account['id']}/generate",
        headers=headers,
        json={"master_password": "Master-One"},
    )
    assert generated.status_code == 200
    first_password = generated.json()["password"]
    assert len(first_password) == 12

    resized = client.post(
        f"/api/accounts/{account['id']}/generate",
        headers=headers,
        json={"master_password": "Master-One", "length": 20},
    )
    assert resized.status_code == 200
    assert len(resized.json()["password"]) == 20

    regenerated = client.post(
        f"/api/accounts/{account['id']}/generate",
        headers=headers,
        json={"master_password": "Master-One"},
    )
    assert regenerated.json()["password"] == resized.json()["password"]

    listed_account = next(
        item
        for item in client.get("/api/accounts", headers=headers).json()
        if item["id"] == account["id"]
    )
    assert listed_account["password_length"] == 20

    changed = client.post(
        f"/api/accounts/{account['id']}/change-password",
        headers=headers,
        json={"master_password": "Master-One", "length": 16},
    )
    assert changed.status_code == 200
    assert changed.json()["salt"] != account["salt"]
    assert changed.json()["password"] != first_password

    with closing(sqlite3.connect(database_path)) as connection:
        stored = connection.execute(
            """
            SELECT website_user_id, domain, salt, password_length
            FROM website_accounts WHERE id = ?
            """,
            (account["id"],),
        ).fetchone()
        assert stored == (
            account["website_user_id"],
            account["domain"],
            changed.json()["salt"],
            16,
        )
        serialized_database = " ".join(
            str(value)
            for row in connection.execute("SELECT * FROM website_accounts")
            for value in row
        )
        assert first_password not in serialized_database
        assert changed.json()["password"] not in serialized_database
        assert account["salt"] not in serialized_database


def test_master_password_is_supplied_for_each_generation(test_context):
    client, provider, _ = test_context
    mobile = "+91-9000000003"
    registered = register(client, provider, mobile)
    account = client.post(
        "/api/accounts",
        headers=auth(registered["token"]),
        json={"website_user_id": "alice", "domain": "example.com"},
    ).json()
    correct = client.post(
        f"/api/accounts/{account['id']}/generate",
        headers=auth(registered["token"]),
        json={"master_password": "Correct-M", "length": 10},
    ).json()["password"]
    client.post("/api/auth/logout", headers=auth(registered["token"]))

    client.post("/api/auth/login/request-otp", json={"mobile_number": mobile})
    new_login = client.post(
        "/api/auth/login",
        json={
            "mobile_number": mobile,
            "otp": provider.latest[mobile],
        },
    )
    assert new_login.status_code == 200
    missing_master = client.post(
        f"/api/accounts/{account['id']}/generate",
        headers=auth(new_login.json()["token"]),
        json={"length": 10},
    )
    assert missing_master.status_code == 422
    wrong = client.post(
        f"/api/accounts/{account['id']}/generate",
        headers=auth(new_login.json()["token"]),
        json={"master_password": "Wrong-M", "length": 10},
    ).json()["password"]
    assert wrong != correct


def test_cross_user_account_access_is_rejected(test_context):
    client, provider, _ = test_context
    first = register(client, provider, "+91-9000000004")
    account = client.post(
        "/api/accounts",
        headers=auth(first["token"]),
        json={"website_user_id": "first", "domain": "private.example"},
    ).json()
    client.post("/api/auth/logout", headers=auth(first["token"]))

    second = register(client, provider, "+91-9000000005")
    response = client.post(
        f"/api/accounts/{account['id']}/generate",
        headers=auth(second["token"]),
        json={"master_password": "second-master", "length": 10},
    )
    assert response.status_code == 404


def test_database_schema_has_no_secret_or_generated_password_columns(
    test_context, database_path
):
    client, provider, _ = test_context
    master = "unique-master-never-persisted"
    session = register(client, provider, "+91-9000000006")
    account = client.post(
        "/api/accounts",
        headers=auth(session["token"]),
        json={"website_user_id": "storage-test", "domain": "example.test"},
    ).json()
    generated = client.post(
        f"/api/accounts/{account['id']}/generate",
        headers=auth(session["token"]),
        json={"master_password": master, "length": 10},
    )
    assert generated.status_code == 200

    raw_bytes = database_path.read_bytes()
    assert master.encode() not in raw_bytes

    with closing(sqlite3.connect(database_path)) as connection:
        user_columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
        account_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(website_accounts)")
        }
    assert user_columns == {"id", "mobile_number", "created_at"}
    assert account_columns == {
        "id",
        "owner_user_id",
        "website_user_id",
        "domain",
        "salt",
        "password_length",
    }


def test_existing_accounts_are_migrated_to_default_password_length(database_path):
    with closing(sqlite3.connect(database_path)) as connection:
        connection.executescript(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mobile_number TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE website_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                website_user_id TEXT NOT NULL,
                domain TEXT NOT NULL,
                salt TEXT NOT NULL,
                FOREIGN KEY (owner_user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            INSERT INTO users (mobile_number) VALUES ('legacy-user');
            INSERT INTO website_accounts
                (owner_user_id, website_user_id, domain, salt)
            VALUES (1, 'legacy-id', 'legacy.example', 'legacy-salt');
            """
        )

    database = Database(database_path)
    database.initialize()

    account = database.list_accounts(1)[0]
    assert account["password_length"] == 10

