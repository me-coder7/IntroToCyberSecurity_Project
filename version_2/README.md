# Improved Password Manager — Version 2

Phone QR trouble: open **Using a phone passkey?** on Login. Saved transport hints,
a two-minute browser timeout hint and safe retry errors are now included. The
registered passkey and actual PRF output remain required. See
[phone troubleshooting](PASSKEY_TROUBLESHOOTING.md).

## Final frontend redesign — 23 October 2026

The app now uses the supplied friend's light rootkey. visual direction with a
responsive sidebar and larger typography, while retaining our FastAPI/SQLite and
root-key security implementation. Workspace pages are **Vault**, **Security** and
**Add account**; Research pages are **Crypto Trace**, **Benchmarks** and
**Comparison**. Use **New account** on the vault to open its form. Search and
filters operate on authenticated, decrypted metadata. Deletion requires a
confirmation and an owner/session/record-version check. Account IDs and algorithm
versions live in a Security details disclosure rather than the main table.

Existing development-key users explicitly choose **Existing development device
key** at login. Passkey login no longer displays an unrelated development-key
field. SMS still identifies Twilio versus development mode without silent fallback.
After phone verification, continue with registration or vault unlock.

New created/updated dates are encrypted metadata. Older accounts display **Not
recorded** until edited or rotated; no dates are fabricated. Metadata edits keep
the account identity, revision and password policy intact. Site passwords remain
transient; rotation still requires external website confirmation before commit.

The read-only benchmark page uses the existing validated run, not new timings.
After intentionally producing a new benchmark run, refresh its published view
from the project root, then rebuild/restart the frontend:

```powershell
python version_2/frontend/tools/sync-benchmark-view.py
```

This command verifies saved manifest hashes, counts the actual raw CSV phases,
and publishes safe summary JSON and copies of the saved figures. It never executes
benchmarks. See [migration audit](UI_MIGRATION_AUDIT.md) and
[migration validation](UI_MIGRATION_RESULTS.md).

## Authentication and experiments update — 23 October 2026

Registration/recovery now offers **Passkey / Phone (recommended)**, **Mobile SMS OTP (fallback)**, or **Enable Both**. Both use the SAME random R with separate encrypted wrappers; OTP never enters a KDF. SMS adds a weaker server-assisted trust model, with a stable random factor encrypted using a server key kept outside SQLite. Existing development-key accounts still work; no account is silently downgraded or enrolled in SMS. See [AUTHENTICATION_METHODS.md](AUTHENTICATION_METHODS.md) for the exact design, migration, setup and limits.

Real SMS uses the official Twilio Verify Python SDK. Use the ignored `backend/.env` for credentials and `V2_OTP_PROVIDER=twilio`; `.env.example` is a placeholder-only template and is never loaded. Restart the backend and refresh the frontend after changing provider settings. The countdown now decreases from 30 seconds and obeys server retry intervals. Read [authentication setup](AUTHENTICATION_METHODS.md) for safe migration from an accidentally populated example, existing-factor-key preservation, E.164 input, trial-recipient restrictions and the read-only `backend/tools/check_twilio.py` check. With `V2_OTP_PROVIDER=development` (default), random OTPs appear only in the backend terminal; **no SMS is sent**. Missing Twilio configuration fails closed. Production deployment needs TLS and shared rate/session storage. Existing users can use their recovery key to explicitly replace/enroll method(s) while preserving R and site passwords.

Reproducible compute experiments live in [benchmarks/](benchmarks/README.md). From that directory, `python run_all_benchmarks.py` actually executes three notebooks, captures the machine/environment, saves individual CSV timings, calculates statistics, exports figures and retains output-bearing executed notebooks plus a success/failure manifest. It invokes the actual frozen V1 generator and actual V2 JS modules, separates V2 unlock from post-unlock generation, and measures full multi-password sessions. Read [methodology](benchmarks/EXPERIMENT_METHODOLOGY.md) and [executed results](benchmarks/BENCHMARK_RESULTS.md). No production Argon2 setting is changed by the sweep.

This independent research implementation keeps Version 1 frozen. It uses the same React/Vite/React Router/CSS + Python FastAPI + SQLite stack and comparable access/account/generation UI. All new code and documentation are under this directory.

The architectural contribution is a random 256-bit Root Derivation Key R. Human master password + device factor unlock R; R + stable AccountID + revision generate website passwords. Changing the human password rewraps R, so website passwords do not change. Username/domain edits affect encrypted metadata only. Website-password rotation uses a candidate and explicit external-update confirmation.

