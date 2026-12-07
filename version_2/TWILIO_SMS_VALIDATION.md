# Twilio SDK integration and resend countdown — 23 October 2026

## Integration result

- Official Twilio Python SDK **9.12.0** installed in the isolated V2 backend dependencies and pinned in requirements.
- Credentials detected: **Yes**. Verify Service detected/reachable via a real authenticated **read-only** SDK fetch: **Yes**. Configured code length: **6**. No credentials, OTP or full phone number is included in this report.
- Populated `.env.example` was moved into ignored `backend/.env`, real mode selected, existing server-factor encryption key preserved, and `.env.example` restored to placeholders. The backend loads only `.env`, with existing exported variables taking precedence. `.env` and runtime keys/logs remain ignored.
- Live backend and frontend proxy report `otp_provider=twilio`, `real_sms=true`. The confirmed V2 backend was restarted after tests; no unrelated service was stopped. Refresh the browser to discard old ceremony tickets and its cached provider label.
- Send/check endpoints use the official SDK. Send requires `pending`; check requires `approved`, ignoring legacy `valid`. The verification SID binds the check to its send. Provider errors map to safe trial-recipient, credentials/permissions, Service SID, invalid-number, expiry/attempt/rate-limit and network messages.
- Twilio generates/manages real codes. Its HTTP request/response logging is disabled; only safe pending/approved status summaries are logged. No real OTP is generated locally, returned from an API, stored in SQLite/browser storage or logged.
- The stable SMS fallback factor/root-wrapper design is preserved: master password + OTP-authorized random factor unlock the same R; the six-digit code never becomes a crypto key. SMS retains its weaker server-assisted trust label.

## Countdown

The old label was a literal “wait 30 seconds”. It now uses an absolute deadline: **30 → 29 → … → 0**, enables Resend at zero and resets after a successful resend. Backend `resend_after_seconds` and `Retry-After` values control the wait; backend throttles remain authoritative. Background tab throttling does not leave the display stuck. Sending/verifying disable duplicate requests; the component exposes explicit idle/sending/code_sent/verifying/approved/error states.

## Validation

- **52 backend tests passed**, including actual official-SDK serialization through a mocked transport, approval-only release, trial/credentials/service/expiry/attempt/provider/network failures, E.164 input, existing random development OTP, same-factor behavior, migration/key preservation and the existing passkey/root authorization suite.
- **30 frontend tests passed**, including retry metadata and the existing Argon2/root/dual-wrapper invariants.
- **9 browser tests passed together** in Chrome 155.0.8059.85: legacy lifecycle; unsupported PRF; virtual PRF lifecycle/recovery; mobile auth layout; decreasing/resetting resend counter; backend Retry-After countdown; sending/verifying duplicate prevention; SMS-only lifecycle/recovery; Both lifecycle/recovery. Root fingerprints and generated passwords match across login/rewrap/recovery in the lifecycle tests. Secrets are suppressed from test output.
- Production frontend build passed. Tests never send real SMS: providers/keys/databases are isolated and browser servers use ports 8003/5175, leaving the live 8002/5174 application separate.
- Frozen V1 application code/settings are untouched. Its pre-existing Vite metadata cache diff is retained and compared against the starting snapshot.

Commands:

```powershell
python -m pytest version_2/backend/tests -q -o cache_dir=version_2/backend/tests/runtime/twilio-final-cache --basetemp=version_2/backend/tests/runtime/twilio-final-tests
cd version_2/frontend
npm test
npm run test:e2e
npm run build
```

## Real SMS status

**REAL SMS DELIVERY AND OTP APPROVAL CONFIRMED ? MANUAL VAULT CONTINUITY CHECK STILL REQUIRED**

During the manual test, the app requested real SMS delivery to the Indian destination ending **3621**. A read-only Verify Attempts lookup reported **DELIVERED**, error code **0**, approximately four minutes after the first request. The user subsequently confirmed receiving the SMS. Safe backend counters now show two accepted sends and one approved verification check. The user also confirmed the app displayed its successful phone-verification notice. Real phone receipt and provider approval are therefore confirmed; manual completion of registration/login and vault continuity are not yet confirmed. The authenticated service configuration check itself was read-only and did not send a message. No OTP, full phone number or credential is recorded here.

The successful phone-verification step does not automatically complete registration or unlock the vault. At registration, continue with **Generate & encrypt 256-bit R**, save the recovery kit privately, then **Open accounts**. At login, continue with **Verify device & unlock** using the master password.

## Start and manually test

The app was already running during this session and the V2 backend has been reloaded in real mode. **Use the current app; do not start a second server on the same port.** For a future manual start from the project root, after stopping the prior V2 instance:

```powershell
python version_2/backend/run.py
```

Second terminal:

```powershell
cd version_2/frontend
npm run dev
```

1. Refresh `http://localhost:5174` to start a fresh ceremony.
2. Choose SMS OTP at Login for an already SMS-enrolled account, or choose SMS at Register for a new demo account. Passkey-only accounts need explicit enrollment via recovery before SMS login is possible.
3. Confirm **REAL SMS MODE — Twilio Verify**. Enter country code/mobile for registration. For India, use +91 and a 10-digit mobile without leading 0 or a repeated country code; a full matching +91 number is also accepted unchanged. Login sends only to the enrolled phone.
4. Ensure the destination is verified in the **Twilio trial account**, then click **Send OTP once**. The agent's read-only setup checks do not press this button or send an SMS.
5. Enter the received code **directly in the app**, click Verify OTP and continue. Never paste it in chat/source control/logs.
6. For an existing vault, open Research Demo and compare the stored/current fingerprint; privately regenerate its saved website password. Record only match/no-match. For a new account, finish registration and save the recovery kit privately before testing a later SMS login.
7. If needed, inspect **Twilio Console → Verify → Logs** privately. This is the provider record for send/check attempts; do not include credentials or OTPs in screenshots. Trial restrictions are respected, never bypassed.

Read-only diagnostics (no SMS units consumed):

```powershell
python version_2/backend/tools/check_twilio.py
```

## Files changed

All paths are under `version_2/`:

- Private configuration: `backend/.env` (ignored; values never shown); placeholder template `backend/.env.example`; `.gitignore` (private runtime files).
- Backend: `app/otp.py`, `app/main.py`, `app/schemas.py`, `requirements.txt`, `run.py`.
- Safe configuration tools: `backend/tools/configure_sms_env.py`, `backend/tools/check_twilio.py`.
- Backend tests/isolation: `backend/tests/conftest.py`, `backend/tests/test_sms.py`, `backend/tests/test_env_migration.py`.
- Frontend: `frontend/src/SMSChallenge.jsx`, `frontend/src/api.js`.
- Frontend tests/isolation: `frontend/tests/api.test.js`, `frontend/e2e/otp-countdown.spec.js`, `frontend/playwright.config.js`, `frontend/vite.config.js`.
- Documentation/evidence: `AUTHENTICATION_METHODS.md`, `README.md`, `TEST_RESULTS.md`, `FILES_CREATED.md`, this report, and non-secret V1-diff/config-check evidence under `research/`.

## Primary references

- [Twilio Python Verify quickstart](https://www.twilio.com/docs/verify/quickstarts/python-flask)
- [Verification Check and approved status](https://www.twilio.com/docs/verify/api/verification-check)
- [Trial recipient restriction / 21608](https://www.twilio.com/docs/api/errors/21608)
- [Verify rate limits and code validity](https://www.twilio.com/docs/verify/api/rate-limits-and-timeouts)
- [Verify Attempts and delivery status](https://www.twilio.com/docs/verify/api/attempts)
