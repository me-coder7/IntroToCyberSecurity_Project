# Rootkey Vault — recovery-first password manager

A local-first application implementing the proposed stable-root-key recovery design. The React client uses IndexedDB for encrypted vault material and a Node.js backend for account metadata and server-verified TOTP. The application creates one random 256-bit root key, stores two independently encrypted wrappers for it, and derives website passwords locally. Resetting the master password rotates the primary wrapper and browser device key while preserving the root key and all generated site passwords.

## Run locally

Requires Node.js 24 or newer and npm. Node 24 is required for the built-in SQLite module.

```sh
npm install
npm run dev
```

Open the local Vite URL. Use `npm run build` for a production bundle and `npm run preview` to serve it locally.

## Implemented

- Registration with Argon2id master-password KDF and random 256-bit root/device keys.
- HKDF-SHA-256 key separation and AES-256-GCM primary and recovery wrappers with account/purpose AAD.
- Device key wrapped by a non-extractable Web Crypto AES key; the CryptoKey and wrapper are persisted in IndexedDB so sign-in survives reloads in the same browser profile. This is browser-local device registration, not an OS keystore or multi-device sync.
- One-time high-entropy base32 recovery code. Recovery derives an independent key from the code and random salt; it does not use the OTP as key material.
- TOTP enrollment, confirmation, sign-in, recovery, and disable verification are sent to the Node API. TOTP secrets are AES-256-GCM encrypted in local SQLite; verification attempts are rate-limited and temporarily locked after repeated failures.
- Recovery creates a replacement device key, derives a new primary wrapper using the new master password, and preserves the same R.
- Versioned deterministic per-site password derivation with normalized hostnames, length-prefixed context encoding, account salt, and saved policy.
- Site metadata only is stored; generated passwords are created on demand and copied from the browser.
- Local IndexedDB storage, responsive UI, security settings and recovery information.

## Security and research limitations

This is a local single-device application, not a hosted production service. The API listens on loopback only, and the SQLite database plus encryption key live in the ignored `.local/` directory. It does not provide multi-device sync, public Internet transport security, production identity proofing, audited deployment, or OS secure-storage integration. All data lives in this browser profile; browser profile compromise, malicious extensions, XSS, or device compromise may expose the unlocked root key. WebCrypto keys marked non-extractable still permit use by code running in their origin. The backend sends only success/failure to the client after OTP checks; OTP values are not logged. The local API is not an Internet deployment, and its account-registration model does not establish a remote identity. Do not expose the API beyond loopback without adding TLS, authenticated sessions, CSRF protections, stronger abuse controls, and a reviewed account lifecycle. Recovery is intentionally dependent on the recovery code; users with TOTP enabled must also retain access to that authenticator. Keep a second safe copy of the recovery code. No claim of end-to-end encryption is made.

The current formatter uses deterministic rejection sampling to map HMAC output into the selected character alphabet. Policy and algorithm version are essential inputs. Changing them changes the website password. The prototype stores no actual website password and does not update credentials on external sites.

## Data reset

All state is in IndexedDB database `rootkey-manager-v1`. Removing the application’s site data deletes the local vault and registered device key. Without the recovery code, data loss is permanent.

## Paper contribution and proposed correction

The supplied draft describes dynamic passwords derived from the master password and per-account salt. The proposed design improves continuity by deriving them from a random root key R. Primary protection uses K_enc = HKDF(K_MP, K_D, account context); the independent recovery wrapper uses a key derived from the recovery code and recovery salt. Password generation uses R plus normalized site/account inputs, a persistent salt, policy, and version. A master-password reset decrypts R from the recovery wrapper, registers a fresh device key, and re-encrypts the same R under the new primary key. Thus the root key, not the master password, is the stable password-generation secret.

Important correction to the diagram: a device-bound primary wrapper cannot be recreated with a replacement device key unless R is recovered through the independent recovery wrapper. The application therefore has an explicit replacement-key recovery flow. The recovery code is a bearer secret and needs 256 bits of entropy; OTP is an authorization factor and not a key-derivation input. OTP validation is implemented server-side for this local application. A hosted deployment would additionally require authenticated sessions, server-side account ownership, TLS, CSRF protection, stronger abuse controls, transactional vault metadata, and security review.

## Suggested paper revisions

Replace the abstract and password-manager design sections with the material in `docs/paper-revision.md`. Add empirical evaluation before making performance or security-improvement claims; this implementation is a prototype, not evidence that the design is production secure.