```text
MP → Argon2id ─────────┐
Device → WebAuthn PRF ─┴→ HKDF → AES-GCM unlock → R (memory only)
                                              ├→ HKDF → K_site → HMAC(AccountID, revision, version) → Formatter
                                              ├→ HKDF → K_metadata → AES-GCM encrypted account metadata
                                              └→ HKDF → Ed25519 seed → root-holder authorization proofs

User-held random recovery key → HKDF → independent AES-GCM recovery wrapper of SAME R
```

Secure Mode requires an actual observed 32-byte PRF output and server-verified credential/assertion. Support is detected rather than assumed. Compatibility Mode must be selected explicitly and uses a user-held development key; it makes no genuine PRF/hardware-security claim. No browser persistent storage is used for either mode.

Validation on 20 October 2026: unit/API tests, full compatibility lifecycle and Secure Mode with Chrome's **virtual** PRF authenticator, unsupported-PRF detection, database secret search, tamper rejection, desktop/mobile review, and production build. No physical Windows Hello/passkey/security key has been tested by the agent. See [TEST_RESULTS.md](TEST_RESULTS.md) and [WEBAUTHN_PRF_NOTES.md](WEBAUTHN_PRF_NOTES.md).

## Run from ICS_Project (PowerShell)

Python 3.11+ and Node 22.12+ are suitable for the chosen stack (validated with Python 3.13 / Node 24). Open two terminals. Do not use Version 1's environment/database or launch scripts.

Backend, initial setup:

```powershell
python -m venv version_2/backend/.venv
& .\version_2\backend\.venv\Scripts\python.exe -m pip install -r version_2/backend/requirements-dev.txt
```

Backend, run:

```powershell
& .\version_2\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir version_2/backend --host 127.0.0.1 --port 8002 --no-access-log
```

Frontend, second terminal:

```powershell
cd version_2/frontend
npm ci
npm run dev
```

Open **http://localhost:5174**. The Vite proxy sends `/api` to `127.0.0.1:8002`. Use `localhost` in the address bar, not `127.0.0.1`, because WebAuthn uses RP ID `localhost` and exact origin `http://localhost:5174`. The API health URL is http://127.0.0.1:8002/api/health. Stop each server with Ctrl+C.

The development server redirects HTML navigation from `127.0.0.1:5174` to `localhost:5174`. Both terminals must remain running. If the frontend reports an invalid API response or asks you to start the backend, check port 8002 first; an unavailable backend can make Vite return an empty proxy error. The frontend now displays connection guidance instead of a JSON parsing exception.

For this workspace, isolated Python dependencies are already in `version_2/backend/.deps`; `python version_2/backend/run.py` uses them automatically. The standard venv/uvicorn commands above avoid relying on that local convenience directory. Dependency folders, builds, runtime databases and test reports are ignored by the Version-2 gitignore.

## First use

1. Register a new user identifier, create/confirm a master password (minimum 12 characters).
2. Choose Passkey / Phone, SMS fallback, or Both. Passkey requires observed PRF output and a verified assertion. SMS requires a verified code; Both requires both enrollments before wrapping the same R. Advanced development-key compatibility remains available explicitly for research.
3. Generate/encrypt R. Save the one-time recovery kit and acknowledge. The kit includes only recovery secret, identifier and instructions, never R.
4. Add an account and policy. Generate/copy its website password; set it on that website yourself.
5. Open Research Demo / Crypto Trace to show the safe root fingerprint, matching decrypted root, encrypted-storage table and real baseline comparison.
6. Logout clears reachable root memory. Select Passkey / Phone or SMS at login and provide M; SMS sends only to the enrolled phone and releases its stable factor only after verification. Legacy compatibility uses its saved development key. Refresh requires unlock too.
7. Change Master Password verifies old M/device and rewraps the same R. For a lost device or forgotten M, use Recovery to restore R and enroll a replacement device; save the replacement recovery kit.

## Verify from ICS_Project

```powershell
& .\version_2\backend\.venv\Scripts\python.exe -m pytest version_2/backend/tests -q
$env:PYTHONPATH = (Resolve-Path version_2/backend).Path
& .\version_2\backend\.venv\Scripts\python.exe -m app.tools.inspect_db
Remove-Item Env:PYTHONPATH
cd version_2/frontend
npm test
npm run build
npm run test:e2e
npm run demo:compare
```

