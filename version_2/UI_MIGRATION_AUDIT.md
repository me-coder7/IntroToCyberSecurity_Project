# Version 2 frontend migration audit — 23 October 2026

The migration was audited before implementation. All migration edits stay under
`version_2/`. The supplied reference is
`UI_reference_friend/rootkey-manager-project-2026-10-23/` and remains unchanged.

## A. Authoritative security implementation

Preserve React/Vite + Python/FastAPI + SQLite; browser-only master-password
processing; Argon2id/AuthSalt; fixed-width factor combination and HKDF; AES-GCM
wrappers of the same random 32-byte R; separated site/metadata/proof keys;
AccountID/revision/version password identity; authenticated metadata; explicit
rotation confirmation and optimistic record versions; fresh authentication for
master rewrap; independent recovery wrapper; WebAuthn verification and observed
PRF; explicit development-key compatibility; official Twilio Verify approval;
development terminal OTP; stable server-protected SMS factor and dual wrappers.

Keep the notebooks, raw CSVs, processed statistics, figures, manifests, benchmark
scripts, existing crypto/API/lifecycle/mobile tests and safe database inspection.

## B. Visual ideas adopted

The reference's `src/main.tsx` and `src/style.css` provide the visual direction:
simple rootkey. shield branding, fixed white sidebar, light blue hero with line-art
lock, generous spacing, summary cards, understated table, blue primary buttons,
subtle action icons, rounded forms and confirmation dialogs. The implementation
recreates these patterns in our existing JSX/CSS with larger typography and
locally authored SVG icons. No new UI dependency or remote font is required.

## C. Logic deliberately excluded

Do not import the reference's `src/crypto.ts`, `src/db.ts` or Express
`backend/server.mjs`. Its domain/username/salt derivation, IndexedDB records,
browser-local device CryptoKeys and TOTP authentication are not our security
model. No reference backend, database, authentication dependency or crypto module
is copied into the application.

## D. Migration scope

- `frontend/src/App.jsx`, `Sidebar.jsx`, `styles.css`, `ui.jsx`: shared shell,
  native modal navigation, reusable design components and tokens.
- `frontend/src/pages/`: redesign access, vault, master-password change and
  Crypto Trace; add Security, Benchmarks and Comparison.
- `AccountForm.jsx`, `PasswordDisplay.jsx`, `vaultView.js`, `SMSChallenge.jsx`:
  functional dialogs, readable policies, search/filter/sort, transient password
  controls and clearer OTP success copy.
- `frontend/tools/sync-benchmark-view.py`, `src/data/benchmarkSummary.json`,
  `public/research-benchmarks/`: validate recorded hashes and publish existing
  graphs and safe counts; never execute benchmarks.
- `backend/app/main.py`, `schemas.py`: one owner-scoped, session-protected,
  confirmation-required, record-version-checked DELETE operation and its CORS
  method. No new database schema or cryptographic implementation is introduced.
- Tests and documentation: retain security assertions, update selectors for
  intentional layout changes, add search/filter/delete/navigation coverage.

New created/updated timestamps are client-generated ISO timestamps inside the
AES-GCM-encrypted metadata, including updates on committed rotation. Existing
records with no timestamp display “Not recorded”; no historical dates are invented.
The “Recently updated” option sorts recorded updates newest first, with unknown
dates last. Editing metadata preserves AccountID, revision and policy.

## E. Final navigation

- Workspace: Vault, Security, Add account.
- Research: Crypto Trace, Benchmarks, Comparison.
- Sidebar bottom: master-password change, actual user, personal vault, logout.
- Locked pages: Login, Register, Forgot master password / lost device.
- Mobile: native modal navigation drawer; desktop sidebar is hidden.

There are two add-account entry points: sidebar Add account and vault New account.
The normal vault hides algorithm identity in a Security details disclosure; full
key/storage explanations stay on research/security pages. Generated passwords
remain transient, masked by default and expire after 60 seconds. Rotation is
candidate → external website update → explicit commit, with cancellation.

## Preservation evidence

Before implementation, SHA-256 hashes of 151 existing files were recorded in
`research/ui-migration-before.json`: Version 1 source, the pre-existing changed
Vite metadata cache, all existing benchmark files, all existing frontend security
modules and the supplied friend project. Compare against this snapshot after
validation. Runtime databases and dependency trees are not treated as source.

Physical passkey capability and live SMS delivery are not inferred from synthetic
browser tests. This migration's browser tests use a virtual authenticator and
isolated development OTP. The previously confirmed real Twilio phone test is
documented separately in `TWILIO_SMS_VALIDATION.md`.
