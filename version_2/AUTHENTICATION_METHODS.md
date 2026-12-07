# Passkey and SMS authentication

## User choices

During registration/recovery, select **Passkey / Phone — Recommended**, **Mobile SMS OTP — Fallback**, or **Enable Both**. The advanced development-key profile remains for existing research accounts; it is neither a passkey nor SMS. Login offers Passkey / Phone or SMS OTP; both require the master password. SMS can only be sent to the previously enrolled phone. Existing accounts are migrated additively and retain their prior method; SMS is never silently enabled. To enable/change methods on an existing account, use its offline recovery key at `/recover` and explicitly enroll the replacement method(s). Recovery preserves R and account IDs, rotates the recovery key, replaces credentials/SMS factors, and revokes old sessions.

Passkey registration creates a real WebAuthn credential and verifies a subsequent assertion. The browser client checks for a genuine 32-byte PRF result; without it Secure Mode stays blocked. Creation-time `enabled` alone is insufficient. The backend verifies the signed WebAuthn assertion; PRF output remains client-only and is not proof of hardware attestation. A cross-device browser QR belongs to the passkey flow, not a Google Authenticator/TOTP enrollment. Scan using the phone/browser passkey interface and unlock the phone; exact support varies. Use `http://localhost:5174`, the configured origin, and RP `localhost`; HTTPS is required outside local development. Synced passkeys need not be bound to one physical phone.

SMS registration accepts a country code and national mobile number (digits), requests OTP, then verifies it. The provider label explicitly distinguishes **REAL SMS MODE — Twilio Verify** from **DEVELOPMENT OTP MODE — backend terminal only; no SMS sent**. A Twilio accepted request is reported as a request, not guaranteed delivery. No OTP is returned through the API. Development OTPs are genuinely random six-digit values printed only in the backend terminal, kept as keyed digests with expiry/attempt limits. They are not delivered by SMS.

## Cryptographic design

```
K_MP = Argon2id(M, AuthSalt; 65536 KiB, t=3, p=2, 32 bytes)
K_passkey = WebAuthn PRF output (32 bytes; client only)
K_sms_factor = CSPRNG 32 bytes (stable across OTP challenges)

K_unlock_passkey = HKDF-SHA256(K_MP || K_passkey, "password-manager-root-unlock-v1")
C_R_passkey = AES-256-GCM(K_unlock_passkey, R, AAD=["root",1,uid,"secure"])

K_unlock_sms = HKDF-SHA256(K_MP || K_sms_factor, "password-manager-root-unlock-v1")
C_R_sms = AES-256-GCM(K_unlock_sms, SAME R, AAD=["root",1,uid,"sms"])
```

Concatenation uses two fixed 32-byte fields. Each AES-GCM wrapper uses a fresh random 96-bit nonce; SMS/passkey AAD prevents substitution. Both wrappers hold the same CSPRNG-generated 256-bit R. Each unlock also checks the stored root authorization public key and demo fingerprint before submitting a fresh root-holder proof. The OTP itself is **never** fed into Argon2/HKDF, is never K_device, and never independently generates website passwords.

For SMS, the backend stores `AES-256-GCM(server_key, K_sms_factor || phone, AAD="sms-factor-v1:" || uid)` and nonce in `sms_factors`. Neither plaintext factor nor plaintext phone is stored in SQLite. The configured 256-bit server key lives outside SQLite in `V2_SMS_FACTOR_KEY`. Development-only convenience stores a random key in the ignored `data/development-sms-factor.key` file when the env key is absent. Real Twilio mode **requires** the env key and fails closed if config is missing; it never silently falls back to terminal mode. Keep keys private and back them up separately: losing this key disables SMS fallback, though passkey/offline recovery may still work. Rotating this key requires re-encrypting existing factors; replacing it blindly invalidates them.

OTP verification is bound to a short-lived ceremony ticket, user, selected method and enrolled phone. Only after approval does the API release the stable factor to that client for temporary local key derivation. Twilio checks use the exact verification SID. OTP attempts are limited to 5 per challenge; TTL is 5 minutes, bounded by ceremony expiry. Development comparisons use constant-time HMAC digest comparison. Approval cannot be replayed. Sending has a 30-second destination cooldown, 5 sends/phone/hour and 20/IP/hour; checks also have per-phone/IP limits. These single-process in-memory limits reset at restart and need a shared store in production. Twilio's provider fraud/geographic/service limits remain enabled. API/OTP errors do not reflect codes/provider bodies/credentials. Master password/R are never sent to the backend.

