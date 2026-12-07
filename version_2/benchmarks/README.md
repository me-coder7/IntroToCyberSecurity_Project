# Executable experimental evaluation

This directory isolates experiments from both production applications. **V1 stays frozen.** Each automated run really executes three notebooks and retains outputs, individual timings and run-specific evidence. Read [EXPERIMENT_METHODOLOGY.md](EXPERIMENT_METHODOLOGY.md) before interpreting the graphs.

## Setup (PowerShell, from ICS_Project)

```powershell
python -m venv version_2/benchmarks/.venv
& .\version_2\benchmarks\.venv\Scripts\Activate.ps1
python -m pip install -r version_2/benchmarks/requirements-benchmarks.txt
cd version_2/frontend
npm ci
cd ../benchmarks
python run_all_benchmarks.py
```

Node 22.12+ and Python 3.11+ are suitable. The actual V2 JavaScript modules need the existing frontend node_modules. No backend, SMS account or physical passkey is needed for compute-only benchmarks. Close other CPU-heavy applications before measuring; do not run browser tests concurrently. Allow several minutes for 30 full sessions at each setting, especially N=20.

For the already provisioned workspace, `python run_all_benchmarks.py` also detects scoped `.deps` directories; nothing needs to be installed system-wide. Source notebooks can be rebuilt with `python scripts/create_notebooks.py`, which creates clean code/Markdown and attaches no synthetic outputs.

## Automated method — one command

From `version_2/benchmarks/`:

```powershell
python run_all_benchmarks.py
```

The runner records environment/config/source hashes, creates a local Jupyter kernel using the current Python, executes notebooks sequentially through nbclient, writes raw CSVs/statistics/300-DPI PNGs, saves output-bearing notebooks, validates files and statistics, then writes a successful manifest. A failure returns a nonzero exit code, retains partial notebooks and marks the manifest failed. No notebook failure is converted to success.

Outputs:

- `executed/<run_id>/01_argon2_parameter_sweep_EXECUTED.ipynb`
- `executed/<run_id>/02_v1_v2_performance_comparison_EXECUTED.ipynb`
- `executed/<run_id>/03_results_summary_EXECUTED.ipynb`
- `raw_results/<run_id>/*.csv`: individual measured AND warm-up timings (`phase` column).
- `processed_results/<run_id>/*.csv`: sample statistics and `presentation_summary.csv`.
- `figures/<run_id>/*.png`: graphs used in notebooks and presentations.
- `raw_results/<run_id>/environment.json`, `benchmark_config.json`, seeded execution plans.
- `executed/<run_id>/RUN_MANIFEST.json`: success/failure, timestamps, machine/software, produced files and SHA-256 hashes.

Latest executed notebooks, statistics, figures, `environment.json` and `RUN_MANIFEST.json` also have stable top-level copies for convenience. The immutable run-specific originals are retained. Raw timing files use exclusive-create mode and are never silently overwritten. `RUN_CONTEXT.json` selects the latest attempted run; consult manifest success before presenting it.

Validate an existing complete run without performing measurements:

```powershell
python run_all_benchmarks.py --validate-only
```

Read [BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md) for the actual executed results and exact evidence links.

## Manual proof method

In VS Code/Jupyter, select the benchmark venv interpreter/kernel (install a Jupyter frontend or VS Code Jupyter extension if needed). The scoped `.deps` directories support automated execution; for a reliably discoverable manual VS Code kernel use the venv setup above. If your Jupyter frontend needs a registered kernel, run `python -m ipykernel install --user --name v2-benchmarks --display-name "V2 benchmarks"` **from that activated venv**, then select it. The automated runner's local kernelspec does not register anything system-wide.

1. Open `notebooks/01_argon2_parameter_sweep.ipynb`.
2. Click **Run All**. This creates a fresh run ID, captures environment and performs the real sweep.
3. Wait until every cell finishes. Tables and images appear as cell outputs.
4. **Save** the notebook (Ctrl+S).
5. Close the notebook and VS Code/Jupyter; reopen the saved `.ipynb`.
6. Verify the measurement tables and graphs remain visible without rerunning cells.
7. Run All and Save Notebook 02; it uses the latest run from Notebook 01 and measures the actual V1/V2 modules.
8. Run All and Save Notebook 03; it loads existing CSVs and regenerates summaries/figures **without rerunning expensive benchmarks**.

Manual saves retain outputs in those files. Automated execution keeps clean `notebooks/` sources and saves separate `executed/` copies. Do not Clear All Outputs on the executed copies. Merely trusting a notebook does not execute it. A complete automatic manifest requires the automated workflow; it is not fabricated for manual work.

## Presentation use

Start with **memory vs latency**, **time cost vs latency** and **complete session work**. Optionally add the operation graph, explicitly separating V2 unlock from post-unlock generation. See `processed_results/presentation_summary.csv` and the “Results Suitable for Presentation” section of Notebook 03. Explain runtime differences; do not present a blanket V2 speedup ratio or arbitrary security percentages.
