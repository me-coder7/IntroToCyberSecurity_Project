# Final frontend migration — 23 October 2026

## UI and reference reuse

Recreated the supplied reference's rootkey. shield branding, white sidebar, light
blue hero, neutral cards, thin borders, rounded forms, account table and subtle
line icons inside our existing React/Vite application. Normal body text is 15 px,
page titles 30–40 px (vault hero up to 43 px), section titles 25 px, card values
18–20 px, buttons 14 px, table text 13–14 px and supporting labels 11–13 px. No
important 8/9/10 px text is used. No reference crypto, IndexedDB, Express backend,
TOTP logic or package dependencies were imported.

Workspace navigation: Vault / Security / Add account. Research: Crypto Trace /
Benchmarks / Comparison. Master-password change and logout remain available.
Mobile uses a native modal drawer; dialogs support Escape, keyboard focus trapping
and focus restoration. Focus indicators, accessible icon labels and a skip link
are included. Desktop, laptop, tablet and mobile widths are checked. Final
secondary-label color checks meet at least 4.70:1 against their backgrounds;
this targeted check is not a claim of a complete accessibility certification.

## Functional controls

- Account count comes from decrypted authenticated records; root size comes from
  the actual in-memory root; Protection comes from the stored authentication mode.
- Search covers display name/domain/username case-insensitively. No-match states
  explain the result and offer Clear search.
- All accounts is a real select: newest recorded updates, changed revisions,
  symbols/no symbols and alphabetical sorting are supported.
- Policies render real enabled character classes and length, not template text.
- Two add triggers: sidebar Add account and vault New account. Both open the same
  labelled, keyboard-accessible dialog.
- Edit/delete use subtle named icon buttons. Editing keeps identity/revision and
  fixed policy. Delete requires confirmation; the backend enforces authenticated
  owner scope, explicit `confirmed=true`, and expected record version.
- Real update timestamps live inside encrypted metadata. Historic missing dates
  are Not recorded, not invented. Committed rotations update the timestamp.
- AccountID and version details are behind Security details. The main table has
  no confusing “Version 1 derivation” label.
- Password generation supports masked Show/Hide and Copy, expires after 60 seconds
  and does not persist the password. Rotation retains candidate → external update
  → explicit commit, plus Cancel. No external website is updated automatically.
- Development-key login is an explicit method; passkey login hides that unrelated
  field. Phone verification success tells users to continue registration/unlock.

## Authoritative architecture and invariants

Our FastAPI/SQLite backend and existing security modules remain authoritative.
Argon2id, AuthSalt, HKDF factor combination and AES-GCM protect the same random
256-bit root. Site outputs still depend on AccountID, revision and algorithm
versions. Metadata edits cannot become derivation inputs. Master-password change
rewraps the same R; recovery restores R rather than the old master password.
Candidate revision changes output, while cancellation preserves the old output.
Wrong factors and modified authenticated metadata are rejected. Root, master
password, derived keys, recovery secret and generated website passwords are not
persisted in plaintext by the application.

Passkey verification/observed PRF, explicit unsupported/compatibility handling,
official Twilio Verify, development terminal OTP, stable server-protected SMS
factor and Both wrappers are retained. The new Security page identifies the real
configured methods and weaker SMS trust model. Twilio configuration remains
backend-only. A private-value comparison scan found no actual backend credentials
in frontend source/public/build files.

No live SMS was sent by this redesign's tests. Browser PRF tests use Chrome's
virtual authenticator, not a physical phone. Previous actual SMS receipt/approval
is separately recorded in TWILIO_SMS_VALIDATION.md and is not presented as a new
post-redesign phone test.

## Benchmarks and Version 1

All original benchmark files remain unchanged. The sync tool validates every saved
manifest output hash, counts **720 measured / 72 warm-up observations** in the raw
CSVs, and publishes **3 executed notebook / 5 saved figure** summary counts. The
frontend displays copies of those actual figures and never executes benchmarks.
Machine-specific measurements and compute-only scope are stated on the page.

SHA-256 comparison checks 151 existing Version-1/reference/benchmark/security files
against `research/ui-migration-before.json`. No differences were observed.
**No Version-1 files were modified by this migration.** The pre-existing Vite cache
diff is unchanged. The supplied friend project is also unchanged.

## Validation

- Backend: **54 passed**, including the existing verifier/authorization/OTP suite
  plus authenticated/confirmed/owner/version-checked deletion.
- Frontend: **34 passed**, including all original crypto invariants plus policy,
  search/filter/sort and historic-date handling.
- Browser: **10 passed together**, 0 failed, approximately 5.0 minutes, Chrome
  155.0.8059.85. Includes complete compatibility lifecycle, persistence scans and
  tamper rejection; virtual PRF registration/login/wrong-password/rewrap/recovery;
  unsupported PRF; mobile authentication; three countdown/retry/duplicate-request
  checks; full redesigned-vault controls; SMS-only and Both lifecycle/recovery.
- Production build: **passed** (54 modules, JS 364.28 kB / 118.13 kB gzip;
  CSS 17.58 kB / 4.75 kB gzip).
- Safe visual evidence: `research/ui-vault-desktop.png`, `ui-vault-mobile.png`,
  `ui-login-desktop.png`, `ui-login-mobile.png`. Only empty forms or synthetic
  metadata/masked passwords are captured.

The full browser suite uses isolated ports **8011/5181** for this validation
because a pre-existing service occupied the default test frontend port 5175.
Live ports 8002/5174 and real user data are not used by automated tests.

```powershell
python -m pytest version_2/backend/tests -q -o cache_dir=version_2/backend/tests/runtime/ui-cache --basetemp=version_2/backend/tests/runtime/ui-tests
cd version_2/frontend
npm test
$env:V2_E2E_BACKEND_PORT='8011'
$env:V2_E2E_FRONTEND_PORT='5181'
npm run test:e2e
npm run build
```

## Run the redesigned app

The existing V2 backend was positively identified and reloaded once after tests.
Its health/config and OpenAPI checks confirm real Twilio mode and the new DELETE
operation. A read-only browser check also confirmed the redesigned live login
and real Twilio provider label without requesting SMS. Keep the existing two app
servers running and refresh
http://localhost:5174, then log in again. If starting fresh, follow README.md; do
not start a duplicate on an occupied port. Preserve the
existing private `.env`, database and server factor key. Use the current app
directory; previously created sharing ZIPs are snapshots of the earlier UI.
