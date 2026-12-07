# Executed experimental results
Run `run_20261022T185703_057881Z`. All numbers below were computed from actual raw measurements.
Machine: 13th Gen Intel(R) Core(TM) i5-13450HX; 16 logical CPUs; 15.7 GiB RAM; Windows-11-10.0.26300-SP0.
3 warm-ups excluded from statistics; 30 measured runs per setting. Values are milliseconds. SD uses n−1; p95 uses linear interpolation. Timings are workload observations, not security percentages.
## Argon2 parameter sweeps
| Sweep | Setting (MiB/t/p) | Mean ± SD (ms) | Median | P95 |
|---|---|---|---|---|
| memory | 16/3/2 | 21.101 ± 0.757 | 20.858 | 22.573 |
| memory | 32/3/2 | 42.707 ± 3.832 | 41.065 | 48.297 |
| memory — Paper Baseline | 64/3/2 | 91.197 ± 13.480 | 85.385 | 119.281 |
| memory | 128/3/2 | 164.586 ± 2.503 | 164.322 | 168.151 |
| memory | 256/3/2 | 344.390 ± 12.459 | 340.869 | 362.509 |
| time | 64/1/2 | 37.070 ± 3.215 | 36.424 | 39.253 |
| time | 64/2/2 | 59.607 ± 1.199 | 59.759 | 60.873 |
| time — Paper Baseline | 64/3/2 | 83.097 ± 1.402 | 82.924 | 85.289 |
| time | 64/4/2 | 104.320 ± 1.984 | 103.809 | 108.498 |
| time | 64/5/2 | 126.697 ± 4.829 | 125.477 | 133.177 |
| parallelism | 64/3/1 | 148.467 ± 8.777 | 146.345 | 166.927 |
| parallelism — Paper Baseline | 64/3/2 | 84.647 ± 3.091 | 83.698 | 89.681 |
| parallelism | 64/3/4 | 55.095 ± 4.769 | 53.464 | 61.725 |

Each sweep holds the other two parameters fixed. Higher configured memory/time generally increases the work of legitimate derivation and guessing, with additional user latency/resource costs. This run is not an attack benchmark.
- memory: measured mean at 16 = 21.101 ms; at 256 = 344.390 ms. Lowest tested mean: 16 (21.101 ms). This does not prove a universal optimum.
- time: measured mean at 1 = 37.070 ms; at 5 = 126.697 ms. Lowest tested mean: 1 (37.070 ms). This does not prove a universal optimum.
- parallelism: measured mean at 1 = 148.467 ms; at 4 = 55.095 ms. Lowest tested mean: 4 (55.095 ms). This does not prove a universal optimum.

Evidence: [argon2_memory_sweep.csv](../../raw_results/run_20261022T185703_057881Z/argon2_memory_sweep.csv), [argon2_time_sweep.csv](../../raw_results/run_20261022T185703_057881Z/argon2_time_sweep.csv), [argon2_parallelism_sweep.csv](../../raw_results/run_20261022T185703_057881Z/argon2_parallelism_sweep.csv).
Notebook: [01 executed](../../executed/run_20261022T185703_057881Z/01_argon2_parameter_sweep_EXECUTED.ipynb).
Figures: [argon2_memory_vs_latency.png](../../figures/run_20261022T185703_057881Z/argon2_memory_vs_latency.png), [argon2_timecost_vs_latency.png](../../figures/run_20261022T185703_057881Z/argon2_timecost_vs_latency.png), [argon2_parallelism_vs_latency.png](../../figures/run_20261022T185703_057881Z/argon2_parallelism_vs_latency.png).
## Actual implementation operations
| Operation | Mean ± SD (ms) | Median | P95 |
|---|---|---|---|
| v1_generation | 86.2420 ± 5.2907 | 84.8221 | 91.8939 |
| v2_unlock | 208.6160 ± 24.6656 | 201.6264 | 272.0118 |
| v2_generation | 0.3611 ± 0.1186 | 0.3580 | 0.5763 |

V1 calls the actual frozen Python `generate_password` (concatenation, native Argon2id, paper conversion). V2 calls the actual frontend JS modules in Node: unlock includes hash-wasm Argon2id, HKDF and AES-GCM decryption; post-unlock generation includes HKDF K_site, HMAC and the policy formatter. Root/factor setup, process startup, IPC, database I/O, WebAuthn prompts, SMS delivery and human input are excluded.
**Fairness:** both the stage of computation and the native-Python versus JS/WASM runtime differ. These are operational measurements of this implementation, not an equivalent-operation speedup ratio. V1 hardens every generated password; V2 hardens at unlock then derives from the unlocked random root.
Evidence: [operation CSV](../../raw_results/run_20261022T185703_057881Z/v1_v2_operation_latency.csv), [02 executed](../../executed/run_20261022T185703_057881Z/02_v1_v2_performance_comparison_EXECUTED.ipynb), [operation figure](../../figures/run_20261022T185703_057881Z/v1_v2_operation_latency.png).
## Complete multi-password sessions
| Operation | Passwords | Mean ± SD (ms) | P95 |
|---|---|---|---|
| v1_session | 1 | 97.639 ± 9.832 | 117.632 |
| v1_session | 5 | 500.522 ± 36.870 | 552.684 |
| v1_session | 10 | 947.899 ± 63.590 | 1042.291 |
| v1_session | 20 | 1842.712 ± 94.002 | 1981.839 |
| v2_session | 1 | 230.435 ± 24.514 | 284.809 |
| v2_session | 5 | 209.311 ± 12.645 | 237.008 |
| v2_session | 10 | 230.568 ± 24.812 | 276.917 |
| v2_session | 20 | 233.858 ± 23.400 | 271.809 |

Evidence: [session CSV](../../raw_results/run_20261022T185703_057881Z/session_latency.csv), [session figure](../../figures/run_20261022T185703_057881Z/session_password_count_vs_total_time.png).
## Presentation graph selection
Use the memory sweep, time-cost sweep and complete-session graph to explain the measured cost trade-off and amortized architecture. Add the operation graph only with its two-stage V2 explanation and runtime caveat. Parallelism is a useful backup slide: measured performance depends on hardware and runtime.
## Limits
Single Windows machine, sequential blocks with seeded block-order randomization, background activity/CPU scheduling/power/temperature not controlled. No accurate peak-RSS measurement, GPU guessing study, concurrency/load test, human/passkey/SMS latency or physical-phone PRF validation. Configured Argon2 memory is not a measured process-memory peak. Browser performance can differ from Node. Source hashes, environment and execution plans identify this run; hashes alone are not independent proof of execution.
Final tables: [presentation_summary.csv](../../processed_results/run_20261022T185703_057881Z/presentation_summary.csv). Summary notebook: [03 executed](../../executed/run_20261022T185703_057881Z/03_results_summary_EXECUTED.ipynb). Manifest: [RUN_MANIFEST.json](../../executed/run_20261022T185703_057881Z/RUN_MANIFEST.json).
