# Validation results

## Phone passkey follow-up - 23 October 2026

**61 backend, 37 frontend and 11 browser tests passed; production build passed.**
The final browser run passed all cases together in approximately 5.0 minutes,
including safe cancellation followed by a fresh, genuinely verified passkey retry.
Saved transport hints now reach the browser and creation/assertion timeout hints
are 120 seconds. Required credential/signature/origin/UV/root/PRF checks remain.
The live backend was reloaded, the stopped frontend started, and options-only plus
read-only mobile checks confirmed the live hints and guide. No real SMS or physical
passkey prompt was triggered. Physical phone connectivity remains unconfirmed;
the user reports an error on the phone. See [passkey troubleshooting](PASSKEY_TROUBLESHOOTING.md).


## Final frontend migration — 23 October 2026

**54 backend tests, 34 frontend tests, 10 browser tests passed; production build
passed.** The final browser run completed all ten tests together in approximately
5.0 minutes, Chrome 155.0.8059.85, using synthetic accounts and isolated development
OTP on ports 8011/5181. Existing crypto, persistence/tamper, passkey PRF,
master-rewrap, metadata-edit, rotation, recovery, SMS-only/Both and mobile
assertions remain intact. Added owner/confirmation/stale-version deletion tests,
view-helper tests and a complete redesign-controls browser test.

The recorded benchmark manifest hashes were verified and its raw CSV phases
counted without rerunning benchmarks. All 151 original preserved-file hashes
match, including frozen V1 source/cache, benchmark evidence, crypto modules and
the friend reference. Private-value scans found no actual backend credentials in
frontend source/public/build. Safe empty-form and masked synthetic vault screenshots
were visually reviewed at desktop/mobile sizes; layout checks include 1024, 768
and 390 px widths.

The live backend was positively identified and reloaded once, retaining real
Twilio mode and exposing the tested DELETE operation. A read-only browser smoke
check confirmed the live redesigned login, real-provider label and hidden legacy
key field in passkey mode. No live SMS or physical authenticator ceremony was
requested in this redesign. Prior real SMS delivery/approval is documented in
TWILIO_SMS_VALIDATION.md. See [migration results](UI_MIGRATION_RESULTS.md) for full
scope, exact commands, build sizes and the known physical-device testing boundary.

## Twilio SDK / countdown follow-up — 23 October 2026

**52 backend tests, 30 frontend tests and all 9 browser tests passed**, plus the production build. This adds official SDK wire-contract/error tests, private config/key migration tests, corrected E.164 handling, real 30→0/resend-reset countdown, server Retry-After handling and duplicate-request prevention to the existing root/passkey/SMS lifecycles. Automated tests force isolated development providers and keys; browser ports are 8003/5175, never the live Twilio service. Read-only real Twilio authentication/Verify Service fetch succeeded and confirmed six-digit codes. Credentials are private in ignored `.env`, the example is placeholders only, and the existing factor key is preserved. See [TWILIO_SMS_VALIDATION.md](TWILIO_SMS_VALIDATION.md) for changed files, exact commands, limits and the explicit phone-test status. Earlier sections retain their historical test counts.

## Authentication / experiment extension — 23 October 2026

- **30 backend tests passed**: existing WebAuthn origin/challenge/signature/user-verification checks and root-proof authorization; genuinely random development OTP gating; wrong/expired/exhausted/replayed code rejection; enrolled-phone-only sending; cooldown; same stable factor across different OTP ceremonies; factor/phone ciphertext and database-byte checks; AES-GCM AAD/tamper/wrong-server-key rejection; independent passkey versus SMS method gates; additive old-schema/user/account migration; SMS recovery and stale-session/flow rejection; Twilio HTTPS request/check contract and `approved`-only handling; real-SMS config fails closed without credentials/server key. Twilio transport is mocked for contract tests, not falsely counted as delivered SMS.
- **29 frontend tests passed**: 23 original crypto cases, 5 API error-handling cases, and a new dual-wrapper test that decrypts both to the SAME actual R, checks same site password/fingerprint, rewraps both after a master-password change, rejects old M and rejects SMS/passkey AAD substitution. No generated passwords are logged or saved.
- **5 lifecycle browser tests passed together** in Chrome 155.0.8059.85, including legacy compatibility, unsupported PRF, genuine browser virtual-PRF behavior, SMS-only and Both. The SMS cases read actual CSPRNG codes from a private backend stdout pipe (no test-only OTP-read endpoint), reject wrong OTP/M, verify both-wrapper master change, recover the same R through the offline recovery flow, replace SMS enrollment and regenerate the same password after fresh login. Codes are not delivered by SMS in these tests. Physical phone PRF is not established by the virtual authenticator.
- **1 additional mobile authentication test passed separately** at 390×844: SMS/Both/passkey choices fit the viewport and development mode is explicitly labelled as no SMS delivery. Mobile Research Demo overflow was fixed and is also covered by the full lifecycle suite.
- **Final production build passed**, 45 modules; JS 340.54 kB / 111.02 kB gzip, CSS 8.37 kB / 2.39 kB gzip.

