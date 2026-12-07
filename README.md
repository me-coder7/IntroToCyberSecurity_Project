# Secure Dynamic Password Manager Without Password Storage (`rootkey.`)

A cybersecurity research project analyzing, reproducing, and architecturally improving a deterministic password-manager scheme without server-side or client-side password storage.

Built around the IEEE ICSCSA 2026 paper **"A Two Factor Dynamic Password Scheme for Password Manager without Storing Passwords"** by S. Rajarajan, V. Vikash, and K. Pival Harshita ([`p-6.pdf`](p-6.pdf), DOI: `10.1109/ICSCSA65397.2026.11708555`), this repository contains:

- **`version_1/`** — A faithful, frozen research baseline implementing the original paper's scheme (`U || D || M || S → Argon2id → accumulator/XOR`).
- **`version_2/` (`rootkey.`)** — An improved cryptographic architecture introducing a random 256-bit Root Derivation Key (`R`), client-side cryptography, WebAuthn PRF device binding (with optional SMS OTP fallback and explicit compatibility mode), AES-256-GCM encrypted account metadata, staged password rotation, and independent offline recovery.
- **`argon2_graphs/` & `version_2/benchmarks/`** — Reproducible Argon2id parameter sweeps and V1-vs-V2 execution-latency experiments with raw CSVs, statistical summaries, executed Jupyter notebooks, and 300-DPI figures.
- **`report/`, `study_guide/`, `presentation_script/`, `version_2/presentation/`** — Full 25-page academic report, 10-slide presentation deck, speaker script, and 26-page teammate study guide.

---

## Table of Contents

