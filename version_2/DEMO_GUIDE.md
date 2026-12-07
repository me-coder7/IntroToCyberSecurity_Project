# Viva / research demonstration

## Redesigned app navigation

Start on **Vault**, then choose **New account** (or sidebar **Add account**) to open
the account dialog. Demonstrate search by name/domain/username and the All accounts
filter, then edit metadata through its pencil action. Explain that old records
without a timestamp show Not recorded; new dates are encrypted with the metadata.
Delete requires a separate confirmation dialog. Generated passwords are masked by
default, can be shown/copied privately and disappear after 60 seconds.

Use **Security** to review the actual configured methods and Root Key protection;
use **Crypto Trace** for the storage categories, derivation flow and public
fingerprint comparison. The vault's Security details disclosure contains AccountID
and algorithm versions. **Benchmarks** shows the actual saved CSV counts and five
existing graphs without rerunning experiments. **Comparison** summarizes the frozen
baseline versus our implementation. On mobile, open the navigation menu.

For legacy development-key login, explicitly choose **Existing development device
key**. SMS verification success is followed by the separate registration/unlock
button. Keep secrets off the projector, including the optional Show password view.

## Authentication choices demonstration

1. Start V2 and open `http://localhost:5174`. At registration choose Passkey / Phone (recommended), SMS fallback, or Both. For Both, explain that two distinct wrappers protect the SAME R and that SMS adds a weaker independent path.
2. For passkey, let the browser present its local/cross-device passkey UI. A phone QR is a WebAuthn/passkey flow, not Google Authenticator enrollment. Confirm credential registered, signed assertion verified and PRF output actually observed. Physical phone support remains a manual check.
3. For SMS, show the provider label first. In development, **no SMS is sent**: privately read the genuinely random code from the backend terminal. For real SMS, configure the ignored `backend/.env` with Twilio Verify credentials and a separate server key, restart, confirm REAL SMS MODE, then receive/enter the actual SMS. Do not project the terminal code or credentials. See [AUTHENTICATION_METHODS.md](AUTHENTICATION_METHODS.md).
4. Save recovery privately, note only the public root fingerprint, add a synthetic account and compare generated passwords privately. Logout and login with each enabled method + master password; demonstrate the unchanged fingerprint/password. For Both, a master-password change updates both wrappers and requires both verifications in the UI.
5. Open Research Demo and show the authentication comparison table. Explain phishing/SIM-swap/server dependency; OTP itself never derives R. Older development-key accounts remain available as an explicitly labelled advanced research profile.

## Experimental Evidence Demo

1. Open `benchmarks/benchmark_config.json`: show baseline 64 MiB / t=3 / p=2, 3 warm-ups, 30 measured runs, seed and synthetic input lengths.
2. Open `benchmarks/environment.json`: show actual machine/software and source hashes. Explain these are compute-only Python/Node timings.
3. Open `benchmarks/executed/01_argon2_parameter_sweep_EXECUTED.ipynb` (or its immutable run-specific copy). Show stored execution counters and outputs without rerunning.
4. Scroll to individual raw rows. Open the corresponding `raw_results/<run_id>/*.csv`: note separate warm-up/measured phases and 30 measured observations per configuration.
5. Show count/mean/median/sample SD/min/max/p95 summary. Error bars are SD, not confidence intervals.
6. Show the memory/time/parallelism graphs and highlighted Paper Baseline.
7. Open `benchmarks/figures/`: show the exported 300-DPI versions of the same displayed graphs.
8. Open `RUN_MANIFEST.json`: check `success: true`, timestamps, run ID, machine/config, output paths and hashes. Hashes identify retained artifacts; they are not independent attestations.
9. Open `02_v1_v2_performance_comparison_EXECUTED.ipynb`: explain actual frozen V1 native-Python generation, actual V2 JS/WASM cryptographic unlock, then already-unlocked password generation. No human/network/SMS time is included, and runtime differences confound absolute comparisons.
10. Show the complete-session graph: N actual derivations for V1 versus one V2 unlock plus N actual derivations. Do not claim an equivalent-operation blanket speedup.
11. Open `03_results_summary_EXECUTED.ipynb`, “Results Suitable for Presentation”, and `processed_results/presentation_summary.csv`. Show exact measured report links in `BENCHMARK_RESULTS.md`.
12. To reproduce, close other CPU-heavy work and run `python run_all_benchmarks.py` from the benchmarks directory. This creates a new run ID and retains previous raw data. For manual proof, Run All → Save → close/reopen the notebook; outputs remain visible. Notebook 03 loads existing CSVs and does not rerun expensive derivations.

Use synthetic credentials only. Do not project a real recovery key, development device key, debugger heap, network-body dump or clipboard contents. R and derived keys are never displayed. The Research Demo shows only a short public fingerprint and ciphertext/status information. This demonstration does not change any real external website automatically.

## Prepare

Start the V2 backend/frontend using README commands. Open `http://localhost:5174`. Decide whether the live physical authenticator actually supports PRF by using the registration test; do not infer this from the operating system or successful passkey creation. If unsupported, explicitly select **Research Compatibility Mode**, explain the substitution, and exclude it from hardware-factor security claims. The automated suite separately demonstrates a browser virtual PRF authenticator and clearly records that limitation.

Have a private place to save the one-time recovery kit and, for compatibility, the development device key. Use a disposable account name such as `viva-demo-01`. Keep the same password policy for the account throughout the stability demonstrations.

## Showcase sequence

