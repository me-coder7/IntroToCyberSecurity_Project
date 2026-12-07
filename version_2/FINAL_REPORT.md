# Version 2 completion report

## Extension status — 23 October 2026

This original A–M report is retained as history. New work is documented in [AUTHENTICATION_METHODS.md](AUTHENTICATION_METHODS.md), [benchmarks/README.md](benchmarks/README.md), [methodology](benchmarks/EXPERIMENT_METHODOLOGY.md), and the generated [benchmark results](benchmarks/BENCHMARK_RESULTS.md). Passkey, SMS-only and Both profiles preserve the same-root architecture; SMS is a weaker server-assisted fallback. Current validation evidence is recorded at the top of [TEST_RESULTS.md](TEST_RESULTS.md). Existing presentation files describe the earlier validated snapshot; use the selected new measured graphs/summary tables with their operation/runtime caveats for the updated presentation.

## A. Files created

All authored deliverables are inside `version_2/`. [FILES_CREATED.md](FILES_CREATED.md) lists each source, configuration, test, document and safe research artifact. Dependency trees, compiled output, runtime databases and temporary caches are excluded from that deliverable inventory and identified separately. No root-level comparison file was needed.

## B. Version-1 files modified

**NONE by this work.** The initial Git status already showed `version_1/frontend/node_modules/.vite/deps/_metadata.json` modified (9 insertions / 9 deletions). That pre-existing cache change was preserved. The final Git diff has the same single baseline path; no baseline source, documentation or database changed. The actual generator was imported read-only using `python -B`, and its SQLite schema was read with `mode=ro`.

## C. Architecture

React/Vite/React Router/CSS remains the frontend, FastAPI the Python backend and SQLite the storage layer. Browser-only Argon2id produces K_MP; an actual credential PRF produces K_device in Secure Mode. HKDF of their fixed-width concatenation derives K_unlock. AES-256-GCM wraps a browser-random 256-bit R. R independently derives K_site, K_metadata and a root-authorization signing seed. API sessions require a root proof; Secure Mode also requires server-verified WebAuthn. The backend sees public verification data and ciphertext only. Compatibility Mode is explicit, separately labeled and uses a copyable user-held development key; it is excluded from physical-factor claims.

## D. Root lifecycle

R is generated once by getRandomValues, never chosen/typed/displayed. It is encrypted client-side before any persistence. SQLite retains a normal MP+device wrapper and an independent recovery wrapper, with nonces and versions. Unlock decrypts R in temporary memory. Only an eight-byte SHA-256 fingerprint is displayed and persisted for demo comparison. Site/metadata/signing keys are separately derived and reachable buffers wiped after use. Logout/pagehide clears the root and unmounts secret UI state; idle lock is 10 minutes. Browser refresh requires unlock. JavaScript/GC/WASM copies, swap and clipboard are explicitly outside guaranteed erasure.

## E. WebAuthn result

Chrome **155.0.8059.80** with a **virtual CTAP2.1 PRF authenticator** returned actual PRF extension output and passed Secure Mode registration, wrong-M rejection, re-login, M change, recovery and new-credential login. A separate virtual authenticator without PRF was correctly reported Unsupported and could not continue in Secure Mode. Compatibility lifecycle also passed. **No physical Windows Hello, phone or hardware key was tested; genuine physical-authenticator support remains unverified.** See [WEBAUTHN_PRF_NOTES.md](WEBAUTHN_PRF_NOTES.md).

## F. Database storage

Exact fields:

```text
users:
  id, handle, auth_salt, prf_salt, mode, crypto_version,
  encrypted_root_key, root_nonce,
  recovery_encrypted_root, recovery_nonce, recovery_crypto_version,
  auth_public_key, demo_fingerprint, security_epoch
credentials:
  user_id, credential_id, public_key, sign_count, transports, prf_supported
accounts:
  account_id, owner_user_id, encrypted_metadata, metadata_nonce,
  revision, derivation_version, format_version, record_version
```

No plaintext M/R/recovery secret, derived secret keys, generated site password or plaintext account metadata is stored. The actual populated audit is [research/database-inspection.txt](research/database-inspection.txt); it prints only fields/counts. Browser tests also scan actual SQLite bytes for known temporary secrets. Explicit user-held recovery/device exports contain their designated secret but never R; they are not app database/browser storage.

## G. Website derivation

`K_site = HKDF-SHA256(R, info="site-password-generation-v1")`.

`material = HMAC-SHA256(K_site, UTF8("account-password-v1") || AccountID[16] || UINT32_BE(revision) || UINT32_BE(derivation_version))`.