Browser tests require installed Google Chrome (the tested configuration uses `channel: 'chrome'`), and free isolated ports **8003/5175** (override via `V2_E2E_BACKEND_PORT` / `V2_E2E_FRONTEND_PORT`). They launch both servers against a fresh synthetic database under `backend/tests/runtime/`, force development-only OTP/temporary factor keys, never reuse the live app and automatically stop afterward. If using a venv for browser tests, activate `version_2/backend/.venv` first so the test runner's `python` resolves to it. Screenshots/tracing of secret-entry/one-time recovery screens are disabled; only the safe Research Demo gets screenshots.

`demo:compare` reads the actual frozen generator using `python -B` and prints only changed/unchanged assertions. It needs argon2-cffi from requirements-dev. It never opens the Version-1 database. The recorded baseline schema in `research/baseline-schema.txt` was read with SQLite `mode=ro`.

For another SQLite file:

```powershell
$env:PYTHONPATH = (Resolve-Path version_2/backend).Path
& .\version_2\backend\.venv\Scripts\python.exe -m app.tools.inspect_db --database version_2/backend/tests/runtime/browser-EXAMPLE.db
Remove-Item Env:PYTHONPATH
```

Replace the example path with your actual database. The tool prints columns and populated counts, never secret values or plaintext metadata. Schema absence is not by itself proof about field contents; browser persistence tests also scan actual database bytes for known synthetic secrets.

## Exact SQLite fields

`users`: id, handle, auth_salt, prf_salt, mode, crypto_version, encrypted_root_key, root_nonce, recovery_encrypted_root, recovery_nonce, recovery_crypto_version, auth_public_key, demo_fingerprint, security_epoch, auth_method, sms_auth_salt, sms_encrypted_root, sms_root_nonce.

`sms_factors`: user_id, protected_factor, factor_nonce. This contains AES-GCM-encrypted random SMS factor + phone, never either in plaintext. Its server key is outside SQLite. With both enabled, users' primary wrapper is passkey and its SMS columns hold the independent wrapper of the same R. SMS-only uses the compatibility legacy storage profile but backend gates reject development-key login; see the authentication document.

`credentials`: user_id, credential_id, public_key, sign_count, transports, prf_supported. One active credential per user; this table can be empty for a compatibility account without WebAuthn.

`accounts`: account_id, owner_user_id, encrypted_metadata, metadata_nonce, revision, derivation_version, format_version, record_version.

Never intentionally persisted by the app: plaintext M/R/recovery secret, K_MP/K_device/K_unlock/K_site/K_metadata, plaintext K_sms_factor, website passwords or plaintext account metadata. SMS factor/phone are persisted only encrypted, with a separate server key outside SQLite. Recovery/device kits are explicit user-held exports. The nonsecret demo fingerprint is persisted only to compare across restarts. Database backups are necessary: the recovery key alone cannot reconstruct wrappers, random AccountIDs, policies or revisions.

## Deployment boundary and limitations

This is a local research prototype, not an audited production password manager. Configure `V2_DATABASE`, `V2_ORIGIN` and `V2_RP_ID` for another installation; RP ID/origin must remain compatible with enrolled credentials. Use TLS outside localhost and configure frontend/API serving/proxying. The Vite production output is built but no public hosting/deployment is configured.

An attacker controlling the served frontend or unlocked browser can steal runtime secrets. Recovery-secret theft bypasses normal factors. Device-factor theft plus a wrapper enables costly offline M guesses. Both factors or exposed R compromise the vault. Synced passkeys need not be tied to one physical device. WebAuthn protects the manager origin, not where users paste generated site passwords. Valid old-record rollback, clipboard history, browser GC/WASM copies, swap/crash dumps, production throttling and distributed sessions are not solved. No optional phishing extension or revision rollback feature is implemented.

## Documentation

- [IMPROVED_CRYPTO_DESIGN.md](IMPROVED_CRYPTO_DESIGN.md): exact byte/KDF/formatter specification and lifecycle.
- [THREAT_MODEL.md](THREAT_MODEL.md): attacker capabilities and residual risks.
- [VERSION_COMPARISON.md](VERSION_COMPARISON.md): claims grounded in actual Version-1 code.
- [WEBAUTHN_PRF_NOTES.md](WEBAUTHN_PRF_NOTES.md): observed virtual-authenticator support and physical-device limits.
- [RECOVERY_DESIGN.md](RECOVERY_DESIGN.md): recovery authorization, device loss and key rotation.
- [DEMO_GUIDE.md](DEMO_GUIDE.md): exact viva/demo sequence.
- [TEST_RESULTS.md](TEST_RESULTS.md): test coverage and evidence.
- [FILES_CREATED.md](FILES_CREATED.md): complete authored-file inventory.
- [FINAL_REPORT.md](FINAL_REPORT.md): requested A–M completion report.
