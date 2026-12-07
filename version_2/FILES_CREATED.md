# Files created

## Friend-style frontend migration

See [UI_MIGRATION_AUDIT.md](UI_MIGRATION_AUDIT.md) for the pre-implementation audit
and exact scope; [UI_MIGRATION_RESULTS.md](UI_MIGRATION_RESULTS.md) records final
validation. Added the reusable sidebar/UI/dialog, account form, password display
and vault-view helpers; Security, Benchmarks and Comparison pages; read-only
benchmark publication tool/data/figures; new vault browser/view tests and two
backend deletion regression tests. Existing access/vault/research/master-change
pages and CSS were redesigned. Backend changes add only authenticated,
owner-scoped, explicit-confirmation, optimistic-version account deletion. The
crypto modules and benchmark evidence are preserved byte-for-byte. Research PNGs
document safe synthetic desktop/mobile views; no real secrets are included.

## Twilio SDK / countdown follow-up

The current changed-file list and validation are in [TWILIO_SMS_VALIDATION.md](TWILIO_SMS_VALIDATION.md). New tools are `backend/tools/configure_sms_env.py` (private config migration/key preservation) and `backend/tools/check_twilio.py` (read-only safe diagnostics); new regression tests are `backend/tests/test_env_migration.py` and `frontend/e2e/otp-countdown.spec.js`. Existing provider, API/UI, configuration and tests were updated to the official SDK, actionable errors, accurate cooldown and isolated test ports. Real credentials remain only in ignored backend `.env`; the shared example contains placeholders.

## Authentication / experiment extension

- `backend/app/otp.py`: provider abstraction, genuinely random terminal OTP, real Twilio Verify HTTPS integration, request/check throttles and E.164 shape validation.
- `backend/app/sms_factor.py`: authenticated encryption of stable SMS factor/phone using a server key outside SQLite.
- `backend/.env.example`: placeholders and key generation/setup instructions; real `.env`/keys ignored.
- `backend/tests/test_sms.py`, `tests/sms_browser_server.py`: security/provider tests and synthetic browser-only development backend.
- `frontend/src/SMSChallenge.jsx`, `frontend/tests/sms-crypto.test.js`, `frontend/e2e/sms.spec.js`: OTP enrollment/login controls, same-root crypto invariants and end-to-end random-code flows.
- Updated V2 access, rewrap, research UI, schemas, additive migration, API gates and documentation. V1 unchanged from its pre-existing diff.
- `AUTHENTICATION_METHODS.md`: precise crypto/schema/lifecycle/trust/provider design.
- `benchmarks/`: config, environment, three substantive source and executed notebooks, isolated actual V1/V2 measurements, raw timings, computed summaries, 300-DPI figures, automated runner, run manifest, setup/methodology/results. Run-specific directories preserve old data; see the manifest for the exact generated inventory and hashes.

60 authored/source/configuration/test/document/evidence files. All paths are relative to `version_2/`.

