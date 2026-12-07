"""Validate retained measurements and create shareable Argon2 parameter graphs.

This script plots existing measurements. It does not run new benchmarks or edit apps.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, ScalarFormatter
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
DEFAULT_OUTPUT = (HERE.parents[1] if HERE.parent.name == 'scripts'
                  else HERE.parents[1] / 'argon2_graphs' / 'output')
V1 = 'V1 native C (argon2-cffi)'
V2 = 'V2 browser WASM'
ENGINES = [V1, V2]
LABELS = {V1: 'Original version | Python / native C',
          V2: 'Improved Rootkey | browser / WebAssembly'}
COLORS = {V1: '#1768AC', V2: '#CC6200'}
MARKERS = {V1: 'o', V2: 's'}
SWEEPS = [
    ('memory', 'memory_mib', [16, 32, 64, 128, 256],
     'Memory cost', 'Memory cost, m (MiB)', 'Hold t = 3 and p = 2'),
    ('time', 'time_cost', [1, 2, 3, 4, 5],
     'Time count / passes', 'Time count, t (passes)', 'Hold m = 64 MiB and p = 2'),
    ('parallelism', 'parallelism', [1, 2, 4],
     'Parallelism', 'Parallelism, p (lanes)', 'Hold m = 64 MiB and t = 3'),
]
GROUPS = ['engine', 'sweep', 'memory_mib', 'time_cost', 'parallelism']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def ingest(evaluation: Path, output: Path):
    """Copy only synthetic KDF evidence and small provenance files."""
    data = output / 'data'
    data.mkdir(parents=True, exist_ok=True)
    manifest = read_json(evaluation / 'RUN_MANIFEST.json')
    candidates = [v for v in manifest.values() if isinstance(v, dict)
                  and 'raw_results\\argon2_measurements.csv' in v]
    assert len(candidates) == 1, 'Cannot find evidence hashes in run manifest'
    evidence = candidates[0]
    copied = {}
    for rel, name in [
        ('raw_results/argon2_measurements.csv', 'argon2_measurements.csv'),
        ('processed_results/argon2_statistics.csv', 'retained_argon2_statistics.csv'),
        ('raw_results/argon2_cross_runtime_vector.json', 'cross_runtime_vector.json'),
        ('environment.json', 'environment.json'),
        ('benchmark_config.json', 'benchmark_config.json'),
    ]:
        source = evaluation / rel
        expected = evidence.get(rel.replace('/', '\\'))
        assert expected and sha(source) == expected, f'Evidence hash mismatch: {rel}'
        shutil.copyfile(source, data / name)
        copied[rel] = sha(source)
    snapshots = read_json(evaluation / 'source_snapshot_after.json')
    roots = {'V1': Path(manifest['v1_source_path']), 'V2': Path(manifest['v2_source_path'])}
    source_checks = {}
    for version, rel in [('V1', 'backend/app/services/original_password_generator.py'),
                         ('V2', 'src/crypto.ts'), ('V2', 'public/argon2.wasm')]:
        actual = sha(roots[version] / rel)
        assert actual == snapshots[version][rel], f'Implementation changed: {version}/{rel}'
        source_checks[f'{version}/{rel}'] = actual
    shutil.copyfile(evaluation / 'scripts/eval_common.py', data / 'measurement_harness_native.py')
    shutil.copyfile(evaluation / 'scripts/browser_experiments.js', data / 'measurement_harness_browser.js')
    provenance = {
        'measurement_run_id': manifest['run_id'],
        'measurement_start_utc': manifest['start_time'],
        'measurement_finish_utc': manifest['finish_time'],
        'source_evaluation': str(evaluation),
        'raw_measurements_reused': True,
        'new_benchmarks_executed_for_this_export': False,
        'source_evidence_sha256': copied,
        'current_implementation_matches_retained_snapshot': source_checks,
        'scope': 'Argon2id KDF microbenchmark; identical synthetic password and binary salt across runtimes',
    }
    (data / 'provenance.json').write_text(json.dumps(provenance, indent=2), encoding='utf-8')


def validate(data: Path):
    raw = pd.read_csv(data / 'argon2_measurements.csv')
    assert len(raw) == 780 and set(raw.engine) == set(ENGINES)
    assert raw.latency_ms.notna().all() and np.isfinite(raw.latency_ms).all()
    assert (raw.latency_ms > 0).all()
    assert not raw.duplicated(GROUPS + ['run']).any()
    grouped = raw.groupby(GROUPS, dropna=False).latency_ms
    stats = grouped.agg(count='count', mean_ms='mean', median_ms='median',
                        std_ms='std', min_ms='min', max_ms='max',
                        p95_ms=lambda s: s.quantile(.95)).reset_index()
    assert len(stats) == 26 and (stats['count'] == 30).all()
    for engine in ENGINES:
        for sweep, x, ticks, *_ in SWEEPS:
            sub = raw[(raw.engine == engine) & (raw.sweep == sweep)]
            assert set(sub[x]) == set(ticks)
            for _, group in sub.groupby(x):
                assert set(group.run) == set(range(1, 31))
            if sweep == 'memory':
                assert (sub.time_cost == 3).all() and (sub.parallelism == 2).all()
            elif sweep == 'time':
                assert (sub.memory_mib == 64).all() and (sub.parallelism == 2).all()
            else:
                assert (sub.memory_mib == 64).all() and (sub.time_cost == 3).all()
    retained = pd.read_csv(data / 'retained_argon2_statistics.csv')
    merged = stats.merge(retained, on=GROUPS, suffixes=('', '_retained'), validate='one_to_one')
    assert len(merged) == 26
    for key in ['count', 'mean_ms', 'median_ms', 'std_ms', 'min_ms', 'max_ms', 'p95_ms']:
        assert np.allclose(merged[key], merged[key + '_retained'], rtol=1e-10, atol=1e-7), key
    vector = read_json(data / 'cross_runtime_vector.json')
    assert vector['match'] and vector['native_hex'] == vector['browser']['hash_hex']
    stats.to_csv(data / 'argon2_statistics.csv', index=False)
    return raw, stats


def theme():
    plt.rcParams.update({
        'font.family': 'DejaVu Sans', 'font.size': 11,
        'axes.titlesize': 16, 'axes.titleweight': 'bold',
        'axes.labelsize': 11, 'axes.spines.top': False, 'axes.spines.right': False,
        'axes.edgecolor': '#B2BCC6', 'axes.labelcolor': '#263747',
        'text.color': '#172B3A', 'xtick.color': '#263747', 'ytick.color': '#263747',
        'grid.color': '#DCE3E9', 'grid.alpha': .75, 'grid.linewidth': .8,
        'savefig.facecolor': 'white', 'svg.fonttype': 'none', 'pdf.fonttype': 42,
    })


def plot_axis(ax, stats, spec, engines, labels=False, compact=True):
    sweep, x, ticks, title, xlabel, held = spec
    for engine in engines:
        sub = stats[(stats.engine == engine) & (stats.sweep == sweep)].sort_values(x)
        xx, yy, sd = sub[x].to_numpy(), sub.mean_ms.to_numpy(), sub.std_ms.to_numpy()
        ax.errorbar(xx, yy, yerr=sd, color=COLORS[engine], marker=MARKERS[engine],
                    linestyle='-' if engine == V1 else '--', linewidth=2.3,
                    markersize=7, capsize=4, elinewidth=1.3, label=LABELS[engine], zorder=3)
        if labels:
            for px, py, ps in zip(xx, yy, sd):
                ax.annotate(f'{py:,.0f}', (px, py + ps), xytext=(0, 9),
                            textcoords='offset points', ha='center', fontsize=10,
                            color=COLORS[engine], weight='bold')
    ax.set_title(title, loc='left', pad=35)
    ax.text(0, 1.045, held, transform=ax.transAxes, fontsize=10, color='#536675')
    ax.set_xlabel(xlabel, labelpad=10)
    ax.set_ylabel('Derivation time (ms)', labelpad=9)
    if sweep == 'memory':
        ax.set_xscale('log', base=2)
        ax.xaxis.set_major_formatter(ScalarFormatter())
    ax.set_xticks(ticks)
    ax.set_xlim(ticks[0] / 1.14 if sweep == 'memory' else ticks[0] - .22,
                ticks[-1] * 1.14 if sweep == 'memory' else ticks[-1] + .22)
    upper = max((stats[(stats.engine == e) & (stats.sweep == sweep)].mean_ms
                 + stats[(stats.engine == e) & (stats.sweep == sweep)].std_ms).max()
                for e in engines)
    ax.set_ylim(0, upper * (1.22 if labels else 1.12))
    ax.yaxis.set_major_locator(MaxNLocator(6))
    ax.grid(axis='y', zorder=0)
    ax.tick_params(axis='both', labelsize=10 if compact else 12)
    ax.text(.985, .97, 'Mean +/- 1 SD', transform=ax.transAxes, ha='right', va='top',
            fontsize=9, color='#637482')


def legend(fig, engines, y=.815):
    handles = [Line2D([0], [0], color=COLORS[e], marker=MARKERS[e],
                      linestyle='-' if e == V1 else '--', linewidth=2.3,
                      markersize=7, label=LABELS[e]) for e in engines]
    fig.legend(handles=handles, loc='center', bbox_to_anchor=(.5, y),
               ncol=len(engines), frameon=False, fontsize=12)


def footer(fig, note, page, measured_date):
    fig.text(.055, .155, note, ha='left', va='top', fontsize=11,
             linespacing=1.55, color='#263747')
    fig.text(.055, .055,
             f'Measured {measured_date} IST | i5-13450HX | 3 warmups + 30 observations per point | KDF only',
             fontsize=9, color='#60717E')
    fig.text(.945, .055, f'{page} / 6', ha='right', fontsize=9, color='#60717E')


def dashboard(stats, engines, title, subtitle, note, page, measured_date):
    fig, axes = plt.subplots(1, 3, figsize=(16, 9))
    fig.subplots_adjust(left=.065, right=.965, bottom=.275, top=.715, wspace=.34)
    fig.text(.055, .935, title, fontsize=25, weight='bold', va='top')
    fig.text(.055, .875, subtitle, fontsize=12, color='#536675')
    legend(fig, engines)
    for ax, spec in zip(axes, SWEEPS):
        plot_axis(ax, stats, spec, engines, labels=len(engines) == 1)
    footer(fig, note, page, measured_date)
    return fig


def comparison(stats, spec, note, page, measured_date):
    fig, ax = plt.subplots(figsize=(16, 9))
    fig.subplots_adjust(left=.09, right=.95, bottom=.275, top=.715)
    fig.text(.055, .935, f'Original vs improved: {spec[3].lower()}',
             fontsize=25, weight='bold', va='top')
    fig.text(.055, .875, 'Same synthetic input and nominal Argon2id settings; actual project runtimes.',
             fontsize=12, color='#536675')
    legend(fig, ENGINES)
    plot_axis(ax, stats, spec, ENGINES, compact=False)
    # The page heading supplies the chart title; keep held settings near the plot.
    ax.set_title('', loc='left')
    footer(fig, note, page, measured_date)
    return fig


def write_notes(output, stats, provenance, measured_date):
    lookup = stats.set_index(GROUPS)
    def value(engine, sweep, m, t, p):
        return lookup.loc[(engine, sweep, m, t, p), 'mean_ms']
    baseline_rows = []
    for engine in ENGINES:
        for sweep, *_ in SWEEPS:
            baseline_rows.append({'version': LABELS[engine], 'sweep': sweep,
                                  'm_mib':64,'t':3,'p':2,
                                  'mean_ms':value(engine,sweep,64,3,2)})
    pd.DataFrame(baseline_rows).to_csv(output / 'data/repeated_baseline_by_sweep.csv', index=False)
    native_p = [value(V1,'parallelism',64,3,p) for p in [1,2,4]]
    wasm_p = [value(V2,'parallelism',64,3,p) for p in [1,2,4]]
    notes = f'''# Argon2 parameter graphs - original and improved Rootkey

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
Measurement run: `{provenance['measurement_run_id']}`.
Measured {measured_date} in Asia/Calcutta (UTC run began {provenance['measurement_start_utc']}).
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
   the original mean rose from {value(V1,'memory',16,3,2):.1f} to {value(V1,'memory',256,3,2):.1f} ms;
   the browser mean rose from {value(V2,'memory',16,3,2):.1f} to {value(V2,'memory',256,3,2):.1f} ms.
   This shows measured KDF cost on this machine, not a numeric security score.
2. **More passes took longer.** From t=1 to t=5 at 64 MiB and p=2, original means
   rose from {value(V1,'time',64,1,2):.1f} to {value(V1,'time',64,5,2):.1f} ms and browser means from
   {value(V2,'time',64,1,2):.1f} to {value(V2,'time',64,5,2):.1f} ms.
3. **Parallelism behaved differently across runtimes.** For p=1,2,4, original means
   were {', '.join(f'{v:.1f}' for v in native_p)} ms. Browser means were
   {', '.join(f'{v:.1f}' for v in wasm_p)} ms, with substantial run variation.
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
'''
    (output / 'README.md').write_text(notes, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evaluation', type=Path, help='Import existing evaluation evidence')
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    (output / 'svg').mkdir(exist_ok=True)
    (output / 'scripts').mkdir(exist_ok=True)
    if args.evaluation:
        ingest(args.evaluation.resolve(), output)
    raw, stats = validate(output / 'data')
    provenance = read_json(output / 'data/provenance.json')
    measured_date = datetime.fromisoformat(provenance['measurement_start_utc']).astimezone(
        timezone(timedelta(hours=5, minutes=30))).strftime('%d %b %Y')
    theme()
    figures = [
        ('01_combined_parameter_comparison', dashboard(
            stats, ENGINES, 'Argon2id: original vs improved Rootkey',
            'One parameter changes per panel; compare implementation cost at matched settings.',
            'Memory/time sweeps use p = 2 in both engines. Current Rootkey default is p = 1.\n'
            'Independent y-axis ranges. Different runtimes: the timing gap is not an architecture-only effect.',
            1, measured_date)),
        ('02_original_version_parameters', dashboard(
            stats, [V1], 'Original paper version: parameter sensitivity',
            'Controlled KDF microbenchmark using the native Argon2 implementation from Version 1.',
            'Current original defaults: m = 64 MiB, t = 3, p = 2. Labels show mean milliseconds.\n'
            'Higher memory and pass counts took longer; more lanes reduced mean time on this laptop.',
            2, measured_date)),
        ('03_improved_rootkey_parameters', dashboard(
            stats, [V2], 'Improved Rootkey: parameter sensitivity',
            'Controlled KDF microbenchmark using the browser Argon2 implementation from Rootkey.',
            'Memory/time sweeps use experimental p = 2; current Rootkey default is p = 1.\n'
            'This is master-password KDF time. Post-unlock website generation uses HKDF/HMAC instead.',
            3, measured_date)),
        ('04_memory_comparison', comparison(stats, SWEEPS[0],
            'Memory doubles at each tick. More configured memory increased mean KDF time in both runtimes.\n'
            'Matched experiment uses p = 2; current Rootkey default is p = 1. Memory cost is not process RAM.',
            4, measured_date)),
        ('05_time_count_comparison', comparison(stats, SWEEPS[1],
            'The time count is the number of passes, not a duration in seconds. More passes took longer.\n'
            'Matched experiment uses p = 2; current Rootkey default is p = 1. Measurements are KDF-only.',
            5, measured_date)),
        ('06_parallelism_comparison', comparison(stats, SWEEPS[2],
            'p counts Argon2 lanes; it does not guarantee simultaneous native threads in browser WASM.\n'
            'Original default: p = 2. Rootkey default: p = 1. Browser variability overlaps substantially.',
            6, measured_date)),
    ]
    with PdfPages(output / 'Argon2_Parameter_Graphs.pdf', metadata={
        'Title': 'Argon2 Parameter Sensitivity - Original and Improved Rootkey',
        'Subject': 'Retained measured KDF latency; memory, passes and parallelism sweeps',
        'Author': 'ICS Project Team',
    }) as pdf:
        for name, fig in figures:
            fig.savefig(output / f'{name}.png', dpi=200)
            fig.savefig(output / 'svg' / f'{name}.svg')
            pdf.savefig(fig)
            plt.close(fig)
    write_notes(output, stats, provenance, measured_date)
    packaged_script = output / 'scripts/regenerate_graphs.py'
    if HERE != packaged_script:
        shutil.copyfile(HERE, packaged_script)
    validation = {
        'status': 'PASS', 'raw_observations': len(raw), 'configurations': len(stats),
        'observations_per_configuration': 30, 'summary_statistics_recomputed': 7,
        'retained_summaries_match': True, 'cross_runtime_vector_match': True,
        'figure_count': len(figures), 'pdf_page_count_expected': len(figures),
        'raw_measurements_reused': True, 'new_benchmark_run': False,
        'measurement_date_ist': measured_date,
        'exported_utc': datetime.now(timezone.utc).isoformat(),
        'data_sha256': sha(output / 'data/argon2_measurements.csv'),
    }
    (output / 'VALIDATION.json').write_text(json.dumps(validation, indent=2), encoding='utf-8')
    zip_path = output.parent / 'Argon2_Parameter_Graphs_Share.zip'
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for file in sorted(output.rglob('*')):
            if file.is_file():
                z.write(file, 'Argon2_Parameter_Graphs/' + file.relative_to(output).as_posix())
    with zipfile.ZipFile(zip_path) as z:
        assert z.testzip() is None
    print(json.dumps({**validation, 'output_directory':str(output),
                      'share_zip':str(zip_path)}, indent=2))


if __name__ == '__main__':
    main()
