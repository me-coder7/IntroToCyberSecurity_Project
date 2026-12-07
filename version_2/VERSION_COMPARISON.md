# Actual Version 1 versus Version 2

Current additions: V2 now offers passkey PRF, SMS fallback or Both with separate wrappers of the same R; SMS is explicitly weaker/server-assisted. The original comparison below predates this extension. See [authentication design](AUTHENTICATION_METHODS.md) and the [actual experimental evaluation](benchmarks/README.md). The latter invokes the frozen V1 module, separates V2 crypto unlock/generation and avoids equivalent-security or blanket-speedup claims.

Evidence was read from the five scanned pages of `../p-6.pdf`, all five baseline research documents, `../version_1/backend/app/main.py`, `database.py`, `services/original_password_generator.py`, `otp_service.py`, `session_service.py`, frontend access/accounts pages, stylesheet, and the baseline tests. Version 1 was not edited, executed against its database, or launched during this work. A pre-existing modified Vite cache file was present before work; it is left as found.

The paper's page 31 equation, page 32 algorithm and examples, page 33 screenshots/security discussion, and page 34 conclusion were reviewed directly as rendered images. Its explicit Argon2id parameters are 64 MiB, t=3, p=2, 256-bit output. Its worked hash/password are inconsistent, its salt example is only 64 decoded bits despite its 128-bit label, and its later field order differs from equation (1). Version 1 documents these ambiguities; Version 2 does not claim compatibility with the printed vector or paper accumulator mapping.

| Property | Version 1: actual baseline | Version 2 |
|---|---|---|
| Stack | React/Vite/Router/CSS, FastAPI, SQLite | Same stack; independent implementation |
| Password root | Human M appears directly in `UTF8(U || D || M || S)` | Random browser-generated 32-byte R |
| Login/device | 6-digit, 5-minute mobile OTP; development OTP printed in terminal; no retry cap | Server-verified WebAuthn + root proof; Secure Mode PRF enters unlock KDF |
| M authentication | No M verifier; OTP-only login; wrong M produces different site output | Incorrect factors fail authenticated root unwrap before account access |
| Secret processing | M sent to FastAPI for every generation/change request | Browser handles M, Argon2, PRF, root, recovery and generated passwords |
| Site derivation | Argon2id(U || D || M || S, UTF8(S)); accumulator/XOR mapping | HKDF-separated K_site; HMAC over binary AccountID/revision/version; rejection-sampled formatter |
| Generation identity | Exact U and D, per-account 16-byte salt S encoded as 32 hex characters | Random 16-byte AccountID, revision and versions |
| M change | No dedicated change-MP API; supplying a different M to generator changes results | Fresh factors rewrap the same R with fresh AuthSalt/nonce; site outputs unchanged |
| Forgotten M | OTP cannot recover site passwords; no recovery | Independent recovery wrapper restores R, new M/device, same account passwords |
| Username edit | U is a derivation input; no account-edit API/UI; varying U in actual generator changes output | Encrypted metadata edit; AccountID unchanged; output unchanged |
| Domain edit | D is a derivation input; exact spelling, no normalization; no edit API/UI | Encrypted metadata edit; output unchanged |
| Rotation | `change_account_password` immediately replaces salt, no history/confirmation | Local candidate revision; cancel retains old; explicit user confirmation commits with CAS |
| Account metadata | Plaintext website_user_id, domain, salt, password_length | AES-GCM encrypted display/username/domain/policy; public AccountID/revision/versions |
| Metadata tamper | No cryptographic metadata authentication; salt changes alter output | GCM verifies ciphertext and AAD binding identity/revision/versions |
| Version migration | Fixed algorithm; no stored derivation/format dispatch | Stored derivation/format versions; unknown versions reject; no automatic migration |
| Site passwords stored | No; temporary API response and React state | No; generated only in browser, 60-second display expiry |
| Root key | Not applicable | Encrypted root/recovery wrappers only; no plaintext R storage |
| Password policy | A–Z/a–z/0–9; positive L, default 10; saved per account | Fixed encrypted policy, 8–128, selected classes/symbol alphabet |
| Account uniqueness | Exact (owner,U,D) duplicate rejection | Unique random AccountID; duplicate display metadata is permitted |
| User identifier | Persisted mobile number, no ownership proof except OTP | Persisted user-selected handle; no telephone/email ownership claim |
| Sessions | Memory-only bearer, 30 minutes; contains ID/expiry | Memory-only bearer, 30 minutes; user/epoch; root proof required; revoked on rewrap/recovery |
| Recovery tradeoff | Forgotten M permanently loses derived outputs | Stolen recovery key plus recovery ciphertext compromises R; recovery intentionally bypasses normal factors |

## Reproducible comparisons

From `version_2/frontend`, run `npm run demo:compare`. It imports the ACTUAL Version-1 generator read-only using `python -B`, feeds synthetic values, and checks changes in M/U/D. It prints only CHANGED/UNCHANGED statuses, never passwords. No baseline database is opened or mutated. Python argon2-cffi must be available; add `argon2-cffi` to your test venv if necessary. This is a generator comparison, not a claim that Version 1 has edit-MP/U/D endpoints.

The Version-2 crypto tests and browser lifecycle verify the same R fingerprint/site output after rewrapping, metadata edits, fresh login and recovery; revision changes do change output. `python -m app.tools.inspect_db` shows exact V2 columns and populated counts without row values. To inspect the baseline's actual schema without writes, use SQLite read-only mode; see `research/baseline-schema.txt` for the inspected column names. The comparison page also displays this table's central differences alongside the current root fingerprint and observed encrypted account count.

## Research motivation and limits

With Version 1's known U, D, S, L and a leaked site password, an attacker can evaluate the real generator under candidate human M values and compare outputs offline. The public salt raises uniqueness and blocks useful shared precomputation; it is not an additional secret with 128 bits of guessing protection after database theft. OTP is not in that derivation.

In Secure Version 2, a leaked site output tests hypotheses about a random high-entropy R. Human M guesses do not generate that output without recovering R, and recovering R from the normal wrapper also needs the credential's PRF output. If the attacker obtains both factors and the wrapper, steals R/runtime state, or obtains the recovery secret plus wrapper, the protection is defeated. The copyable development key is expressly excluded from hardware-factor comparison claims. A synchronized passkey is also not necessarily bound to one physical device.

No published security proof, formal model, physical-authenticator certification or performance superiority is claimed. Framework parity controls one comparison variable; it does not make the two prototypes identical in every engineering choice.
