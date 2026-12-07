# A Two Factor Dynamic Password Scheme - Version 1 Baseline

This repository is a runnable research reproduction of **"A Two Factor Dynamic Password Scheme for Password Manager without Storing Passwords"** by S. Rajarajan, V. Vikash, and K. Pival Harshita (ICSCSA 2026, pp. 30-34). The source paper is `p-6.pdf`.

This is deliberately **Version 1: the original-paper baseline**. It preserves the paper's unusual semantics, its documented strengths, and its weaknesses. It is not the future improved scheme.

## Research methodology

Version 1 and the future Version 2 use the same React, FastAPI, and SQLite stack so later comparisons isolate security-design changes rather than framework changes. React/FastAPI/SQLite is our implementation environment. It is not a claim about the authors' undocumented framework choices.

The implementation separates:

- **Paper-defined behavior:** mobile OTP, no stored master password or verifier, `I = U || D || M || S`, Argon2id settings, the accumulator/XOR conversion, default length 10, per-account salt, and salt replacement for password change.
- **Engineering choices:** HTTP routes, SQLite access, in-memory bearer sessions, 6-digit/5-minute development OTPs, UTF-8 encoding, per-account password-length persistence, browser clipboard handling, and the React component structure.

Unresolved paper details and every chosen interpretation are recorded in [PAPER_AMBIGUITIES.md](PAPER_AMBIGUITIES.md). The attempted worked-example reproduction is in [ARGON2_REPRODUCTION_NOTES.md](ARGON2_REPRODUCTION_NOTES.md).

## Architecture

```text
React/Vite browser
    |
    | JSON over HTTP; bearer token held only in React memory
    v
FastAPI
    |-- OTPService             temporary OTP records
    |-- SessionService         user ID and expiry only (never M)
    |-- original_password_generator.py
    |       U || D || M || S
    |       -> Argon2id
    |       -> paper conversion
    |
    v
SQLite
    |-- users: mobile number only (+ ID/timestamp)
    `-- website_accounts: owner, U, D, S, L
```

The development OTP provider prints the randomly generated OTP to the backend terminal. It does not auto-accept arbitrary codes. `RealSMSProvider` is a vendor-neutral integration boundary; no paid credentials are hard-coded.

## Workflows

### Registration

1. Enter a mobile number and request an OTP.
2. Read the development OTP from the backend terminal and verify it.
3. Create a master password.
4. The UI clears that value when registration completes. It is not sent as session state, written to SQLite, or converted into a verifier.
5. Remember it and enter it again whenever generating or changing a website password.

### Login

1. Enter a registered mobile number and request an OTP.
2. Submit the OTP. The OTP authenticates mobile possession.
3. No master password is accepted or retained during login.
4. Enter `M` only on the generation screen. Because there is no verifier, a wrong `M` produces a different website password rather than a "wrong master password" error.

### Add account

Enter website user ID `U`, domain `D`, and password length `L`. The backend creates a 16-byte random salt `S`, stores it as 32 hexadecimal characters, and preserves the domain exactly as entered. Multiple usernames for the same domain are supported, but the same owner cannot add an exact duplicate `(U, D)` pair.

Databases created by older builds may already contain duplicate rows. Startup preserves those rows instead of deleting user data, while the API rejects any new exact duplicate. A clean database receives both API-level and SQLite-level uniqueness enforcement.

### Generate password

```text
U = website user ID
D = domain exactly as entered
M = master password entered for this request only
S = stored account salt

I = U || D || M || S             direct UTF-8 concatenation
I, S -> Argon2id                  S is also the API salt
      memory = 64 MiB
      iterations = 3
      parallelism = 2
      output = 32 bytes
derived bytes -> paper XOR/accumulator conversion
              -> A-Z a-z 0-9 password of requested length