1. Briefly show the frozen Version-1 README/actual generator. Explain OTP login and `U || D || M || S → Argon2id → paper conversion`. Do not run destructive baseline operations or edit its database. Note its documented paper-example inconsistencies.
2. Run the synthetic read-only baseline comparison (`npm run demo:compare`) to show actual changes when M/U/D vary. No generated passwords are printed and no baseline state is changed.
3. In Version 2, select Register. Enter a user identifier and a new master password twice. The master password stays in the browser.
4. Register device and test PRF. Show the real `Device registered`, `WebAuthn`, and `PRF support` status. Unsupported PRF leaves Secure Mode blocked. If using compatibility, choose it explicitly, save the development key privately and acknowledge its copyable/non-hardware nature.
5. Click Generate & encrypt 256-bit R. R comes from browser CSPRNG, not from M. Show `Plaintext R: HIDDEN` and its short fingerprint. Do not expose the recovery key to the audience; save it privately and acknowledge.
6. Open Research Demo / Crypto Trace. In under two minutes explain: Argon2id hardens M; PRF supplies the second unlock input; HKDF combines/separates keys; AES-GCM unlocks R; R separately derives site and metadata keys; HMAC + versioned formatter creates the site output. These operations do different jobs, not repeated encryption.
7. Show registration/current fingerprints and MATCH. Point to TEMPORARY/SECRET/NOT STORED labels and the real mode badge.
8. Run the local database inspection below. Show encrypted root/recovery wrappers, public credential information if present, and absence of plaintext-secret columns. Explain that byte-search tests complement this schema inspection.
9. Add a synthetic Gmail account: display name `Gmail research`, website user ID `alice@example.test`, domain `gmail.com`, length 20 and the default character policy. Policy and human-readable metadata are encrypted; AccountID is random.
10. Generate and copy the password. It is masked, exists only temporarily, and clears after 60 seconds. For an external acceptance demonstration, use a disposable test website/account; the manager cannot verify that website's result.
11. Logout and reload the browser. Optionally restart the backend; it retains encrypted records but loses bearer sessions.
12. Login with the same M and device. In compatibility mode provide the saved development key. Show the same root fingerprint/MATCH.
13. Select the saved Gmail entry and regenerate. Compare privately/in the automated tests that the password matches the pre-logout output. Do not print it to a terminal or save it as a file for comparison.
14. Open Change Master Password, provide old M and new M twice, verify device again. This rewraps SAME R with fresh AuthSalt/nonce and revokes old sessions.
15. Logout and login with new M/device. Show root fingerprint unchanged and regenerate the same Gmail password. The original master password no longer unwraps the current root wrapper.
16. Edit display metadata: first change username; save and regenerate, showing identical result via private comparison. Then change domain; save and regenerate again. AccountID and revision stay unchanged.
17. Click Change password. Show candidate revision 1, while current revision remains 0. Copy candidate if demonstrating an external update.
18. Cancel rotation. Current revision remains 0 and the original password is still reproducible.
19. Start rotation again. In a disposable external account or explicit simulation, set the candidate. Only after success click `Yes, website accepted — commit`. Current revision becomes 1; regenerated output differs from revision 0. The app relies on your confirmation and cannot inspect the actual website.
20. Inspect SQLite again: metadata ciphertext/nonce and public revision are stored; no site password is stored. Explain integrity AAD includes account/user/revision/versions.
21. Logout and choose Forgot master password / lost device. Privately enter the saved Recovery Key and a new master password. Decrypt the recovery wrapper client-side, register a new credential/test PRF (or explicitly choose a new development factor), and rewrap SAME R.
22. Save the NEW one-time recovery kit. Recovery rotates the secret and replaces the active credential, revoking old sessions. Show the root fingerprint unchanged. Generate the revision-1 Gmail password again: same result as after rotation.
23. Demonstrate ciphertext corruption using the automated synthetic browser test (`npm run test:e2e`). It modifies one byte of encrypted metadata in an isolated test database and confirms that the real UI refuses to decrypt it. Do not damage your presentation vault or Version 1.
24. Show the comparison table and threat model: M compromise alone differs from both-factor compromise; a stolen recovery key remains dangerous; runtime malware and manual phishing paste remain possible.
25. Show test/build results and state the exact authenticator result: physical test result if you observed it live; otherwise virtual PRF validation only. Never relabel development compatibility as hardware PRF security.

## Local inspection from ICS_Project

```powershell
$env:PYTHONPATH = (Resolve-Path version_2/backend).Path
& .\version_2\backend\.venv\Scripts\python.exe -m app.tools.inspect_db
Remove-Item Env:PYTHONPATH
```

For a synthetic browser DB, pass `--database` with its path under `version_2/backend/tests/runtime/`. These DBs contain ciphertext and public metadata from disposable tests; recovery/device secrets remain test-runtime-only, so they are not intended as reusable login fixtures. `research/database-inspection.txt` is the values-free audit recorded after validation. One compatibility account is deliberately tampered at the end of the browser test; this does not indicate failure of the encryption design.

## Two-minute explanation

“Version 1 directly mixes the human master password with user ID, domain and stored salt. Version 2 randomly generates a root key once. The human password and an authenticator PRF unlock that root; they do not generate website passwords. Separate keys from the root handle site generation and metadata encryption. A stable AccountID and explicit revision determine each password. Changing M rewraps the same root, while changing a site password stages a new revision. Recovery restores the root with an independent high-entropy secret and replaces a lost device. We still do not store site passwords, and we explicitly distinguish virtual tests, real physical support and development compatibility.”
