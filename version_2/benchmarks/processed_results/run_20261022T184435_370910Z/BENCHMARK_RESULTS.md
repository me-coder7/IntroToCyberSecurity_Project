# Executed experimental results
Run `run_20261022T184435_370910Z`. All numbers below were computed from actual raw measurements.
Machine: 13th Gen Intel(R) Core(TM) i5-13450HX; 16 logical CPUs; 15.7 GiB RAM; Windows-11-10.0.26300-SP0.
Three warm-ups excluded from statistics; 30 measured runs per setting. Values are milliseconds. SD uses n−1; p95 uses linear interpolation. Timings are workload observations, not security percentages.
## Argon2 parameter sweeps
| Sweep | Setting (MiB/t/p) | Mean ± SD (ms) | Median | P95 |
|---|---|---|---|---|
| memory | 16/3/2 | 72.202 ± 17.464 | 69.293 | 99.515 |
| memory | 32/3/2 | 69.551 ± 17.162 | 62.623 | 112.083 |
| memory — Paper Baseline | 64/3/2 | 171.941 ± 36.576 | 169.528 | 219.468 |
| memory | 128/3/2 | 274.733 ± 33.986 | 270.282 | 338.609 |
| memory | 256/3/2 | 382.999 ± 54.185 | 356.493 | 509.287 |
| time | 64/1/2 | 76.057 ± 19.769 | 72.472 | 114.354 |
| time | 64/2/2 | 114.944 ± 26.343 | 116.565 | 149.336 |
| time — Paper Baseline | 64/3/2 | 174.982 ± 36.085 | 183.986 | 222.747 |
| time | 64/4/2 | 229.736 ± 39.659 | 225.312 | 282.546 |
| time | 64/5/2 | 268.143 ± 50.854 | 281.260 | 329.453 |
| parallelism | 64/3/1 | 268.154 ± 47.365 | 272.884 | 334.700 |
| parallelism — Paper Baseline | 64/3/2 | 177.496 ± 27.755 | 177.228 | 223.293 |
| parallelism | 64/3/4 | 143.369 ± 18.702 | 144.417 | 164.916 |

Each sweep holds the other two parameters fixed. Higher configured memory/time generally increases the work of legitimate derivation and guessing, with additional user latency/resource costs. This run is not an attack benchmark.
- memory: measured mean at 16 = 72.202 ms; at 256 = 382.999 ms. Lowest tested mean: 32 (69.551 ms). This does not prove a universal optimum.
- time: measured mean at 1 = 76.057 ms; at 5 = 268.143 ms. Lowest tested mean: 1 (76.057 ms). This does not prove a universal optimum.
- parallelism: measured mean at 1 = 268.154 ms; at 4 = 143.369 ms. Lowest tested mean: 4 (143.369 ms). This does not prove a universal optimum.

Evidence: [argon2_memory_sweep.csv](raw_results/run_20261022T184435_370910Z/argon2_memory_sweep.csv), [argon2_time_sweep.csv](raw_results/run_20261022T184435_370910Z/argon2_time_sweep.csv), [argon2_parallelism_sweep.csv](raw_results/run_20261022T184435_370910Z/argon2_parallelism_sweep.csv).
Notebook: [01 executed](executed/run_20261022T184435_370910Z/01_argon2_parameter_sweep_EXECUTED.ipynb).
Figures: [argon2_memory_vs_latency.png](figures/run_20261022T184435_370910Z/argon2_memory_vs_latency.png), [argon2_timecost_vs_latency.png](figures/run_20261022T184435_370910Z/argon2_timecost_vs_latency.png), [argon2_parallelism_vs_latency.png](figures/run_20261022T184435_370910Z/argon2_parallelism_vs_latency.png).
## Actual implementation operations
| Operation | Mean ± SD (ms) | Median | P95 |
|---|---|---|---|
| v1_generation | 86.9396 ± 1.8073 | 86.6613 | 89.9864 |
| v2_unlock | 224.3910 ± 33.6237 | 211.7525 | 277.1741 |
| v2_generation | 0.3190 ± 0.1007 | 0.2893 | 0.5181 |

V1 calls the actual frozen Python `generate_password` (concatenation, native Argon2id, paper conversion). V2 calls the actual frontend JS modules in Node: unlock includes hash-wasm Argon2id, HKDF and AES-GCM decryption; post-unlock generation includes HKDF K_site, HMAC and the policy formatter. Root/factor setup, process startup, IPC, database I/O, WebAuthn prompts, SMS delivery and human input are excluded.
**Fairness:** both the stage of computation and the native-Python versus JS/WASM runtime differ. These are operational measurements of this implementation, not an equivalent-operation speedup ratio. V1 hardens every generated password; V2 hardens at unlock then derives from the unlocked random root.
Evidence: [operation CSV](raw_results/run_20261022T184435_370910Z/v1_v2_operation_latency.csv), [02 executed](executed/run_20261022T184435_370910Z/02_v1_v2_performance_comparison_EXECUTED.ipynb), [operation figure](figures/run_20261022T184435_370910Z/v1_v2_operation_latency.png).
## Complete multi-password sessions
| Operation | Passwords | Mean ± SD (ms) | P95 |
|---|---|---|---|
| v1_session | 1 | 182.328 ± 28.189 | 230.994 |
| v1_session | 5 | 815.930 ± 116.920 | 978.242 |
| v1_session | 10 | 887.540 ± 30.734 | 945.431 |
| v1_session | 20 | 2364.331 ± 787.067 | 3637.367 |
| v2_session | 1 | 369.615 ± 74.056 | 475.893 |
| v2_session | 5 | 208.217 ± 6.500 | 216.672 |
| v2_session | 10 | 445.130 ± 85.136 | 591.017 |
| v2_session | 20 | 419.927 ± 73.509 | 535.395 |

Evidence: [session CSV](raw_results/run_20261022T184435_370910Z/session_latency.csv), [session figure](figures/run_20261022T184435_370910Z/session_password_count_vs_total_time.png).
## Presentation graph selection
Use the memory sweep, time-cost sweep and complete-session graph to explain the measured cost trade-off and amortized architecture. Add the operation graph only with its two-stage V2 explanation and runtime caveat. Parallelism is a useful backup slide: measured performance depends on hardware and runtime.
## Limits
Single Windows machine, sequential blocks with seeded block-order randomization, background activity/CPU scheduling/power/temperature not controlled. No accurate peak-RSS measurement, GPU guessing study, concurrency/load test, human/passkey/SMS latency or physical-phone PRF validation. Configured Argon2 memory is not a measured process-memory peak. Browser performance can differ from Node. Source hashes, environment and execution plans identify this run; hashes alone are not independent proof of execution.
Final tables: [presentation_summary.csv](processed_results/run_20261022T184435_370910Z/presentation_summary.csv). Summary notebook: [03 executed](executed/run_20261022T184435_370910Z/03_results_summary_EXECUTED.ipynb). Manifest: [RUN_MANIFEST.json](executed/run_20261022T184435_370910Z/RUN_MANIFEST.json).