## Schema compatibility

The additive migration adds `users.auth_method` (`legacy`, `passkey`, `sms`, `both`) plus `sms_auth_salt`, `sms_encrypted_root`, `sms_root_nonce`, and a new `sms_factors` table. Old `mode` remains restricted to `secure`/`compatibility` to preserve the existing SQLite schema. It is an internal legacy crypto-profile field, not the displayed authentication method. SMS-only maps to the compatibility storage profile and mirrors its SMS wrapper in the required legacy primary-wrapper columns; both copies use SMS AAD. **This does not enable development-key login**: backend method gates reject it for SMS/both users. With both enabled, the primary wrapper is passkey and the separate SMS columns hold C_R_sms. No new root is generated for the second wrapper.

Master-password changes rewrap every enabled wrapper with a fresh auth salt/nonces around the same R; both-mode UI re-verifies SMS and passkey. The stable server-protected SMS factor remains unchanged during a master-password change. Account metadata, AccountID, revision and generated website passwords remain unchanged. Offline recovery can remove or replace methods, always with a root-holder proof and epoch/CAS update. Old sessions and stale login ceremonies are invalidated.

## Twilio setup — real SMS

1. Create a Twilio account and a **Verify Service**. Configure allowed destinations/geo permissions and the service's SMS settings in the Twilio Console. Trial accounts have recipient restrictions; follow the Console's verified-recipient requirements. Delivery/charges depend on the account, provider and carrier.
2. For a **new installation**, copy `backend/.env.example` to `backend/.env` (ignored). Set `V2_OTP_PROVIDER=twilio`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_VERIFY_SERVICE_SID` and a persistent random `V2_SMS_FACTOR_KEY`. Generate the latter once with `python -c "import secrets; print(secrets.token_urlsafe(32))"`; keep it private and outside SQLite. **Do not replace an existing installation's key.** If credentials were accidentally entered in `.env.example` and `.env` does not exist, run `python version_2/backend/tools/configure_sms_env.py` from the project root: it moves the populated file into private `.env`, selects Twilio, reuses `data/development-sms-factor.key` when present and restores the example to placeholders. This migration refuses to overwrite an existing `.env`. After migration, edit only `.env`; never put real credentials back into the example.
3. Install `backend/requirements.txt` in the backend environment, restart the backend and confirm `/api/auth/config` reports `real_sms: true` / Twilio. It exposes no credentials.
4. Register using SMS or Both, enter your real phone and consent to the SMS request, click Send OTP, then enter the received code. Never paste credentials or codes into source control.
5. Logout, choose SMS OTP, enter identifier/master password, Send OTP to the enrolled phone, verify, then unlock. For Both, separately test passkey login and verify the same root fingerprint/password. Real-phone delivery must be verified by you; mocked provider tests do not establish delivery.

The backend uses the **official `twilio` Python SDK** (`Client`, Verify v2). SMS send calls `service.verifications.create(to=phone, channel="sms")`. Checks call `service.verification_checks.create(verification_sid=reference, code=code)` so the exact send is bound to the ceremony. Only `status == "approved"` succeeds; the legacy `valid` field is not trusted. Twilio generates/manages the SMS code; real mode never generates or prints it locally. SDK HTTP logging is disabled, requests time out after 15 seconds, and automatic SDK HTTP retries are disabled to avoid duplicate sends. Provider exceptions are converted to safe, actionable messages without echoing response bodies, URLs, credentials or codes. Configuration is loaded from backend `.env` without overriding exported environment variables; `.env.example` is never loaded as runtime configuration.

Read-only configuration check (no SMS sent):

```powershell
python version_2/backend/tools/check_twilio.py
```

This validates the configured Verify Service using the real SDK and reports only booleans/version/safe errors. It does not print any credential value. A reachable service confirms authentication and Service SID access, not phone delivery or recipient eligibility.

## E.164 and trial-account restrictions

With Country Code `+91`, enter the 10-digit Indian mobile number without a leading zero or repeated `91`. A complete `+91…` number is also accepted unchanged if it matches the Country Code. Spaces/punctuation, missing input, mismatched codes and malformed Indian numbers are rejected before contacting Twilio. Other country codes accept the E.164 syntax bound of 8–15 digits overall; Twilio still validates number eligibility.

Twilio trial accounts can send to their pre-verified recipients only. Verify the intended phone in the Twilio Console before the test; do not try to bypass the restriction. An unverified-recipient response produces a clear trial-account message. Invalid Account SID/Auth Token permissions, missing/incorrect Verify Service, expired/wrong/exhausted codes, provider/network failure and rate limits have distinct safe messages. Use the Console's **Verify → Logs** to inspect actual send/check events privately. A pending request is not proof that a carrier delivered a message.

## Resend countdown and request states

The Send button shows **Sending OTP…** while requesting, then a real **30 → 29 → … → 0** cooldown and enables **Resend OTP** at zero. It resets only after a successful new send. The API supplies `resend_after_seconds`; rate-limit errors include `Retry-After`, which controls the UI when another session/provider has imposed a wait. The UI uses an absolute deadline so background-tab throttling does not keep the display stuck. Backend limits remain authoritative. Verify shows **Verifying OTP…** and all duplicate actions are disabled until the request completes; approval disables further OTP entry. States are `idle`, `sending`, `code_sent`, `verifying`, `approved`, `error`. Changing code/error state never turns the code itself into a crypto factor.

## Run and manually validate real SMS

From the project root, after installing backend requirements in the chosen environment:

```powershell
python version_2/backend/run.py
```

In a second terminal:

```powershell
cd version_2/frontend
npm run dev
```

Open `http://localhost:5174`. Restart the backend after editing `.env`, then refresh the page to discard old registration/login tickets and fetch the active provider label. Confirm **REAL SMS MODE — Twilio Verify** before sending. For an existing SMS-enabled account, use Login → SMS OTP → identifier/master password → Send OTP → enter the SMS in the app → Verify OTP → unlock. Compare the Research Demo fingerprint and privately regenerate the existing site's password. For first use, register a disposable demo account with SMS, save its recovery kit privately and add a synthetic site; a later SMS login can demonstrate the same fingerprint/output. Passkey-only accounts need explicit SMS enrollment through their recovery flow before SMS login is possible.

