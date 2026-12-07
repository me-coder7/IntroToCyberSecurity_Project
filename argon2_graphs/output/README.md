# Argon2 parameter graphs - original and improved Rootkey

## Open these files

- `01_combined_parameter_comparison.png`: one figure containing all three comparisons.
- `02_original_version_parameters.png`: original implementation alone, three panels.
- `03_improved_rootkey_parameters.png`: improved implementation alone, three panels.
- `04_memory_comparison.png`, `05_time_count_comparison.png`, `06_parallelism_comparison.png`: a larger graph for each parameter.
- `Argon2_Parameter_Graphs.pdf`: all six figures, one per page.
- `svg/`: editable vector versions, including text labels.
- `data/argon2_measurements.csv`: all 780 retained measured observations.
- `data/argon2_statistics.csv`: summaries independently recomputed for this export.
- `scripts/regenerate_graphs.py`: regenerates this graph pack from its included data.

The PNGs are 3200 x 1800 pixels (16:9), suitable for inserting into PowerPoint.
The supplied presentation was not edited.

## What these graphs measure

The vertical axis is elapsed time in milliseconds for one Argon2id derivation.
Dots/squares are means of 30 measured runs; error bars show +/- one sample
standard deviation, not confidence intervals. Three warmups per configuration
were excluded. Lines connect tested settings; intermediate settings were not measured.
All measurements are positive; axes start at zero. Each overview panel has its own
vertical range. The memory axis uses base-2 spacing so each step doubles memory.

Only one parameter is varied at a time:

| Sweep | Values | Held constant |
| --- | --- | --- |
| Memory cost m | 16, 32, 64, 128, 256 MiB | t=3, p=2 |
| Time count t | 1, 2, 3, 4, 5 passes | m=64 MiB, p=2 |
| Parallelism p | 1, 2, 4 lanes | m=64 MiB, t=3 |

Argon2's m is total algorithm memory (converted to KiB by the harness), not a
measurement of whole-process RAM. p divides work into lanes; it does not multiply
total m. It does not guarantee that the browser executes concurrent native threads.
Parameter definitions: RFC 9106, Sections 3.1 and 4,
https://www.rfc-editor.org/rfc/rfc9106.html

## Source and measurement date

These are existing measured results, not fabricated curves or a fresh benchmark.
Measurement run: `20261023T211500Z`.
Measured 24 Oct 2026 in Asia/Calcutta (UTC run began 2026-10-23T21:15:00.600460+00:00).
Graphs were generated on 28 October 2026 for this request.

- CPU: 13th Gen Intel Core i5-13450HX, 10 physical / 16 logical cores; about 16 GiB RAM.
- Original implementation: Python 3.13.7, argon2-cffi 25.1.0 / native C.
- Improved implementation: Chrome 155, argon2-browser 1.18.0 / WebAssembly.
- Synthetic password: `BenchmarkMasterPassword!2026`.
- Synthetic salt: 16 fixed bytes, hexadecimal `0102030405060708090a0b0c0d0e0f10`.
- Both use Argon2id v19 and a 32-byte output. The included matching-output vector
  checks native and browser outputs at 64 MiB, t=3, p=1.
- Executions were sequential, not simultaneous app-load or concurrency tests.

The raw CSV, retained summary, environment, configuration and vector were checked
against the original manifest's SHA-256 hashes. Current KDF source/assets match the
retained source snapshot. All summary statistics were recalculated and matched.
See `data/provenance.json` and `VALIDATION.json` for this export's evidence.

## How to explain the results

1. **More memory generally took longer in both implementations.** At 16 and 256 MiB,
   the original mean rose from 41.7 to 365.4 ms;
   the browser mean rose from 104.6 to 2443.1 ms.
   This shows measured KDF cost on this machine, not a numeric security score.
2. **More passes took longer.** From t=1 to t=5 at 64 MiB and p=2, original means
   rose from 40.6 to 131.8 ms and browser means from
   207.6 to 962.4 ms.
3. **Parallelism behaved differently across runtimes.** For p=1,2,4, original means
   were 165.3, 83.9, 56.3 ms. Browser means were
   498.3, 539.6, 620.2 ms, with substantial run variation.
   More lanes did not establish a browser speedup. Threading, compilation, scheduling,
   device load and runtime support affect the observations.

### Short presentation script

"We changed one Argon2 parameter at a time and kept the others fixed. Each point
summarizes thirty measured runs after three warmups. Increasing memory and time
count increased derivation time in these measurements. Parallelism helped the
native implementation on this laptop, while the browser implementation did not
show the same speedup. These graphs measure the KDF implementations, so we do not
attribute their timing gap solely to our architectural improvement. Rootkey's
architectural benefit is preserving a stable generating root during recovery and
using that root to generate website passwords after unlocking."

## Important interpretation limits

- These compare the **actual KDF engines used by the two project versions**,
  with the same synthetic inputs and matched nominal parameters. They are not
  published experimental results from the paper and are not full website-password
  generation or end-to-end login/reset timings. The original real generation input
  is U||D||M||S with textual salt; this controlled KDF experiment uses a shared password
  and binary salt to avoid input differences.
- Current original defaults: m=64 MiB, t=3, p=2. Current Rootkey defaults:
  m=64 MiB, t=3, p=1. **Memory and time sweeps use experimental p=2 in BOTH runtimes**
  for matched comparisons; they are not Rootkey's deployed p=1 configuration.
  The parallelism sweep includes each implementation's current default setting.
- Rootkey runs Argon2 on the master password during unlock. After unlock, per-site
  generation uses the in-memory root with HKDF/HMAC and formatting; that operation
  does not repeat Argon2. Do not label the orange curve "per-site password time".
- Native C and browser WASM are different execution environments; this is not an
  isolated architecture-only comparison and gives no universal speedup factor.
- The same nominal 64 MiB/t=3/p=2 setting was measured independently in each sweep.
  Its mean differs across sweeps because they were collected at different moments.
  Those observations were preserved, not pooled or adjusted to make curves agree.
  `data/repeated_baseline_by_sweep.csv` exposes these differences.
- Lower latency is not proof of weaker or stronger overall security. These are
  local performance observations, not attack success, entropy or GPU measurements.
- No application settings were changed. Changing a real vault's KDF parameters
  requires handling its encrypted wrappers; in the original scheme it changes
  generation inputs and can change website passwords. This pack only plots data.

## Regenerate the graphs

From this extracted folder, with Python installed:

```powershell
python -m pip install numpy pandas matplotlib
python scripts/regenerate_graphs.py
```

This reuses the included data; it does not rerun Argon2. The copied measurement
harness excerpts are for method transparency, not standalone benchmark runners.
