# Proposed architecture and recovery flow

## Revised abstract

Password managers reduce the burden of remembering unique credentials, but a design that derives every site password directly from the master password couples all credentials to one human-selected secret. Changing that secret can also change every derived password. This paper proposes a root-key architecture that separates account recovery from deterministic password generation. At setup, the client generates a uniformly random 256-bit root key R and encrypts it in a primary wrapper protected by a master-password-derived key and a device-specific secret. A separate recovery code protects an independent encrypted wrapper of the same R. Website passwords are derived deterministically from R and versioned, unambiguously encoded account inputs, so changing the master password does not change site outputs. Recovery decrypts the recovery wrapper, registers a replacement device key where needed, and re-encrypts the original R under a key derived from the new master password and device key. The recovery code is a high-entropy bearer secret; optional TOTP is an authorization factor and is not used as encryption key material. We describe the construction, workflow, threat boundaries, and limitations, and identify the measurements required for future evaluation.

## Revised design section

### Key hierarchy and enrollment

Let `K_MP = Argon2id(MP, AuthSalt, parameters)`. The client creates an independent random `K_D` and derives `K_enc = HKDF-SHA-256(IKM=K_MP, salt=K_D, info=accountId || formatVersion || "primary-root-key", L=32)`. It generates `R <- CSPRNG(32 bytes)` once. The client stores `AES-256-GCM(K_enc, R, nonce, AAD)` with a fresh 96-bit nonce. AAD binds the account identifier, purpose, and format version.

A recovery code is generated independently with 256 bits of entropy. With random `RecoverySalt`, the client derives `K_rec = HKDF-SHA-256(IKM=RecoveryCode, salt=RecoverySalt, info=accountId || formatVersion || "recovery-root-key", L=32)`. It stores a second AES-256-GCM wrapper of the same R, with its own nonce and purpose-specific AAD. The plaintext recovery code is displayed once and is not persisted. TOTP, when enabled, authorizes account recovery but is not an encryption input.

### Login

The client obtains the registered device key, derives `K_MP` from the entered master password and account salt, derives `K_enc`, and authenticates/decrypts the primary wrapper. R is retained in memory only while the vault is unlocked. Failure to authenticate the wrapper denies access without generating a new root key.

### Master-password reset and lost-device recovery

The user supplies the recovery code and, if enabled, passes the separate OTP authorization check. The client derives K_rec and authenticates/decrypts the recovery wrapper to recover the original R. The client asks for a new master password, creates a new random AuthSalt and a replacement device key if necessary, derives a new K_enc, and writes a fresh primary wrapper around the recovered R. This operation changes the primary wrapper, not R. The recovery wrapper may remain unchanged; a production implementation should define code rotation, backup invalidation, server-side transactional writes, session revocation, and concurrency handling.

A crucial condition is that a device-bound primary wrapper cannot be re-created with a newly generated K_D from the master password alone. If K_D is lost, recovery must decrypt the independent recovery wrapper and explicitly enroll a replacement device key. This is why the recovery route is not merely “enter new password.”

### Deterministic site-password derivation

Normalize a domain to its lower-case IDNA hostname and define the exact handling of `www`, ports, and public suffixes. Encode all fields with length prefixes. For account salt S, site D, username U, policy P, and algorithm version V, derive:

`K_site = HKDF-SHA-256(IKM=R, salt=S, info=encode("site", V, D, U), L=32)`

`X = HMAC-SHA-256(K_site, encode("password", V, P))`

A deterministic rejection-sampling formatter maps X and subsequent counter-indexed HMAC blocks into the alphabet defined by P. It must enforce any required character-class constraints with a specified, unbiased deterministic construction. Save S, P, V, and normalized account metadata; never save the generated password. Any change to D, U, S, P, or V can change the output. Stable input and version yield stable output.

## Threat model and limitations

The construction protects a stored database copy of either wrapper when the corresponding key material is unavailable. It does not protect against compromise of an unlocked endpoint, malicious same-origin code, keyloggers, browser extensions with access to the page, weak master passwords, disclosure of the recovery code, or theft of both recovery code and any separately required authorization factor. Device non-extractability constrains direct key export but does not prevent an attacker from invoking the key in a compromised origin. OTP is not an encryption key. Availability depends on backups of the recovery code and on a reliable device-key lifecycle.

The local prototype stores its state in IndexedDB and has no trusted server, server-enforced OTP, rate limiting, account enumeration protections, multi-device synchronization, or transactional server updates. It therefore demonstrates the flow and deterministic invariant but does not implement the paper’s full production security boundary.

## Evaluation to add before publication

Measure Argon2id setup/login/reset latency and memory on stated hardware; test recovery and device replacement; test deterministic output across password reset and browser sessions; measure rejection-sampling behavior over policies; compare the root-key construction with the draft’s master-password derivation baseline; and analyze compromise cases for primary ciphertext, recovery ciphertext, device key, recovery code, OTP secret, and unlocked memory. Report parameters, repeated trials, confidence intervals, and test vectors. Avoid claiming superiority without this evaluation.
