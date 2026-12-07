# Version 2 cryptographic design

## Added authentication profiles (23 October 2026)

The original passkey/random-root specification below remains valid for Secure PRF Mode. [AUTHENTICATION_METHODS.md](AUTHENTICATION_METHODS.md) now specifies SMS-only and Both profiles: an independent SMS-AAD root wrapper combines Argon2id(M) with a stable random 256-bit SMS factor, never the changing code. The server persists that factor/phone only encrypted with a separate server key outside SQLite. With Both, the passkey and SMS wrappers encrypt the SAME R. SMS adds server/carrier/SIM-swap trust and weakens the independently available unlock path. The new schema is additive, preserving old users/accounts and the production Argon2 settings. Root-holder proof, stable account derivation, rotation and offline recovery are unchanged. Master changes rewrap all enabled methods.

The research change is separation of the human master password from deterministic website-password generation. It is not the number of algorithms used. Version 1's `U || D || M || S` is replaced by a random root and stable account identity. Master-password/root/site processing runs in the React browser client. FastAPI verifies public proofs and stores opaque root/account ciphertexts in SQLite; SMS fallback separately adds server-side protection and OTP-authorized release of its random factor.

## Root and unlock

1. Browser `crypto.getRandomValues(new Uint8Array(32))` generates R: 256 random bits. The user never chooses or types R. `Math.random`, timestamps, and UUIDs are not used for secrets.
2. A 16-byte random AuthSalt is generated per wrapping operation. It is public and persisted.
3. `hash-wasm` 4.12.0 computes Argon2id v1.3 over exact UTF-8 master-password bytes: memory 65,536 KiB (64 MiB), iterations 3, parallelism 2, output 32 bytes. No Unicode normalization or trimming is applied to passwords. These parameters make guessing expensive and memory hard; they do not make it impossible. This research profile requires a browser with sufficient memory. Parameters are fixed by crypto version 1, rather than accepted unbounded from a server response.
4. Secure Mode obtains a 32-byte WebAuthn PRF output from the registered credential using a fixed per-user random 32-byte PRF evaluation input. Creation requests `prf: {}` and a subsequent get ceremony requests `prf.eval.first`. The browser result is inspected. `enabled` at creation alone is insufficient. The extension output stays in the browser; serialization explicitly excludes `clientExtensionResults`. Authenticator private keys are never extracted.
5. `K_unlock = HKDF-SHA256(K_MP || K_device, salt=32 zero bytes, info=UTF8("password-manager-root-unlock-v1"), L=32)`. Both inputs are exactly 32 bytes, so binary concatenation is unambiguous.
6. AES-256-GCM encrypts the 32-byte R under K_unlock with a new random 12-byte nonce and a 128-bit tag appended to ciphertext. Associated data is the compact JSON array `["root",1,user_id,mode]`. The wrapper is 48 bytes. Mode and user substitution therefore fail authentication.
7. On unlock, either wrong factor yields a wrong key and a rejected GCM tag. No separate master-password hash/verifier is stored. The public root authorization key is an indirect check of a recovered high-entropy R, not a verifier of M alone.

Research Compatibility Mode must be selected explicitly. It substitutes a newly generated, user-held 32-byte development key for K_device. The app displays/downloads this key once and never stores it in its database or browser storage. It is copyable and is not an authenticator-bound PRF. If a real credential was registered before switching to compatibility, that credential remains verified on login too. Compatibility can also be used without any WebAuthn credential, in which case the UI truthfully says not verified. No Secure Mode claim applies to compatibility accounts. Switching modes on an existing vault requires recovery and rewrapping.

## Independent keys

All following HKDF operations use SHA-256, 32 zero salt bytes and 32 output bytes:

| Context | Purpose |
|---|---|
| `site-password-generation-v1` | K_site derived from R |
| `account-metadata-encryption-v1` | K_metadata derived from R |
| `root-authorization-ed25519-v1` | Ed25519 seed derived from R |
| `root-recovery-encryption-v1` | Recovery encryption key derived from independent 32-byte recovery secret |

The zero HKDF salt is intentional: these inputs already have high entropy (or are the fixed-width factor combination). Context strings provide domain separation. HKDF is not being used to harden a human password; Argon2id performs that job.

## Deterministic derivation, version 1

AccountID is 16 fresh random bytes, encoded without base64url padding for transport. It is independent of display name, username and domain. Each new account has revision=0, derivation_version=1, format_version=1.

`message = UTF8("account-password-v1") || AccountID[16] || UINT32_BE(revision) || UINT32_BE(derivation_version)`.

`material = HMAC-SHA256(K_site, message)`.

Formatter 1 expands material into a deterministic byte stream: block i (starting at zero) is `HMAC-SHA256(material, UTF8("password-format-v1") || UINT32_BE(i))`. The stream continues across rejected samples/candidate strings. The alphabet is the concatenation, in this order, of enabled uppercase A–Z, lowercase a–z, digits 0–9 and the exact allowed-symbol string. Symbols must be unique printable ASCII punctuation; no duplicated or letter/digit symbols are accepted. Length is an integer 8–128 and at least one class must be enabled.