1. [Architectural Evolution: Version 1 → Version 2](#architectural-evolution-version-1--version-2)
2. [Screenshots & UI Walkthrough](#screenshots--ui-walkthrough)
   - [Proposed Root-Key & Recovery Flow](#proposed-root-key--recovery-flow)
   - [Version 2 (`rootkey.`) Interface](#version-2-rootkey-interface)
   - [Version 1 (Frozen Paper Baseline) Interface](#version-1-frozen-paper-baseline-interface)
3. [Version 1 vs Version 2 Comparison](#version-1-vs-version-2-comparison)
4. [Benchmark & Argon2id Experimental Results](#benchmark--argon2id-experimental-results)
5. [Repository Structure](#repository-structure)
6. [Quick Start — Running Locally](#quick-start--running-locally)
7. [Tests, Audits & Verification](#tests-audits--verification)
8. [Documentation, Reports & Presentations](#documentation-reports--presentations)
9. [Threat Model & Research Boundaries](#threat-model--research-boundaries)

---

## Architectural Evolution: Version 1 → Version 2

Both versions deliberately share the same **React + Vite + FastAPI + SQLite** stack so architectural comparisons isolate cryptographic design changes rather than framework differences.

### Version 1 — Original Paper Baseline
In the original paper scheme, website passwords are derived directly from the human master password (`M`) concatenated with plaintext metadata:

```text
I = U || D || M || S   (direct UTF-8 concatenation; M sent per generation request)
I, S → Argon2id (m=64 MiB, t=3, p=2, 32 bytes) → accumulator/XOR conversion → A–Z / a–z / 0–9 password
```

Because `M` is directly inside the derivation input alongside stored `U`, `D`, and `S`:
- There is no master-password verifier (a mistyped `M` silently yields a wrong site password).
- Changing `M` changes every derived website password across all accounts.
- Forgetting `M` permanently loses access to all derived passwords (OTP only authenticates login).
- Editing username (`U`) or domain (`D`) alters the derived password, and password rotation immediately overwrites `S1` with `S2` without rollback or external-site confirmation.

### Version 2 (`rootkey.`) — Stable 256-Bit Root Key Architecture
Version 2 decouples human authentication from website-password generation by introducing a browser-generated random **256-bit Root Derivation Key (`R`)**:

```text
M ──► Argon2id (browser WASM, 64 MiB, t=3, p=2) ──┐
Device Factor (WebAuthn PRF / SMS factor / Dev)  ──┴──► HKDF-SHA256 ──► K_unlock ──► AES-256-GCM unwrap ──► R (memory only)
                                                                                                             │
    ┌────────────────────────────────────────────────────────────────────────────────────────────────────────┤
    ▼                                                    ▼                                                   ▼
HKDF → K_site                                    HKDF → K_metadata                                    HKDF → Ed25519 Seed
HMAC-SHA256(AccountID, revision, version)        AES-256-GCM encrypted metadata                       Root-holder authorization
→ Rejection-sampled policy formatter             (display name, username, domain, policy)             proofs for API commits

User-held random 256-bit Recovery Key ──► HKDF ──► Independent AES-256-GCM wrapper of the SAME R
```

Key architectural guarantees:
- **Zero-knowledge server storage**: SQLite stores only `AuthSalt`, `PRF salt`, public WebAuthn credential material, Ed25519 public verification key, AES-GCM encrypted root wrappers, and AES-GCM encrypted metadata — never `M`, `R`, `K_site`, `K_metadata`, or generated website passwords.
- **Stable passwords across master-password changes & recovery**: Changing `M` or recovering from a lost device unwraps and rewraps the **same `R`**, leaving every `AccountID` and derived site password intact.
- **Editable encrypted metadata**: Changing display name, username, or domain updates AES-GCM ciphertext while keeping `AccountID` and `revision` fixed, preserving the website password.
- **Staged password rotation**: Clicking *Change password* generates a candidate (`revision + 1`) first; the database commits only after explicit user confirmation (`Yes, website accepted — commit`) with compare-and-swap (`record_version`) and Ed25519 root-holder proof.
- **Multiple authentication options**: Supports **Passkey / Phone (WebAuthn PRF — Recommended)**, **Mobile SMS OTP (Fallback via development terminal or Twilio Verify)**, **Enable Both** (two independent wrappers around the same `R`), and an explicitly labeled **Research Compatibility Mode** (development factor).

---

## Screenshots & UI Walkthrough

### Proposed Root-Key & Recovery Flow

![Proposed Rootkey Architecture and Recovery Flow](UI_reference_friend/rootkey-manager-project-2026-10-23/Password%20Manager%20Key%20Recovery%20Flow_New%20apprach_Proposed.png)

### Version 2 (`rootkey.`) Interface

| Login & Method Selection | Device Enrollment & PRF Check |
| :---: | :---: |
| ![Version 2 Login](docs/screenshots/v2-login.png) | ![Version 2 Registration](docs/screenshots/v2-register-methods.png) |
| *Master password + Passkey/Phone (PRF), SMS OTP fallback, or legacy dev key* | *Observed WebAuthn credential verification and 32-byte PRF check before wrapping `R`* |

| Encrypted Vault & On-Demand Password Generation | Policy-Driven Account Creation |
| :---: | :---: |
| ![Version 2 Vault](docs/screenshots/v2-vault.png) | ![Version 2 Add Account](docs/screenshots/v2-add-account.png) |
| *AES-GCM decrypted metadata table, search/filter, and 60s auto-clearing temporary password* | *Per-account encrypted password policy (length 8–128, character classes, custom symbol set)* |

| Security Overview | Live Crypto Trace (Secure PRF Mode) |
| :---: | :---: |
| ![Version 2 Security](docs/screenshots/v2-security.png) | ![Version 2 Crypto Trace](docs/screenshots/v2-crypto-trace.png) |
| *Explicit authentication boundary, PRF status, recovery wrapper, and metadata protections* | *Step-by-step key lifecycle, matching root fingerprint (`MATCH ✓`), and storage audit* |

| In-App Benchmark Explorer | In-App V1 vs V2 Architecture Comparison |
| :---: | :---: |
| ![Version 2 Benchmarks](docs/screenshots/v2-benchmarks.png) | ![Version 2 Comparison](docs/screenshots/v2-comparison.png) |
| *Read-only presentation of 720 measured observations and exported 300-DPI charts* | *Side-by-side summary of original baseline vs Version 2 properties* |

### Version 1 (Frozen Paper Baseline) Interface

| Version 1 OTP Access | Version 1 Dynamic Password Generation |
| :---: | :---: |
| ![Version 1 Login](docs/screenshots/v1-login.png) | ![Version 1 Accounts](docs/screenshots/v1-accounts.png) |
| *Mobile OTP authentication (`U + D + M + S → Argon2id → Password`)* | *Plaintext `U`, `D`, 32-hex `S` metadata and per-request master password entry* |

---

## Version 1 vs Version 2 Comparison

| Property | Version 1 (Frozen Paper Baseline) | Version 2 (`rootkey.`) |
|---|---|---|
| **Password root** | Human master password `M` in `U \|\| D \|\| M \|\| S` | Random browser-generated 256-bit root `R` |
| **Authentication factor** | 6-digit mobile OTP (dev terminal provider) | Verified WebAuthn PRF; optional server-assisted SMS OTP fallback |
| **Master password check** | None; wrong `M` outputs an unusable password | Wrong factors fail AES-GCM root authentication before unlock |
| **Secret processing** | `M` sent to FastAPI on every generation request | `M`, Argon2id, PRF, `R`, recovery & site passwords stay in browser |
| **Site derivation** | `Argon2id(U \|\| D \|\| M \|\| S)` + accumulator/XOR | `HKDF(R) → K_site` + `HMAC-SHA256(AccountID, rev, ver)` + rejection-sampled formatter |
| **Master password change** | Changes every site password | Rewraps same `R` with fresh salt/nonce; site passwords unchanged |
| **Account recovery** | Impossible if `M` is forgotten | Offline 256-bit recovery key restores same `R` and replaces device/MP |
| **Username / domain edit** | Derivation inputs; edits alter password | AES-GCM encrypted metadata edits; `AccountID` & passwords unchanged |
| **Password rotation** | Immediate salt overwrite, no rollback | Staged candidate (`rev + 1`) committed only on explicit confirmation |
| **Metadata storage** | Plaintext `U`, `D`, `S`, `L` in SQLite | AES-256-GCM encrypted metadata bound via AAD |
| **Site passwords stored** | **No** | **No** |

---

## Benchmark & Argon2id Experimental Results

All measurements below are compute-only timings from the executed experiment runs documented in [`version_2/benchmarks/BENCHMARK_RESULTS.md`](version_2/benchmarks/BENCHMARK_RESULTS.md) (`run_20261022T185703_057881Z`, 720 measured observations + 72 warm-ups on an Intel Core i5-13450HX / Windows 11) and [`argon2_graphs/output/README.md`](argon2_graphs/output/README.md) (`20261023T211500Z`, 780 retained observations).

| Argon2id Parameter Sweeps (Original vs Browser WASM) | V1 vs V2 Operation Stage Latency | Multi-Password Session Amortization |
| :---: | :---: | :---: |
| ![Argon2 Parameter Comparison](argon2_graphs/output/Combined_Argon2_Comparison_Simplified.png) | ![V1 vs V2 Operation Latency](version_2/benchmarks/figures/v1_v2_operation_latency.png) | ![Session Password Count vs Time](version_2/benchmarks/figures/session_password_count_vs_total_time.png) |

### Key Measured Takeaways (`run_20261022T185703_057881Z`)

| Operation / Session | Runtime & Scope | Mean ± SD (ms) | Median (ms) | P95 (ms) |
|---|---|---:|---:|---:|
| **V1 website generation** | Native Python `argon2-cffi` (64 MiB, t=3, p=2) | `86.242 ± 5.291` | `84.822` | `91.894` |
| **V2 cryptographic unlock** | Browser JS / WASM (`hash-wasm` Argon2id + HKDF + AES-GCM) | `208.616 ± 24.666` | `201.626` | `272.012` |
| **V2 post-unlock generation** | JS WebCrypto (`HKDF` + `HMAC-SHA256` + formatter) | `0.361 ± 0.119` | `0.358` | `0.576` |
| **V1 session (20 passwords)** | 20 full native Argon2id derivations | `1842.712 ± 94.002` | — | `1981.839` |
| **V2 session (20 passwords)** | 1 WASM unlock + 20 post-unlock derivations | `233.858 ± 23.400` | — | `271.809` |

> **Interpretation note:** Native Python C extensions and browser WASM runtimes differ, and V2 unlock vs V1 per-site generation perform different architectural stages. These figures illustrate how V2 pays the expensive Argon2id cost **once at vault unlock** and derives subsequent site passwords in sub-millisecond time (~`0.36 ms`).

---

## Repository Structure

```text
ICS_Project/
├── p-6.pdf                          # Source ICSCSA 2026 research paper
├── README.md                        # Project overview, screenshots, and usage guide
├── RUN_ON_ANOTHER_LAPTOP.md         # Step-by-step cmd.exe setup guide for teammates
├── docs/screenshots/                # Live captured UI screenshots (V1 & V2)
├── version_1/                       # Frozen paper-baseline implementation
│   ├── backend/                     # FastAPI + SQLite + original Argon2id generator + tests
│   ├── frontend/                    # React + Vite baseline UI
│   └── *.md                         # Paper mapping, ambiguities, Argon2 notes, limitations
├── version_2/                       # Improved Rootkey implementation
│   ├── backend/                     # FastAPI + SQLite + WebAuthn + Twilio/dev OTP + tests
│   ├── frontend/                    # React + Vite + hash-wasm + WebCrypto + Playwright E2E
│   ├── benchmarks/                  # Jupyter notebooks, raw/processed CSVs, manifest, figures
│   ├── presentation/                # 10-slide presentation deck (.pptx / .pdf) & notes
│   ├── research/                    # Schema audits, diffs, and reference UI captures
│   └── *.md                         # Crypto spec, threat model, recovery, auth, test reports
├── argon2_graphs/                   # Standalone Argon2id parameter sweeps & 300-DPI PNG/SVG charts
├── report/                          # 25-page project report (.docx / .pdf) & build scripts
├── presentation_script/             # Presentation speaker script (.docx / .pdf)
├── study_guide/                     # 26-page teammate study guide (.docx / .pdf)
├── UI_reference_friend/             # Reference Rootkey UI & proposed recovery flow diagram
└── tools/                           # Graph generators and safe source-packaging scripts
```

---

## Quick Start — Running Locally

### Prerequisites
- **Python 3.11+** (validated on Python 3.13.7)
- **Node.js 22.12+** and **npm** (validated on Node 24.11.0)
- **Google Chrome** (optional, required only if running Playwright E2E tests)

### Option A: Run Version 2 (`rootkey.` — Recommended)

Open two terminals from the repository root (`ICS_Project/`):

**1. Install & start backend (Terminal 1 — PowerShell):**
```powershell
python -m venv version_2/backend/.venv
& .\version_2\backend\.venv\Scripts\python.exe -m pip install -r version_2/backend/requirements-dev.txt
& .\version_2\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir version_2/backend --host 127.0.0.1 --port 8002 --no-access-log
```

**2. Install & start frontend (Terminal 2 — PowerShell):**
```powershell
cd version_2/frontend
npm ci
npm run dev
```

Open **[http://localhost:5174](http://localhost:5174)** in your browser (always use `localhost`, not `127.0.0.1`, because WebAuthn RP ID is bound to `localhost`).

- **Development OTP mode (default):** No Twilio account is required. Choosing *Mobile SMS OTP — Fallback* displays `DEVELOPMENT OTP MODE` and prints random 6-digit verification codes in the backend terminal.
- **Optional real SMS via Twilio Verify:** Copy `version_2/backend/.env.example` to `version_2/backend/.env` (gitignored), set `V2_OTP_PROVIDER=twilio`, add your own Twilio Verify credentials, and generate a persistent 32-byte `V2_SMS_FACTOR_KEY`. See [`version_2/AUTHENTICATION_METHODS.md`](version_2/AUTHENTICATION_METHODS.md) for full details.

<details>
<summary>macOS / Linux shell equivalents for Version 2</summary>

```bash
# Terminal 1 (Backend)
python3 -m venv version_2/backend/.venv
./version_2/backend/.venv/bin/python -m pip install -r version_2/backend/requirements-dev.txt
./version_2/backend/.venv/bin/python -m uvicorn app.main:app --app-dir version_2/backend --host 127.0.0.1 --port 8002 --no-access-log

# Terminal 2 (Frontend)
cd version_2/frontend
npm ci
npm run dev
```
</details>

---

### Option B: Run Version 1 (Frozen Paper Baseline)

Open two terminals inside `version_1/`:

**1. Backend (Terminal 1 — PowerShell):**
```powershell
cd version_1/backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

**2. Frontend (Terminal 2 — PowerShell):**
```powershell
cd version_1/frontend
npm ci
npm run dev
```

Open **[http://localhost:5173](http://localhost:5173)**. Development OTPs print in the Version 1 backend terminal.

---

## Tests, Audits & Verification

### Version 2 Checks (from `ICS_Project/`)
```powershell
# Backend unit & API tests
& .\version_2\backend\.venv\Scripts\python.exe -m pytest version_2/backend/tests -q

# Values-free SQLite schema/column audit
$env:PYTHONPATH = (Resolve-Path version_2/backend).Path
& .\version_2\backend\.venv\Scripts\python.exe -m app.tools.inspect_db
Remove-Item Env:PYTHONPATH

# Frontend crypto & view unit tests + production build
npm --prefix version_2/frontend test
npm --prefix version_2/frontend run build

# End-to-end Playwright Chrome tests (uses isolated temp DB & ports 8003/5175)
& .\version_2\backend\.venv\Scripts\Activate.ps1
npm --prefix version_2/frontend run test:e2e
npm --prefix version_2/frontend run demo:compare
```

### Version 1 Checks (from `version_1/backend/`)
```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m app.tools.reproduce_paper_example
.\.venv\Scripts\python.exe -m app.tools.inspect_db
```

### Validate Benchmark Manifests Without Rerunning Experiments
```powershell
cd version_2/benchmarks
python run_all_benchmarks.py --validate-only
```

---

## Documentation, Reports & Presentations

### Academic Deliverables
- **Full Project Report (25 pages):** [`report/output/ICS_Password_Manager_Project_Report.pdf`](report/output/ICS_Password_Manager_Project_Report.pdf) · [`.docx`](report/output/ICS_Password_Manager_Project_Report.docx)
- **Presentation Slides (10 slides):** [`version_2/presentation/output/Secure_Dynamic_Password_Manager_10_Slides.pdf`](version_2/presentation/output/Secure_Dynamic_Password_Manager_10_Slides.pdf) · [`.pptx`](version_2/presentation/output/Secure_Dynamic_Password_Manager_10_Slides.pptx)
- **Speaker Script:** [`presentation_script/output/Password_Manager_Presentation_Script.pdf`](presentation_script/output/Password_Manager_Presentation_Script.pdf) · [`Slide_Guide_Notes_and_Source_Claims.md`](version_2/presentation/output/Slide_Guide_Notes_and_Source_Claims.md)
- **Teammate Study Guide (26 pages):** [`study_guide/output/Password_Manager_Teammate_Study_Guide.pdf`](study_guide/output/Password_Manager_Teammate_Study_Guide.pdf)
- **Argon2 Parameter Graph Pack:** [`argon2_graphs/output/Argon2_Parameter_Graphs.pdf`](argon2_graphs/output/Argon2_Parameter_Graphs.pdf) · [`argon2_graphs/output/README.md`](argon2_graphs/output/README.md)

### Technical Specifications
- **Version 2 Architecture & Specs:** [`IMPROVED_CRYPTO_DESIGN.md`](version_2/IMPROVED_CRYPTO_DESIGN.md) · [`AUTHENTICATION_METHODS.md`](version_2/AUTHENTICATION_METHODS.md) · [`RECOVERY_DESIGN.md`](version_2/RECOVERY_DESIGN.md) · [`THREAT_MODEL.md`](version_2/THREAT_MODEL.md) · [`VERSION_COMPARISON.md`](version_2/VERSION_COMPARISON.md)
- **Version 2 Validation & Demos:** [`TEST_RESULTS.md`](version_2/TEST_RESULTS.md) · [`DEMO_GUIDE.md`](version_2/DEMO_GUIDE.md) · [`WEBAUTHN_PRF_NOTES.md`](version_2/WEBAUTHN_PRF_NOTES.md) · [`PASSKEY_TROUBLESHOOTING.md`](version_2/PASSKEY_TROUBLESHOOTING.md)
- **Version 1 Research Notes:** [`PAPER_IMPLEMENTATION_MAPPING.md`](version_1/PAPER_IMPLEMENTATION_MAPPING.md) · [`PAPER_AMBIGUITIES.md`](version_1/PAPER_AMBIGUITIES.md) · [`ARGON2_REPRODUCTION_NOTES.md`](version_1/ARGON2_REPRODUCTION_NOTES.md) · [`ORIGINAL_SCHEME_LIMITATIONS.md`](version_1/ORIGINAL_SCHEME_LIMITATIONS.md)

---

## Threat Model & Research Boundaries

This repository is an **academic research prototype**, not an audited production password manager:
- **Authenticator scope:** Secure Mode WebAuthn PRF has been validated end-to-end against Chrome's virtual CTAP2.1 PRF authenticator; physical hardware authenticator/phone PRF interoperability depends on the user's device and browser.
- **Explicit fallback distinctions:** SMS OTP fallback (server-assisted random factor encrypted with `V2_SMS_FACTOR_KEY`) and Research Compatibility Mode (copyable development factor) do **not** provide equivalent phishing/SIM-swap/hardware resistance to genuine WebAuthn PRF.
- **Residual risks:** Client/browser runtime compromise (XSS, malicious extensions, memory dumps), theft of the offline recovery key alongside the recovery ciphertext, or loss of both database wrappers and recovery key remain out-of-scope failure modes documented in [`version_2/THREAT_MODEL.md`](version_2/THREAT_MODEL.md).
- **Zero credentials in repository:** All private `.env` files, SQLite databases, encryption keys, installed dependencies, and temporary runtime files are excluded via `.gitignore`.