```

The generation screen requires `M` for every Generate or Change & Save action and clears the field immediately afterward. The backend uses `M` only while processing that request; the authentication session contains only user ID and expiry.

Length defaults to 10 and is stored as non-secret metadata for each account. Selecting an account restores its saved length; generating or changing with a different length updates that account's saved value. This is an explicit usability choice because the paper requires `L` for deterministic regeneration but does not say whether it is persisted. The API response and React state hold the generated password briefly so the Copy button can work. The UI masks it and never places the generated password in local storage, session storage, SQLite, or a file.

For a new external account, set the generated value on the actual website through that site's password-setting/reset flow. This application does not pretend to modify external sites.

### Change password

`Change & Save` generates fresh `S2`, immediately replaces stored `S1`, and derives a new password. Version 1 intentionally keeps no old salt, rollback, or external-site confirmation. The UI warns the user to update the external service with the new value.

## Database schema

```text
users
  id INTEGER PRIMARY KEY
  mobile_number TEXT UNIQUE
  created_at TEXT

website_accounts
  id INTEGER PRIMARY KEY
  owner_user_id INTEGER -> users.id
  website_user_id TEXT       # U
  domain TEXT                # D, exact user input
  salt TEXT                  # S, 32 hex chars / 16 random bytes
  password_length INTEGER    # L, defaults to 10
  UNIQUE(owner_user_id, website_user_id, domain)
```

Stored: mobile number, IDs, user creation time, `U`, `D`, `S`, `L`, and ownership.

Not stored: master password, master-password hash/verifier, generated website password, old salt history, email derivation field, normalized domain, pepper, TOTP secret, or rollback state.

## Project layout

```text
backend/
  app/main.py                         FastAPI routes and app factory
  app/database.py                     explicit SQLite schema/queries
  app/services/otp_service.py         OTP abstraction and dev provider
  app/services/session_service.py     process-memory-only user session (no M)
  app/services/original_password_generator.py
  app/tools/inspect_db.py             local storage audit
  app/tools/reproduce_paper_example.py
  tests/
frontend/
  src/pages/AccessPage.jsx
  src/pages/AccountsPage.jsx
  src/services/api.js
  src/styles.css
```

## Run locally

Python 3.11+ and a current Node.js/npm are recommended.

### Backend (PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload
```

The API runs at `http://127.0.0.1:8000`. Development OTPs appear only in this terminal.

### Frontend (second terminal)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### macOS/Linux activation equivalent

```bash
source .venv/bin/activate
```

## Tests and audits

From `backend/`:

```powershell
python -m pytest tests -q
python -m app.tools.reproduce_paper_example
python -m app.tools.inspect_db
```

To inspect another database:

```powershell
python -m app.tools.inspect_db --database path\to\database.db
```

From `frontend/`:

```powershell
npm run build
```

The suite covers registration, correct/incorrect OTPs, OTP-only login, sessions containing no `M`, mandatory per-generation master-password input, exact duplicate-account rejection, account persistence, per-account length persistence and legacy migration, 128-bit salt size and uniqueness, deterministic generation, each derivation input, default and explicit lengths, password change, absence of secret/generated-password values, cross-user access, and regeneration after constructing a fresh backend process.

## Important reproduction result

The worked example is **not byte-for-byte reproducible** from the publication. Forty-eight plausible calls spanning three Argon2 variants, two Argon2 versions, two field orders, with/without `S` in the input, and text/hex-decoded salt forms produced no printed-hash match. Separately, the paper's printed hash converts to `DqsDci5dbG0i` under its printed pseudocode and stated character ordering, not its claimed `Qx9MvL3tZp2G`.

The implementation therefore uses a deterministic, documented interpretation: Argon2id v1.3, `I = UTF8(U || D || M || S)`, and `UTF8(S)` as Argon2's separate salt. It does not hard-code the paper's result.

## Research documentation

- [PAPER_IMPLEMENTATION_MAPPING.md](PAPER_IMPLEMENTATION_MAPPING.md) traces paper concepts to code.
- [PAPER_AMBIGUITIES.md](PAPER_AMBIGUITIES.md) distinguishes paper ambiguities from engineering choices.
- [ARGON2_REPRODUCTION_NOTES.md](ARGON2_REPRODUCTION_NOTES.md) records the worked-example investigation.
- [ORIGINAL_SCHEME_LIMITATIONS.md](ORIGINAL_SCHEME_LIMITATIONS.md) preserves and analyzes baseline limitations without fixing them.

