# WebAuthn and PRF observations

## Phone QR follow-up — 23 October 2026

Login requests now return the authenticator's saved transport hints, including
`hybrid` when it was reported at registration. No transport is invented and the
single registered credential restriction remains. Registration/assertion options
request a 120-second browser timeout instead of the library's 60-second default;
the browser may adjust this hint and the five-minute server ceremony still expires.
Challenge, origin, RP ID, signature, user verification and root proof checks remain
unchanged. PRF output still stays client-side and is required for Secure Mode.

Native cancellation/timeout/origin errors now map to safe, readable messages;
`NotAllowedError` does not identify whether the user cancelled, a timer expired or
a suitable credential was unavailable. The app expands a phone troubleshooting
guide after native passkey failure and starts a new challenge on login retry.
See [phone troubleshooting](PASSKEY_TROUBLESHOOTING.md). The old test observations
below are historical; they do not establish successful physical phone sign-in.

Validation date: 20 October 2026. Host: Windows, Python 3.13, Node 24.11.0. Browser: installed Google Chrome **155.0.8059.80**, driven headlessly by Playwright 1.61.1. Server verifier: py_webauthn 2.8.0. The authenticator tests used Chrome DevTools virtual CTAP2 authenticators, not the user's physical Windows Hello credentials, phone, or security key.

| Test environment | Registration / assertion verification | Actual browser PRF output | Result |
|---|---|---|---|
| Virtual CTAP2, hasPrf=false | Passed through the real FastAPI verifier | Absent | UI reports Unsupported (no output), leaves Secure Mode selected and blocks root generation |
| Virtual CTAP2.1, hasPrf=true | Passed through the real verifier with UV required | 32-byte `prf.results.first` returned by Chrome | Secure Mode registration/login/rewrap/recovery/replacement-device login passed |
| Compatibility Mode, no credential | No WebAuthn ceremony claimed | Not used | User explicitly selects development mode and saves a random copyable device key; full lifecycle passed |
| Physical Windows Hello / platform passkey | **Not tested** | **Not established** | No claim of physical authenticator PRF support |
| Phone passkey / hardware security key | **Not tested** | **Not established** | Must test on the actual browser/provider/device |

The supported virtual test uses the real browser extension interface and actual returned output. It does not substitute a hardcoded PRF value or modify application logic to pretend support. Chrome's virtual authenticator is a software test fixture, so this does NOT demonstrate hardware-backed security on this machine. Compatibility Mode is a distinct application mode, not another name for the virtual secure test.

## Registration

The client requests server-generated public-key creation options. The server associates a random challenge with a five-minute pending user/recovery flow. User verification is required; resident credentials are preferred, and no specific authenticator attachment is forced. The client adds `extensions: {prf: {}}` and calls `navigator.credentials.create`.

The public attestation response is sent to `verify_registration_response` with exact expected challenge, RP ID `localhost`, origin `http://localhost:5174`, and require_user_verification=true. The server retains only verified credential ID, COSE public key, count, transports and later capability flag. No private key is accessed.

Even if creation reports `prf.enabled=true`, the app performs a subsequent get ceremony. It requests `prf.eval.first` with the fixed per-vault 32-byte public evaluation input. The assertion is verified server-side. Only an actual 32-byte `getClientExtensionResults().prf.results.first` allows Secure Mode to wrap R. A capability-only indication without output is insufficient. The server records the client's observed capability boolean; WebAuthn signature verification does not independently attest that a trusted hardware PRF generated this client-side result.

If create/get is cancelled or fails, the app shows safe browser-error guidance and does not fabricate a capability result. If verification succeeds but there is no output, it reports Unsupported. Switching to compatibility requires an explicit dropdown selection and acknowledgment; it never occurs in an exception handler.

## Authentication

The server creates a fresh challenge restricted to the saved credential ID, verifies response signature, challenge, RP ID, origin, UP/UV and sign counter, and updates count. Zero counters are supported according to the verification library; a counter is not treated as universal cloned-authenticator detection. PRF output is evaluated at the stored input and stays client-side. It combines with client Argon2id output to unwrap R. Then a root-holder signature over a separate single-use challenge is verified before an account bearer session is issued.

The serializer includes only public WebAuthn fields and never sends `clientExtensionResults` or PRF output to FastAPI. A dedicated unit test verifies this boundary. Authentication failure, no PRF output, wrong MP or wrong device never silently selects Compatibility Mode. A Secure Mode user without usable PRF uses recovery to rewrap the same root under a replacement supported credential or an explicitly selected development mode.

## Origin, passkeys and Windows Hello

Always use `http://localhost:5174` for the default local configuration. `127.0.0.1` is a different RP/origin; changing ports/origin requires matching server configuration and credential scope. HTTPS is required outside localhost. Frontend/API cross-origin deployment must use explicit CORS and proxy configuration.

Windows Hello, passkey providers, browser versions, transports and authenticators vary in PRF availability. A successful normal passkey login is not proof of PRF support. Test the actual creation/get extension results with the intended setup before a physical demonstration. Some passkeys synchronize across devices; their factor is authenticator/provider mediated and not necessarily exclusive to one physical machine.

No physical authenticator prompt was automatically approved or configured by this agent. `research/secure-virtual-prf-demo.png` and `mobile-research-demo.png` show synthetic virtual-authenticator accounts; `desktop-research-demo.png` shows explicitly labeled compatibility. Do not present those as Windows Hello hardware results.

See the [W3C PRF explainer](https://github.com/w3c/webauthn/blob/main/explainers/prf-extension.md), [Yubico PRF guide](https://developers.yubico.com/WebAuthn/Concepts/PRF_Extension/Developers_Guide_to_PRF.html), and [py_webauthn registration documentation](https://duo-labs.github.io/py_webauthn/registration.html) for primary-source API context.