Commands run from the project root/backend or frontend as appropriate:

```powershell
python -m pytest version_2/backend/tests/test_api.py version_2/backend/tests/test_sms.py -q -o cache_dir=version_2/backend/tests/runtime/auth-verified-cache --basetemp=version_2/backend/tests/runtime/auth-verified-tests
cd version_2/frontend
npm test
npm run build
npm run test:e2e
npm run test:e2e -- mobile-auth.spec.js
```

Windows sandbox restrictions required native-library/child-process execution access for Python crypto, Node/Vite, Chrome and Jupyter. The successful results above are from actual reruns with that access, not the earlier sandbox-blocked attempts.

Benchmark evidence is retained under [benchmarks/](benchmarks/README.md): the actual first full run and a final run with more precise per-runtime version provenance are preserved independently. Consult the **current successful** [RUN_MANIFEST.json](benchmarks/RUN_MANIFEST.json), [BENCHMARK_RESULTS.md](benchmarks/BENCHMARK_RESULTS.md), run-specific CSVs/figures and saved executed notebooks for exact timing evidence. The runner checks source stability during measurement, recomputes statistics from every raw observation, validates saved outputs and verifies notebook PNG bytes match exported figure files. Version-1's pre-existing Vite cache diff is preserved; no V1 production code/configuration was edited.

Final successful run: `run_20261022T185703_057881Z`, finished 22 October 19:00:35 UTC (23 October 00:30:35 Asia/Calcutta). **720 measured observations + 72 retained warm-ups**, 5 raw timing CSVs, 6 computed statistics/summary CSVs, 5 reviewed 300-DPI PNG figures and 3 genuine output-bearing executed notebooks. A separate `python run_all_benchmarks.py --validate-only` passed with all recorded hashes matching; all 10 saved notebook graph outputs match the corresponding exported PNG bytes. In this run: native V1 generation mean 86.242 ms; actual V2 JS/WASM cryptographic unlock mean 208.616 ms; V2 already-unlocked generation mean 0.361 ms. These are different operations/runtimes, not a blanket speedup ratio. Paper-baseline native memory-sweep mean is 91.197 ms; the other two baseline blocks retain their own independently measured values. See the linked report for SD/median/p95 and session results.

Still requiring user hardware/provider setup: real Twilio credentials, Verify Service eligibility, receipt of actual SMS on the enrolled phone, and physical Android/browser PRF interoperability. These are not claimed as completed by automated tests. Configure real SMS using [AUTHENTICATION_METHODS.md](AUTHENTICATION_METHODS.md) and `backend/.env.example`. The terminal provider is development only, and SMS fallback is explicitly weaker/server-assisted.

## Registration connection follow-up

The reported registration JSON parsing error was reproduced as a missing backend: Vite was listening on 5174, while port 8002 refused connections and `/api/health` through Vite failed. Started the backend, confirmed direct/proxied health, and hardened the API client for empty/non-JSON proxy errors, network failures and no-content responses without echoing raw response bodies. The dev server now redirects IP-address HTML navigation to the configured localhost WebAuthn origin.

Follow-up checks: **28 frontend tests passed** (23 crypto + 5 API regression cases); production build passed (332.40 kB JS / 108.64 kB gzip). A headless Chrome smoke check on the live dev server verified the localhost redirect, a simulated empty 502 with readable guidance, and a real registration-start request reaching device setup. It stopped before credential registration/root generation, leaving no test vault or device. The original full backend/browser-suite results below remain the earlier validation record; those complete suites were not rerun against the user's running dev servers for this connection fix.

