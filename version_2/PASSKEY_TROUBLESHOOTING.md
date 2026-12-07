# Phone passkey QR troubleshooting — 23 October 2026

The reported laptop error is the browser's generic `NotAllowedError`: a cancelled,
timed-out or unavailable passkey request. The user reports the phone itself shows
an error or never connects. That does not establish an incorrect master password
or prove that PRF is unsupported. The exact phone error/scanner is still needed.

The screenshot account has a verified credential record and an enrolled Secure
Mode root wrapper. Its stored transport hints include hybrid and internal, and
the saved PRF capability flag is true. That is enrollment history, not proof that
the phone currently holds the credential. SMS fallback is not enrolled for that
account. No identifier, credential ID, key material or private database row is
included in this report, and no account was reset or replaced.

## Retry on the actual phone

1. Open **http://localhost:5174/login** on the laptop and select Passkey / Phone.
2. Keep the phone close to the laptop. Enable Bluetooth and internet on both.
3. Scan the browser-owned QR with the phone's Camera/passkey interface. The
   rotating-code scanner in Google Authenticator is a different flow.
4. Use the phone's passkey provider/account that holds the passkey registered for
   this password-manager account. Approve with your screen lock. If the saved
   credential is in Windows Hello, select the laptop's saved credential instead.
5. Keep the laptop's configured hostname/origin unchanged. Scanning the native
   browser QR does not require opening the laptop's localhost webpage on the phone.
6. Retry the login button for a new challenge if a request was cancelled or expired.
7. If the credential is unavailable, use your offline recovery key privately in
   the app to enroll a replacement and preserve the same root. Selecting SMS
   works only for an account that already enrolled SMS, or after explicit recovery
   enrollment. Do not delete the database or recreate an existing account to fix
   this, and never send your master password/recovery key in chat.

If it still fails, record only the exact phone error and whether Camera or an
authenticator app was used. Missing credentials, provider configuration and a
Bluetooth/network connection problem require different remedies. Native QR and
device permission dialogs are controlled by the browser/OS, not React.

## Application fixes

- Return the saved `getTransports()` list in the registered credential's
  `allowCredentials` descriptor. Previously it was stored but omitted at login.
  Preserve hybrid/internal/other reported hints without forcing a transport or
  accepting a different credential. Invalid historic hints are safely omitted.
- Request a 120-second creation/assertion timeout (previous default: 60 seconds).
  Browsers may adjust it; the server ceremony remains five minutes.
- Map native browser errors to readable guidance without exposing raw messages or
  the confusing privacy-document URL. Cancellation remains a failure and never
  enables an alternative factor automatically.
- Add an expandable phone guide that opens after a native passkey error.
- Test that cancellation leaves the vault locked, no login completion is sent, and
  retry obtains a fresh ticket before a genuine virtual-authenticator assertion.

These changes address application gaps and improve diagnostics. Physical phone
connectivity remains unconfirmed. Secure Mode still requires actual PRF output;
there is no emulated PRF, fake QR, signature bypass or automatic SMS downgrade.

## Live app status

The positively identified V2 backend was reloaded without changing accounts or
private configuration. The stopped V2 frontend was started on its free port 5174.
A live options-only check confirmed the two-minute hint, hybrid/internal hints,
one allowed credential and required user verification. A read-only mobile browser
check confirmed the help panel, secure context, WebAuthn API and viewport fit.
No physical credential prompt or real SMS was triggered by these checks.

## Validation

- Backend: **61 passed**.
- Frontend: **37 passed**.
- Browser: **11 passed together**, 0 failed, approximately 5.0 minutes. Includes
  the new cancellation/fresh-retry case, existing PRF and compatibility lifecycles,
  SMS-only/Both, mobile layout, countdown controls and redesign interactions.
  Recovery-form validity checks now wait for controlled inputs and report only
  field labels/flags on failure; no secret values are exposed.
- Production build: passed, 55 modules; JS 366.84 kB / 119.10 kB gzip.
- Version 1, benchmark evidence, root derivation/formatting, recovery and metadata
  cryptography are outside this fix. The WebAuthn client wrapper changes only
  availability checks and error presentation around the same native calls.

## Primary references

- [W3C credential transport descriptor](https://www.w3.org/TR/webauthn-3/#dictdef-publickeycredentialdescriptor)
- [Google cross-device passkey sign-in](https://developers.google.com/identity/passkeys/use-cases#sign-in-with-a-phone)
- [Google supported passkey environments](https://developers.google.com/identity/passkeys/supported-environments)
- [FIDO cross-device sign-in troubleshooting](https://www.passkeycentral.org/launch-and-grow/troubleshooting-guidance/cross-device-sign-in)
