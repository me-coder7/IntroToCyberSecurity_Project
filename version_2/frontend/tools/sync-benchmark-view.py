"""Publish a safe read-only view of existing measurements. Never executes benchmarks."""
from pathlib import Path
import csv
import hashlib
import json
import shutil

frontend = Path(__file__).resolve().parents[1]
benchmarks = frontend.parent / 'benchmarks'
manifest = json.loads((benchmarks / 'RUN_MANIFEST.json').read_text(encoding='utf-8'))
if manifest.get('success') is not True:
    raise SystemExit('The recorded benchmark run did not succeed.')
for name, digest in manifest['sha256'].items():
    # The manifest includes its output evidence, not just graph filenames.
    path = benchmarks / name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit('Recorded benchmark evidence failed integrity validation.')
counts = {'measured': 0, 'warmup': 0}
for name in manifest['result_files_produced']:
    if name.startswith('raw_results/') and name.endswith('.csv'):
        with (benchmarks / name).open(newline='', encoding='utf-8') as stream:
            for row in csv.DictReader(stream):
                counts[row['phase']] += 1
target = frontend / 'public/research-benchmarks'
target.mkdir(parents=True, exist_ok=True)
figures = []
for name in manifest['figure_files_produced']:
    path = benchmarks / name
    shutil.copyfile(path, target / path.name)
    figures.append(path.name)
summary = dict(run_id=manifest['run_id'], completed=manifest['finish_timestamp'],
               measured=counts['measured'], warmup=counts['warmup'],
               notebooks=len(manifest['notebooks_executed']), figures=figures,
               scope='Recorded compute-only measurements; excludes human, network, biometric and SMS delivery latency.')
data = frontend / 'src/data'
data.mkdir(exist_ok=True)
(data / 'benchmarkSummary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print('Existing benchmark evidence verified; read-only summary and figures published. No benchmarks executed.')
