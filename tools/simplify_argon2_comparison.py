"""Create a compact presentation chart from the retained, verified KDF data."""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, ScalarFormatter
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'argon2_graphs' / 'output'
DATA = OUT / 'data' / 'argon2_statistics.csv'
df = pd.read_csv(DATA)
assert len(df) == 26 and (df['count'] == 30).all()
assert np.isfinite(df[['mean_ms', 'std_ms']]).all().all()

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 12,
    'text.color': '#172B3A', 'axes.labelcolor': '#263747',
    'axes.edgecolor': '#BCC6CE', 'xtick.color': '#334758',
    'ytick.color': '#334758', 'axes.spines.top': False,
    'axes.spines.right': False, 'svg.fonttype': 'none',
    'savefig.facecolor': 'white',
})
engines = [
    ('V1 native C (argon2-cffi)', 'Original', '#1768AC', 'o', '-'),
    ('V2 browser WASM', 'Rootkey', '#CC6200', 's', '--'),
]
specs = [
    ('memory', 'memory_mib', [16, 32, 64, 128, 256], 'Memory cost', 'Memory (MiB)', 't = 3, p = 2'),
    ('time', 'time_cost', [1, 2, 3, 4, 5], 'Time count', 'Passes (t)', 'm = 64 MiB, p = 2'),
    ('parallelism', 'parallelism', [1, 2, 4], 'Parallelism', 'Lanes (p)', 'm = 64 MiB, t = 3'),
]
fig, axes = plt.subplots(1, 3, figsize=(16, 9))
fig.subplots_adjust(left=.065, right=.965, bottom=.18, top=.73, wspace=.33)
fig.text(.065, .945, 'Argon2id: original vs improved Rootkey',
         fontsize=27, weight='bold', va='top')
handles = [Line2D([0], [0], color=color, marker=marker, linestyle=style,
                  lw=2.5, markersize=7, label=label)
           for _, label, color, marker, style in engines]
fig.legend(handles=handles, ncol=2, loc='center', bbox_to_anchor=(.5, .845),
           frameon=False, fontsize=14)
for ax, (sweep, x, ticks, title, xlabel, held) in zip(axes, specs):
    top = 0
    for engine, label, color, marker, style in engines:
        sub = df[(df.engine == engine) & (df.sweep == sweep)].sort_values(x)
        assert sub[x].tolist() == ticks
        ax.errorbar(sub[x], sub.mean_ms, yerr=sub.std_ms, color=color,
                    marker=marker, linestyle=style, lw=2.5, markersize=7,
                    capsize=3, elinewidth=1.2, zorder=3)
        top = max(top, (sub.mean_ms + sub.std_ms).max())
    ax.set_title(title, loc='left', pad=33, fontsize=19, weight='bold')
    ax.text(0, 1.035, held, transform=ax.transAxes, fontsize=11, color='#60717E')
    ax.set_xlabel(xlabel, fontsize=13, labelpad=10)
    ax.set_ylabel('Time (ms)', fontsize=13, labelpad=9)
    if sweep == 'memory':
        ax.set_xscale('log', base=2)
        ax.xaxis.set_major_formatter(ScalarFormatter())
        ax.set_xlim(ticks[0] / 1.14, ticks[-1] * 1.14)
    else:
        ax.set_xlim(ticks[0] - .22, ticks[-1] + .22)
    ax.set_xticks(ticks)
    ax.set_ylim(0, top * 1.12)
    ax.yaxis.set_major_locator(MaxNLocator(5))
    ax.grid(axis='y', color='#DFE6EB', lw=.8, zorder=0)

fig.text(.065, .065,
         'Mean +/- SD, 30 runs. Memory/time tests use p = 2; Rootkey app uses p = 1.',
         fontsize=10.5, color='#60717E')
name = 'Combined_Argon2_Comparison_Simplified'
fig.savefig(OUT / f'{name}.png', dpi=200)
fig.savefig(OUT / 'svg' / f'{name}.svg')
plt.close(fig)
build = ROOT / 'argon2_graphs' / '.build'
build.mkdir(exist_ok=True)
(build / 'simplified-chart-verification.json').write_text(json.dumps({
    'status': 'PASS', 'source_data_sha256': hashlib.sha256(DATA.read_bytes()).hexdigest(),
    'observations_per_point': 30, 'plotted_summary_rows': 26,
    'data_and_error_bars_unchanged': True,
    'outputs': [str(OUT / f'{name}.png'), str(OUT / 'svg' / f'{name}.svg')],
}, indent=2), encoding='utf-8')
print(OUT / f'{name}.png')