## Original full implementation validation

Completed 20 October 2026, Windows / Python 3.13 / Node 24.11.0 / Chrome 155.0.8059.80. All values used by automated tests are synthetic. No real user secret was inspected, logged or written into test fixtures.

| Check | Final result |
|---|---|
| Browser crypto unit tests (`npm test`) | **23 passed, 0 failed**, ~3.34 seconds |
| FastAPI / SQLite / real WebAuthn verifier tests (`python -m pytest version_2/backend/tests -q`) | **17 passed, 0 failed**, ~2.28 seconds |
| Full browser suite (`npm run test:e2e`) | **3 passed, 0 failed**, ~27.4 seconds including servers |
| Frontend production build (`npm run build`) | Passed: 44 modules; JS 332.05 kB / gzip 108.50 kB; CSS 8.27 kB |
| Backend compile/import checks | Passed; routes import with installed native crypto dependencies |
| Actual baseline synthetic comparison (`npm run demo:compare`) | Passed; actual V1 outputs change for M/U/D; V2 outputs remain stable; recovery preserves output |
| Values-free populated SQLite audit | Passed; `research/database-inspection.txt` |
| Browser storage | localStorage/sessionStorage both empty in lifecycle test; source has no app persistence calls |
| Metadata ciphertext bit flip | Real UI rejects modified SQLite record after fresh login |
| Desktop/mobile visual QA | Reviewed safe Research Demo screenshots; mobile viewport 390×844 has no page overflow |
| Version-1 freeze | No Version-1 changes made by this implementation. The pre-existing `.vite/deps/_metadata.json` diff remains; no other baseline tracked diff |
| Physical authenticator validation | **NOT PERFORMED**; virtual browser PRF succeeded, physical Windows Hello/key support remains unknown |

There are 43 final automated test cases across the three suites. Some cases check multiple required properties. Secure-mode browser tests use a Chrome virtual CTAP2.1 authenticator with actual browser `prf.results.first`, and production server signature/origin/UV verification. This establishes integration correctness in that fixture, not physical hardware support.

## Required-property coverage

| Required property | Evidence |
|---|---|
| 1. Secure R generation | `crypto.test.js`: CSPRNG-backed newRoot and 100 distinct roots; implementation calls getRandomValues |
| 2. R is 256 bits | Exact 32-byte assertion |
| 3. Root encrypt/decrypt | AES-GCM round trip; 48-byte ciphertext/tag, 12-byte nonce |
| 4. Wrong MP-derived key | Wrong M rejects root GCM authentication |
| 5. Wrong device key | Random wrong device value rejects root GCM authentication |
| 6. Correct two factors | Correct M/device decrypt exact R |
| 7. Deterministic password | Repeated same inputs produce same output |
| 8. Different AccountID | Distinct random ID changes output |
| 9. Different revision | Revision+1 changes output |
| 10. Username edit stable | Encrypt/decrypt edited metadata, same site output; real UI edit test |
| 11. Domain edit stable | Same unit + UI coverage with AccountID unchanged |
| 12. M change same R | Rewrap/relogin preserves fingerprint; old M rejected |
| 13. M change same site password | Unit + compatibility UI + Secure virtual-PRF UI |
| 14. Recovery same R | Recovery AEAD, new M/device wrapper, identical fingerprint |
| 15. Recovery same site password | Unit + both browser modes after replacement-device login |
| 16. Metadata encrypt/decrypt | Exact object round trip |
| 17. Metadata tampering rejected | One-byte modification rejects; user/account/revision/version swaps reject; actual database modification rejected by UI |
| 18. Site password not persisted | Real generated passwords searched in SQLite bytes; no storage columns/requests |
| 19. M not persisted | Known synthetic M1/M2/M3 searched; unknown secret fields rejected without reflection |
| 20. Plaintext R not persisted | Test CSPRNG root bytes searched raw/hex/base64url; recovered R searched again |
| 21. K_MP not persisted | Known runtime Argon2 key searched raw/base64url in actual database |
| 22. K_device not persisted | Development key raw/encoded searched; public serializer excludes PRF extension output |
| 23. K_unlock not persisted | Actual derived unlock key searched raw/base64url |
| 24. Recovery secret not persisted | Registration and rotated secret searched; key never sent to API |
| 25. Version dispatch | Version 1 works; unknown derivation/format versions reject; no silent migration |
| 26. Rotation cancellation | UI candidate then cancel preserves revision 0 and old output |
| 27. Confirmation-only commit | API rejects omitted/false confirmation; explicit UI commit advances exactly one revision; stale writes reject |
| 28. Cross-user access | Other user cannot list/edit/rotate first user's record; returns 404 |

