# Experimental methodology

## Research questions and boundaries

1. How do Argon2id memory, time cost and parallelism change legitimate derivation latency on this machine?
2. Where do the actual V1 and V2 implementations spend cryptographic computation?
3. How does complete cryptographic processing change for sessions containing 1, 5, 10 and 20 generated passwords?

The random-root design is the architectural security contribution. Parameter tuning is an additional empirical evaluation, not a substitute for the root design. No results or conclusions are synthesized before execution. No real user data, master password, phone number, root, factor or generated website password is saved in results. The config's public synthetic password is intentionally nonsecret.

## Machine and software record

`environment.json` and the immutable `raw_results/<run_id>/environment.json` are automatically populated with UTC timestamps, OS, CPU model, physical/logical cores, RAM, current Python/Node versions, native/scientific/Jupyter library versions, frontend JS dependency versions, Git commit/status, benchmark configuration and source hashes. Unavailable data is null rather than guessed. This is a local Windows machine, not a standardized cloud benchmark. See the exact run record for specifications. Browser is null: these are compute-only Python/Node measurements.

## Paper baseline and parameter sweep

Paper Baseline = **64 MiB / 65536 KiB, t=3, p=2, 32-byte output**. The paper calls this 64 MB; graphs use MiB to state the actual binary units used by the code.

| Sweep | Values | Other settings |
|---|---|---|
| Memory | 16, 32, 64, 128, 256 MiB | t=3, p=2 |
| Time cost | 1, 2, 3, 4, 5 | 64 MiB, p=2 |
| Parallelism | 1, 2, 4 lanes | 64 MiB, t=3 |

Every configuration invokes native `argon2.low_level.hash_secret_raw` with Type.ID. Sweep inputs are the public synthetic master-password bytes plus the fixed 16-byte test salt in `benchmark_config.json`. The output is discarded. Three identical paper-baseline settings appear in separate independently measured sweep blocks; their noise is retained, not merged or selected opportunistically. We do not claim higher parallelism always lowers latency.

## Warm-up, run count and ordering

Every configuration/operation/session block has 3 warm-up runs followed by 30 measured runs. Warm-up timings are stored with `phase=warmup` and excluded from statistics. Native measurements use `time.perf_counter_ns()`. JavaScript measures inside its process with `process.hrtime.bigint()`. Values are converted to milliseconds only after subtraction.

Configuration blocks are shuffled with the recorded seed (20261023 by default); operation/session blocks use seed+1. Actual block plans are saved. Work within each block is sequential. Blocks are not interleaved by individual observation, which remains a possible thermal/background-load limitation. No benchmark runs intentionally concurrently with browser tests. Source controls prevent accidental reduction of run counts without a documented methodology edit.

## Actual V1 invocation

Read-only `importlib` loads `version_1/backend/app/services/original_password_generator.py`; bytecode writes are disabled. Assertions check its production constants remain 65536 KiB / t=3 / p=2 / 32 bytes. The actual `generate_password(U,D,M,S,L)` call includes UTF-8 concatenation, Argon2id and the paper's accumulator/XOR conversion. No V1 database is opened. Single operations use the exact config values. Sessions vary the synthetic user suffix for N distinct records while preserving input structure; this only changes public dummy inputs. Output length is 20 to match V2's policy length; V1's paper default is 10 and production is unchanged.

## Actual V2 invocation

The Node worker imports the production frontend crypto modules without modifying them:

- **Cryptographic Unlock Cost**: `unwrapRoot` → hash-wasm Argon2id master hardening → HKDF(K_MP||test factor) → AES-GCM authenticated decryption of an existing root wrapper. Temporary returned bytes are wiped; wipe overhead is included. Root/factor creation and wrapper encryption happen before timing.
- **Post-unlock website generation**: `sitePassword` → HKDF K_site → HMAC of the versioned 16-byte AccountID, revision and derivation version → the actual rejection-sampling policy formatter. The root is already unlocked. K_site derivation is included as the application actually calls it per generation.
- **Complete session**: one actual unwrap followed by N full `sitePassword` calls from that root, measured as one operation; no extrapolated totals.

The persistent worker returns only timestamps and durations; passwords, roots and factors never cross the subprocess boundary or enter files. IPC/process startup/import/setup costs are excluded because the timer runs inside the worker. A random high-entropy test factor represents only a fixed crypto input, not an actual WebAuthn or SMS ceremony.

## Fairness and excluded work

V1 Python uses native Argon2 while V2 frontend JavaScript uses WASM Argon2 + WebCrypto in Node. Both **runtime** and **algorithmic stage/formatter** differ. This comparison records the deployed implementation's cryptographic work; it does not isolate one algorithm or justify a blanket “V2 is X times faster” statement. A browser/phone may have different timing. Native Argon2 parameter-sweep results are not presented as WASM/browser parameter measurements.

No unpredictable human, biometric, passkey UI, cross-device QR, SMS delivery/typing, carrier/network, server round trip, SQLite, metadata encryption or clipboard latency is included. Authentication UX latency, if collected in future, must be a separate study. No physical-phone PRF support is established by this experiment.

## Statistics and plots

Retain every row with run ID, UTC timestamp, operation, parameters, block order, run number, warm-up/measured phase, high-resolution duration, baseline flag, runtime and versions. Native rows identify argon2-cffi; V2 rows identify the actual loaded hash-wasm version and Node version. Python version records the orchestrator for all rows. The baseline flag on V2 generation denotes the enclosing root-wrapper setup, not an Argon2 call inside that timed generation. Summaries include count, mean, median, sample SD (ddof=1), minimum, maximum and p95 (linear quantile interpolation). ±SD error bars are not confidence intervals. Outliers are retained; no trimming or cherry-picking. Axes start at zero; operation micro-latency uses an explicitly separate linear detail panel. Graphs are 300-DPI PNGs and notebook outputs contain the same image bytes. `presentation_summary.csv` is derived from these statistics.

Configured memory is recorded. We intentionally omit peak-memory/RSS claims: a sampled process RSS on Windows/WASM is not a reliable exact Argon2 peak. Increased configured memory/time generally raises derivation work and the cost of large-scale guessing but also legitimate latency/resource use. We do not equate milliseconds with a security score or an attacker-throughput estimate.

## Integrity and reproduction

The one-command runner uses nbclient, preserves source notebooks, saves genuine executed copies with counters/outputs and never clears them. Raw data uses run-specific directories and exclusive-create writes. Latest stable statistics/figures/notebooks may be replaced only after preserving run-specific originals. A failed run is explicitly failed and retains partial evidence. Notebook 03 loads/validates CSVs without rerunning measurements. Validation recomputes statistics from raw rows and compares every saved statistic. The manifest hashes raw data, executed notebooks, figures, plans, config, environment and report. Hashes identify evidence, not independent attestations of execution.

## Measurement limitations

One machine/OS; no controlled power plan, CPU frequency, process affinity, thermal sensors, quiet-lab guarantee, repeated-day confidence, concurrent-load study, attacker GPU cost, physical authenticator validation or production security audit. Seeded ordering reduces systematic ordering effects but cannot eliminate noise. Background application/antivirus/JIT/WASM/GC/scheduler variance remains visible in SD/median/p95. Reproduce on the target device before selecting production settings. The experiments never mutate either production configuration; `git diff -- version_1` is checked after development against the pre-existing diff.