FormatVersion=1 expands this material with HMAC-counter blocks. It rejection-samples alphabet indices to avoid byte-modulo bias and rejects complete strings missing an enabled character class. Exact policy (length/classes/symbol order) is encrypted and retained. Username/domain do not enter derivation. Unknown versions reject; there is no automatic migration. The precise specification is in [IMPROVED_CRYPTO_DESIGN.md](IMPROVED_CRYPTO_DESIGN.md).

## H. Recovery

Use identifier + high-entropy recovery key to decrypt the recovery wrapper locally, recovering SAME R. Choose new M, enroll/test a replacement PRF credential (or explicitly choose a new development factor), generate fresh AuthSalt and wrappers, and sign a server challenge with the existing-root authorization key. The server atomically commits, replaces the old credential, increments the epoch and revokes sessions. Save/acknowledge the new recovery kit: recovery rotates that secret. Existing account derivations remain unchanged. Old M is never recovered. Loss/theft consequences are documented in [RECOVERY_DESIGN.md](RECOVERY_DESIGN.md).

## I. Master-password change proof

Fresh old-M/device unlock → same R → fresh AuthSalt → new-M/device wrapper. Unit tests and both complete browser modes prove identical before/after root fingerprint and exact generated password. Secure browser tests also reject an incorrect M and log in with the new M after rewrap. Account records/revisions are unchanged. The recovery wrapper is preserved during an ordinary M change.

## J. Actual Version-1 comparison

Version 1 authenticates through development mobile OTP and sends M to FastAPI for each generation. It derives using U/D/M/S and the documented paper conversion, stores plaintext U/D/S/L, lacks an M verifier/recovery, and immediately replaces salt on change. It has no U/D or master-password edit endpoints; the read-only generator demonstration varies those actual inputs and observes changed output. Version 2 introduces independent R, local factors/crypto, stable AccountID, encrypted metadata, authenticated tamper detection, explicit versions, recovery and staged revision commit. Both avoid storing generated passwords. [VERSION_COMPARISON.md](VERSION_COMPARISON.md) contains the detailed evidence table.

## K. Tests

**23 crypto unit cases + 17 backend cases + 3 browser scenarios passed (43 total), no final failures.** Frontend production build and backend import/compile checks passed. Baseline synthetic comparison passed. Required 28 properties, known-secret storage scan, fingerprint reload, MP change, recovery, wrong-device rejection, metadata tampering, cross-user isolation, stale-write rejection, unsupported PRF and responsive layout are covered. Physical authenticator and real external-site password acceptance were not performed; tests use virtual fixtures and explicit external-update simulation. See [TEST_RESULTS.md](TEST_RESULTS.md).

## L. Build/run from ICS_Project

```powershell
# One-time standard setup
python -m venv version_2/backend/.venv
& .\version_2\backend\.venv\Scripts\python.exe -m pip install -r version_2/backend/requirements-dev.txt
npm --prefix version_2/frontend ci

# Terminal 1
& .\version_2\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir version_2/backend --host 127.0.0.1 --port 8002 --no-access-log

# Terminal 2 (from ICS_Project)
npm --prefix version_2/frontend run dev

# Checks (stop manual servers before browser tests)
& .\version_2\backend\.venv\Scripts\python.exe -m pytest version_2/backend/tests -q
npm --prefix version_2/frontend test
npm --prefix version_2/frontend run build
# Activate this venv before browser/compare tests so their python resolves correctly:
& .\version_2\backend\.venv\Scripts\Activate.ps1
npm --prefix version_2/frontend run test:e2e
npm --prefix version_2/frontend run demo:compare
```

Open **http://localhost:5174**; backend is `http://127.0.0.1:8002`. This workspace also has isolated `.deps` and can start with the already-tested `python version_2/backend/run.py`. See [README.md](README.md) for DB inspection and environment configuration. No public deployment was performed.

## M. Known limitations

Physical PRF support varies and remains untested here. Virtual tests do not certify hardware. Synced passkeys are not necessarily single-device-bound. A stolen recovery secret plus wrapper, both normal factors, or exposed runtime R compromises derivations. Malicious served JavaScript/client malware can steal secrets. No external-origin release binding, trusted anti-rollback anchor, multiple-active-device enrollment, revision rollback UI, separate recovery-key renewal screen, production rate limiting/distributed sessions, or hardened deployment is provided. Browser/OS memory and clipboard erasure cannot be guaranteed. The user confirms external-site acceptance; the manager cannot observe it. Backups of encrypted wrappers AND account identity/policy/revisions are needed; recovery key alone is not a backup. This is a research prototype, not a claim of perfect security.

The implemented and tested result is the requested architectural separation: Version 1 retains direct human-master-password derivation, while Version 2 preserves no generated-password storage and uses a random 256-bit root protected by master-password and authenticator-PRF factors in Secure Mode. The physical-authenticator validation boundary and explicit compatibility alternative remain visible throughout the code, UI and documentation.