Only a person receiving the phone message can confirm delivery. Do not paste the SMS code into chat, source control or logs. Automated tests mock the SDK and force development providers with temporary keys, fresh databases and isolated ports **8003/5175** (override with `V2_E2E_BACKEND_PORT` / `V2_E2E_FRONTEND_PORT`); they never reuse the live Twilio server or consume SMS units. The normal application retains ports 8002/5174. The safe backend logs record only `send status: pending` / `check approved: Yes/No`; no phone or OTP is logged in real mode.

## Trust-model comparison

| Property | Passkey / WebAuthn PRF | SMS fallback |
|---|---|---|
| Stable factor | Authenticator-mediated PRF output | Random factor controlled by server encryption key |
| Possession proof | Verified origin-bound credential assertion | Access to enrolled SMS/phone number |
| Phishing resistance | Stronger for manager sign-in | Weaker; OTPs can be relayed |
| SIM-swap/carrier dependency | No SMS dependency | Yes |
| Backend compromise | Cannot normally extract PRF output from SQLite | Can decrypt/release SMS factor when server key is compromised |
| Offline DB-only attacker | MP + unknown PRF factor required | MP + unknown SMS factor required if server key stays separate |
| DB + SMS server key attacker | Passkey wrapper remains distinct | Can recover factor and attempt costly offline master-password guesses |
| Recommended | Yes, when actual PRF supported | Fallback only |

Enabling SMS alongside passkey adds a weaker independent path to the same R. A compromised served frontend/unlocked client can steal either runtime factor/R. Offline recovery-secret theft can also bypass normal methods. This is a research prototype, not a production audit or claim of hardware binding for all synced passkeys. Terminal OTP mode is development-only. Hardware phone/PRF interoperability and real SMS delivery are separate manual validation items.

## Primary provider references

- [Twilio Verifications — send request](https://www.twilio.com/docs/verify/api/verification)
- [Twilio Verification Check — approved status](https://www.twilio.com/docs/verify/api/verification-check)
- [Twilio Verify rate limits and token validity](https://www.twilio.com/docs/verify/api/rate-limits-and-timeouts)
- [WebAuthn PRF extension specification](https://www.w3.org/TR/webauthn-3/#prf-extension)