Additional checks: independent Argon2id vector, policy character classes and rejection rules, HKDF context separation, wrapper mode/user AAD, root authorization signatures, challenge expiry/single-use, real WebAuthn bad signature/origin/challenge/credential/UV rejection, unsupported PRF detection without fallback, session revocation after rewrap/recovery, old-credential replacement, backend reconstruction with persisted records, frontend refresh requiring unlock, best-effort pagehide lock and fresh unlock after page-cache event.

## Persistence experiment details

`frontend/e2e/lifecycle.spec.js` runs the real React app against a fresh SQLite file under `backend/tests/runtime/`. It retains known test-only M/password/recovery/development-factor values solely in runtime memory, plus test-only CSPRNG observations. It scans actual SQLite bytes for plaintext strings and raw/hex/base64url random secret encodings. The intentionally public PRF evaluation salts are excluded from secret classification. It then derives K_MP, K_unlock, K_site and K_metadata and recovers R inside the browser, comparing raw/base64url encodings against a memory copy of database bytes. Only pass/fail leaves that comparison, not the secret values. Root and intermediate byte arrays are wiped where reachable.

localStorage/sessionStorage are checked empty. No IndexedDB/service-worker code exists. Screenshot/trace/video and error-page snapshots of recovery/input screens are disabled. Safe Research Demo screenshots include only fingerprints, statuses, public test identifiers and truncated ciphertext. Deliberate user-held recovery/device exports are separate from application-managed persistence and are not created by the automated lifecycle.

The storage experiment is a reproducible development test, not a universal proof about OS swap, browser internals, external clipboard/history, browser-managed form saving or malicious instrumentation. No such absolute claim is made.

## Root/master/recovery invariants

The unit suite explicitly serializes a wrapper, wipes the first root reference, reloads and decrypts it, then checks F1=F2. A separate MP-change case unwraps under MP1, rewraps SAME R under MP2 with fresh salt, checks the root fingerprint and exact site output unchanged, and verifies MP1 now fails. Recovery creates an independent wrapper, simulates forgotten M/lost device, rewraps the recovered R using new M/device and checks unchanged output. Both complete UI paths repeat the applicable operations with live server persistence and login.

## SQLite audit scope

The recorded final synthetic database has two completed users (compatibility and secure virtual-PRF), one active public WebAuthn credential, and two encrypted account rows. The unsupported-PRF test leaves no completed user. The compatibility row is intentionally corrupted at the end to test rejection; the secure row remains a valid ciphertext record. No test recovery/device secrets are saved for future login. These databases are disposable fixtures, not a seeded production vault.

The audit prints all actual schema fields and non-null counts, then confirms forbidden plaintext columns are absent. It does not pretend column names prove contents: byte-search tests supply complementary evidence. A fresh ordinary vault starts empty.

## Verification environment notes

Network dependency installation required approved elevated access. Windows sandbox policy also blocked native cryptography DLLs and Vite/Node/Chrome subprocesses; those checks were run through approved elevated tool calls. Versions actually tested: FastAPI 0.119.0, uvicorn 0.37.0, py_webauthn 2.8.0, cryptography 48.0.1, pytest 8.4.2, httpx 0.28.1, hash-wasm 4.12.0, noble-ed25519 3.0.0, React 19.3.1, Router 7.18.4, Vite 8.3.4, Playwright 1.61.1. Production dependency versions are pinned and npm transitive versions are locked.

An early browser harness run failed because worker config recalculated its database filename; the path now propagates through the worker environment. A subsequent recovery-form wait failed once; the harness now checks native form validity and explicitly waits for the recovery result/error. Final complete runs passed after those harness changes and the pagehide lock change. No failed intermediate run is presented as final success, and physical-authenticator support is not inferred from virtual tests.