For an alphabet of n characters, discard any byte b ≥ `256 - (256 mod n)` and select index `b mod n` from accepted bytes. Generate a whole string of the requested length; reject and regenerate it unless every enabled character class occurs. This avoids simple modulo bias and gives a uniform distribution over the allowed strings under the pseudorandom-stream assumption. There is a defensive limit of 100,000 whole-string attempts. Policies are validated before formatting.

The exact allowed-symbol order and policy affect output, so the entire policy is encrypted and preserved. Existing account policy cannot be edited through the normal metadata form. Create a new account to intentionally adopt a different policy. Version dispatch maps are explicit: unknown derivation/format versions reject rather than silently migrate. No version 2 algorithm or bulk migration is invented.

## Metadata and rotation integrity

AES-GCM under K_metadata encrypts JSON containing display_name, username, domain and policy. Every write uses a fresh 12-byte nonce. AAD is compact JSON `["metadata",1,user_id,account_id,revision,derivation_version,format_version]`. Ciphertext bit changes, cross-user/account swaps, or revision/version edits fail authentication. Whole-record rollback to a previously valid snapshot is not detectable without an external freshness anchor.

The current revision is authoritative. A candidate revision=current+1 exists only in browser memory. Cancel sends no update. The explicit confirmation request atomically replaces encrypted metadata, nonce and revision, using a record_version compare-and-swap. Metadata is re-encrypted because revision is in its AAD. The backend rejects missing/false confirmation, revision jumps, stale writes and cross-user access. It cannot independently know whether the website accepted the password; that assertion is supplied by the user. There is no optional rollback feature.

## Root authorization and recovery trust boundary

The client uses `@noble/ed25519` 3.0.0 to derive a signing seed from R under its separate context. SQLite stores only the public key. The seed is wiped after each signing operation. Registration, login and recovery complete by signing a random 32-byte, five-minute, single-use server challenge. A WebAuthn assertion alone grants no account session until the root proof succeeds. Recovery can therefore authorize replacing a lost device without sending the recovery secret, R, or a reusable secret verifier to FastAPI. The server verifies Ed25519 with Python cryptography.

Recovery/change tickets are bound to user, purpose, expiry and security epoch. A commit is an atomic epoch compare-and-swap; successful changes invalidate old sessions and competing stale tickets. Root public identity and the demo fingerprint must be preserved. Normal master-password change first performs a fresh old-MP/device unlock; Secure Mode obtains the device PRF again for the new wrapper. Recovery verifies the root proof against the already stored public key before replacing the credential/wrapper. This extra signature authenticates authorization; it does not generate website passwords or replace either unlock factor.

## Lifecycle and persistence

R is generated in browser memory, encrypted before transmission, decrypted only while unlocked, and used through separated keys. Logout overwrites the reachable root byte array and unmounts password/metadata state. The client locks after 10 minutes of inactivity; server bearer sessions expire after 30 minutes and live only in process memory. Refresh/restart requires a new unlock. Displayed passwords expire after 60 seconds. No application localStorage, sessionStorage, IndexedDB, service worker or analytics are used.

JavaScript strings, WASM heaps, browser internals, GC copies, crash dumps, swap and OS clipboard history cannot be reliably erased by this application. Wiping reachable byte arrays is best effort, not guaranteed memory sanitization. Recovery kits and development-device downloads are explicit user-held exports and must be protected offline. They never include R. The no-persistence claim concerns application databases/storage/logging, with those deliberate user-held exports clearly separated.

A truncated 8-byte SHA-256(R) fingerprint is persisted solely as `demo_fingerprint`, allowing a before/after comparison across restarts. It is nonsecret, never used for authentication or password derivation, and not a substitute for R. It leaks a stable correlation identifier; a non-demo deployment can omit it. The root authorization public key separately provides the cryptographic identity check.

Primitives have distinct jobs: Argon2id hardens M, WebAuthn PRF supplies the possession-controlled factor, HKDF separates keys, AES-GCM encrypts/authenticates, HMAC produces deterministic material, and Ed25519 authorizes root-holder actions. These are not layers of repeated encryption.

## References and reproducibility

- [W3C PRF explainer](https://github.com/w3c/webauthn/blob/main/explainers/prf-extension.md): client PRF operation and credential/origin scoping.
- [py_webauthn registration documentation](https://duo-labs.github.io/py_webauthn/registration.html): server registration verification.
- [hash-wasm source and API](https://github.com/Daninet/hash-wasm): browser Argon2id implementation.
- [noble-ed25519 source](https://github.com/paulmillr/noble-ed25519): signature implementation and key format.

Argon2 golden vector: password `vector-password`, salt sixteen `01` bytes, the parameters above → base64url `oTp-nfwlnkCK1VcFkGAcuW92nkhTivOZ7F396D8dIFU`. Verified independently with Python argon2-cffi and hash-wasm. All values in this vector are synthetic test inputs, not user secrets.
