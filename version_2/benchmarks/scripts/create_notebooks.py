"""Build clean executable notebooks. This does not fabricate or attach any outputs."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if (ROOT/'.deps').exists(): sys.path.insert(0,str(ROOT/'.deps'))
import nbformat as nbf

BOOT="""from pathlib import Path
import sys
here = Path.cwd().resolve()
ROOT = next(p for p in [here, *here.parents] if (p / 'benchmark_config.json').is_file())
for p in [ROOT / '.deps', ROOT.parent / 'backend/.deps', ROOT / 'scripts']:
    if p.exists(): sys.path.insert(0, str(p))
import pandas as pd
from IPython.display import display, Image, Markdown
from lab import *
pd.set_option('display.max_columns', 20)
pd.set_option('display.precision', 4)
"""

def md(s): return nbf.v4.new_markdown_cell(s)
def code(s): return nbf.v4.new_code_cell(s)
def write(name,cells):
    nb=nbf.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python','version':'3.13'}})
    target=ROOT/'notebooks'/name; target.parent.mkdir(parents=True,exist_ok=True); nbf.write(nb,target)

LIMITS='''## Limitations
Single machine and sequential measurements. Block order is seeded/randomized, but CPU heating, scheduling, background load and power management are not controlled. Sample SD and p95 describe this run, not all hardware. Configured memory is reported in MiB; process peak RSS is not measured. No attack-throughput/security-percentage claim is made. Increased memory/time generally raises derivation and guessing cost while consuming more legitimate-user resources. V1 remains frozen; sweep settings are isolated from production.
'''

write('01_argon2_parameter_sweep.ipynb',[
md('''# 01 — Argon2 parameter sweep
Research question: how do memory, iterations and lanes affect actual derivation latency?

Paper Baseline: **64 MiB (65536 KiB), t=3, p=2, output=32 bytes**. Memory sweep: 16/32/64/128/256 MiB; time sweep: 1–5; lanes: 1/2/4. Vary one parameter at a time. The paper labels its setting 64 MB; this reproduction specifies the exact binary unit.

Source: `p-6.pdf`, original `version_1/backend/app/services/original_password_generator.py`; Argon2 specification [RFC 9106](https://www.rfc-editor.org/rfc/rfc9106.html). This sweep uses the same native Argon2id library with benchmark-only parameters, without editing V1.
'''),
md('## Experiment setup\nRead the central config; create a new run for manual Run All, or use the run ID supplied by the automated runner. Fixed public synthetic values; no user secrets.'),
code(BOOT+"\nctx = start_sweep()\ndisplay(ctx['config'])\nprint('Run:', ctx['run_id'])\ndisplay(pd.read_json(raw_path(ctx, 'environment.json'), typ='series').drop('source_sha256'))"),
md('## Execute actual measurements\nThree warm-ups and 30 measured derivations per configuration. Seeded randomized configuration blocks; high-resolution monotonic `perf_counter_ns`. Every warm-up and measurement is saved, with a phase column. Statistics exclude warm-ups.'),
code('run_sweep(ctx)'),
md('## Raw result preview\nEach row is an individually timed derivation, with run ID, timestamp, parameters, runtime and library versions.'),
code("raw = {f'argon2_{name}_sweep.csv': pd.read_csv(raw_path(ctx, f'argon2_{name}_sweep.csv')) for name in ['memory', 'time', 'parallelism']}\nfor name, frame in raw.items():\n    print(name, 'rows:', len(frame))\n    display(frame.loc[frame.phase.eq('measured')].head(8))"),
md('## Statistical summary and graphs\nCount, mean, median, sample standard deviation, min, max and p95. Error bars show ±1 sample SD, not confidence intervals. Axes start at zero. Gold identifies Paper Baseline.'),
code("sweep = sweep_analysis(ctx, raw)\ndisplay(sweep)\nfor name in FIGURE_NAMES[:3]:\n    display(Image(filename=str(figure_path(ctx, name))))"),
md('## Interpretation\nThe following observations are calculated after measurement; parallelism is not presumed to improve latency.'),
code("for name, column in [('memory','memory_mb'),('time','time_cost'),('parallelism','parallelism')]:\n    group = sweep.loc[sweep.experiment.eq(name)].sort_values(column)\n    fastest = group.loc[group['mean'].idxmin()]\n    print(f\"{name}: tested means span {group['mean'].min():.3f}–{group['mean'].max():.3f} ms; lowest tested mean at {int(fastest[column])}.\")\nprint('Parameter costs describe a security–performance trade-off, not a security score.')"),md(LIMITS),
md('## Retained evidence\nUse `raw_results/<run_id>/`, `processed_results/<run_id>/`, `figures/<run_id>/`. Save this notebook after manual Run All; the automated runner saves a separate executed copy with these outputs.')])

write('02_v1_v2_performance_comparison.ipynb',[
md('''# 02 — V1 versus V2: separate cryptographic stages
V1 hardens each website-password derivation. V2 hardens the master password at root unlock, then derives passwords from the already-unlocked random root. These are different operations, not an equivalent-operation speedup ratio.

Actual frozen V1 Python module is imported read-only with bytecode disabled. V2 uses the actual frontend `rootKey.js`, `argon2.js`, `siteDerivation.js`, HKDF/AES-GCM and formatter modules in a persistent Node worker. Python/native Argon2 and JS/WASM/WebCrypto differ; this runtime confound is part of the limitation.
'''),
md('## Experiment setup\nRun Notebook 01 first for a new run, or use the automated runner. Baseline parameters and 20-character output policy are fixed in the shared config. No generated passwords are retained.'),
code(BOOT+"\nctx = context()\nprint('Run:', ctx['run_id'])\ndisplay(ctx['config'])\nprint('V1 source:', BASELINE.relative_to(PROJECT))\nprint('V1 SHA-256:', sha(BASELINE))"),
md('''## Execute actual operation and session measurements
- V1 website generation: U||D||M||S → native Argon2id → paper conversion.
- V2 cryptographic unlock: Argon2id → HKDF(MP factor || fixed random test device factor) → AES-GCM decrypt R; no real authenticator interaction is timed.
- V2 after-unlock generation: actual K_site HKDF → HMAC(versioned account identity/revision) → formatter.
- Full sessions: V1 repeats generation N times; V2 performs one unlock plus N derivations. N=1,5,10,20. Entire sessions are timed; totals are not extrapolated from a single average.

Excludes process startup, IPC, root/factor setup, database I/O, human biometric input, WebAuthn ceremonies and SMS/network delivery. Three warm-ups + 30 observations for every block. Node timings use `process.hrtime.bigint` inside the worker.
'''),code('run_comparison(ctx)'),
md('## Raw result preview'),
code("comparison_raw = {name: pd.read_csv(raw_path(ctx, name)) for name in ['v1_v2_operation_latency.csv','session_latency.csv']}\nfor name, frame in comparison_raw.items():\n    print(name, 'individual rows:', len(frame))\n    display(frame.loc[frame.phase.eq('measured')].head(10))"),
md('## Statistical summary and graphs\nMean ± sample SD with median/p95 retained. The operation plot includes a separate linear detail panel so the small post-unlock value remains visible without distorting the main axis.'),
code("operations, sessions = comparison_analysis(ctx, comparison_raw)\ndisplay(operations)\ndisplay(sessions)\nfor name in FIGURE_NAMES[3:]:\n    display(Image(filename=str(figure_path(ctx, name))))"),
md('## Interpretation'),
code("for _, row in operations.iterrows():\n    print(f\"{row.operation}: {row['mean']:.4f} ± {row.std_dev:.4f} ms; median={row['median']:.4f}; p95={row.p95:.4f}.\")\nprint('V1 incurs hardening per site; V2 incurs hardening at unlock. Absolute values also depend on native vs WASM runtimes; no blanket V2 speedup claim.')"),
md(LIMITS+'\nNode does not establish Chrome/Android performance. The policies/conversion algorithms differ. The same nominal Argon2 parameters do not make these operations identical. The fixed high-entropy test factor represents only a crypto input, never evidence that a physical passkey/phone supports PRF.')])

write('03_results_summary.ipynb',[
md('''# 03 — Validated results suitable for presentation
This notebook **loads retained raw CSVs**. It does not rerun Argon2 or expensive session experiments. Run Notebooks 01/02 first, or use the automated runner. All tables and graph pixels derive from individual measured rows.
'''),md('## Experiment setup'),code(BOOT+"\nctx = context()\nprint('Run:', ctx['run_id'])\ndisplay(ctx['config'])"),
md('## Validate raw results and show individual observations\nCheck run IDs, positive finite timings, expected per-setting counts, run numbers and warm-up separation.'),
code("raw = load_raw(ctx)\nfor name, frame in raw.items():\n    print(name, len(frame), 'rows including warm-ups')\n    display(frame.loc[frame.phase.eq('measured')].head(5))"),
md('## Statistical summary\nRecalculate statistics directly from the raw measurements. Presentation CSV includes mean, median, SD and p95 in milliseconds.'),
code("raw, sweep, operations, sessions, presentation = final_analysis(ctx)\ndisplay(sweep)\ndisplay(operations)\ndisplay(sessions)"),
md('## Graphs\nEach displayed graph is also saved as a 300-DPI PNG, with a run-specific immutable path and a latest stable copy.'),
code("for name in FIGURE_NAMES:\n    display(Image(filename=str(figure_path(ctx, name))))"),
md('## Results Suitable for Presentation'),code("display(presentation)\nprint('Saved:', processed_path(ctx, 'presentation_summary.csv').relative_to(ROOT))"),
md('## Interpretation and report\nConclusions are written only after measured data has loaded and validated.'),
code("write_results(ctx, sweep, operations, sessions)\nvalidate_outputs(ctx, require_notebooks=False)\nprint('Raw rows/statistics validated. Report written to BENCHMARK_RESULTS.md.')\nprint('Select memory + time sweeps and the full-session graph. Optional fourth: separate-operation graph with runtime/stage caveats.')\nprint('The random-root architecture is the security contribution. Argon2 parameter measurement is an additional empirical contribution.')"),md(LIMITS),
md('## Execution proof\nThe automated runner saves all three executed notebooks, validates persisted outputs and generated files, then writes `RUN_MANIFEST.json` with timestamps, environment, source hashes, result hashes and success/failure. Hashes identify files; they are not independent attestations. Manual runs retain outputs when you Save, but only the automated runner creates a successful full-run manifest.')])
print('Created 3 substantive clean notebooks; no execution outputs attached.')