- [.gitignore](.gitignore)
- [DEMO_GUIDE.md](DEMO_GUIDE.md)
- [FILES_CREATED.md](FILES_CREATED.md)
- [FINAL_REPORT.md](FINAL_REPORT.md)
- [IMPROVED_CRYPTO_DESIGN.md](IMPROVED_CRYPTO_DESIGN.md)
- [README.md](README.md)
- [RECOVERY_DESIGN.md](RECOVERY_DESIGN.md)
- [TEST_RESULTS.md](TEST_RESULTS.md)
- [THREAT_MODEL.md](THREAT_MODEL.md)
- [VERSION_COMPARISON.md](VERSION_COMPARISON.md)
- [WEBAUTHN_PRF_NOTES.md](WEBAUTHN_PRF_NOTES.md)
- [backend/app/__init__.py](backend/app/__init__.py)
- [backend/app/ceremonies.py](backend/app/ceremonies.py)
- [backend/app/main.py](backend/app/main.py)
- [backend/app/schemas.py](backend/app/schemas.py)
- [backend/app/storage.py](backend/app/storage.py)
- [backend/app/tools/__init__.py](backend/app/tools/__init__.py)
- [backend/app/tools/inspect_db.py](backend/app/tools/inspect_db.py)
- [backend/app/webauthn_service.py](backend/app/webauthn_service.py)
- [backend/pytest.ini](backend/pytest.ini)
- [backend/requirements-dev.txt](backend/requirements-dev.txt)
- [backend/requirements.txt](backend/requirements.txt)
- [backend/run.py](backend/run.py)
- [backend/tests/conftest.py](backend/tests/conftest.py)
- [backend/tests/test_api.py](backend/tests/test_api.py)
- [frontend/e2e/lifecycle.spec.js](frontend/e2e/lifecycle.spec.js)
- [frontend/index.html](frontend/index.html)
- [frontend/package-lock.json](frontend/package-lock.json)
- [frontend/package.json](frontend/package.json)
- [frontend/playwright.config.js](frontend/playwright.config.js)
- [frontend/src/App.jsx](frontend/src/App.jsx)
- [frontend/src/api.js](frontend/src/api.js)
- [frontend/src/components.jsx](frontend/src/components.jsx)
- [frontend/src/main.jsx](frontend/src/main.jsx)
- [frontend/src/pages/AccessPage.jsx](frontend/src/pages/AccessPage.jsx)
- [frontend/src/pages/AccountsPage.jsx](frontend/src/pages/AccountsPage.jsx)
- [frontend/src/pages/ChangeMasterPage.jsx](frontend/src/pages/ChangeMasterPage.jsx)
- [frontend/src/pages/ResearchPage.jsx](frontend/src/pages/ResearchPage.jsx)
- [frontend/src/security/aead.js](frontend/src/security/aead.js)
- [frontend/src/security/argon2.js](frontend/src/security/argon2.js)
- [frontend/src/security/bytes.js](frontend/src/security/bytes.js)
- [frontend/src/security/hkdf.js](frontend/src/security/hkdf.js)
- [frontend/src/security/metadataCrypto.js](frontend/src/security/metadataCrypto.js)
- [frontend/src/security/passwordFormatter.js](frontend/src/security/passwordFormatter.js)
- [frontend/src/security/proof.js](frontend/src/security/proof.js)
- [frontend/src/security/recovery.js](frontend/src/security/recovery.js)
- [frontend/src/security/rootKey.js](frontend/src/security/rootKey.js)
- [frontend/src/security/siteDerivation.js](frontend/src/security/siteDerivation.js)
- [frontend/src/security/webauthn.js](frontend/src/security/webauthn.js)
- [frontend/src/security/workflows.js](frontend/src/security/workflows.js)
- [frontend/src/styles.css](frontend/src/styles.css)
- [frontend/tests/api.test.js](frontend/tests/api.test.js)
- [frontend/tests/crypto.test.js](frontend/tests/crypto.test.js)
- [frontend/tools/compare-baseline.js](frontend/tools/compare-baseline.js)
- [frontend/vite.config.js](frontend/vite.config.js)
- [research/baseline-schema.txt](research/baseline-schema.txt)
- [research/database-inspection.txt](research/database-inspection.txt)
- [research/desktop-research-demo.png](research/desktop-research-demo.png)
- [research/mobile-research-demo.png](research/mobile-research-demo.png)
- [research/secure-virtual-prf-demo.png](research/secure-virtual-prf-demo.png)

Generated local directories (not source deliverables): `backend/.deps/` (isolated dependencies), `backend/**/__pycache__/`, `frontend/node_modules/`, `frontend/dist/`, `frontend/test-results/`, and synthetic SQLite files under `backend/tests/runtime/`. They are ignored. Five temporary rendered paper-page PNGs used for read-only review were removed after inspection. No recovery kit or development-device key export was written by the agent.

The safe research PNGs contain only public fingerprints, statuses, a synthetic handle and truncated ciphertext; they do not contain R, generated website passwords or recovery/device secrets.
