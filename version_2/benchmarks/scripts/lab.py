"""Reproducible measurements + analysis. All timings come from actual code execution."""
from __future__ import annotations
import csv
import base64
import hashlib
import importlib.metadata as metadata
import importlib.util
import json
import math
import os
import platform
import random
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import psutil
from argon2.low_level import Type, hash_secret_raw

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]
BASELINE = PROJECT/'version_1/backend/app/services/original_password_generator.py'
RAW_NAMES = ['argon2_memory_sweep.csv','argon2_time_sweep.csv','argon2_parallelism_sweep.csv','v1_v2_operation_latency.csv','session_latency.csv']
FIGURE_NAMES = ['argon2_memory_vs_latency.png','argon2_timecost_vs_latency.png','argon2_parallelism_vs_latency.png','v1_v2_operation_latency.png','session_password_count_vs_total_time.png']
NB_NAMES = ['01_argon2_parameter_sweep','02_v1_v2_performance_comparison','03_results_summary']

def now(): return datetime.now(timezone.utc).isoformat()
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path, value): Path(path).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf8')
def version(name):
    try: return metadata.version(name)
    except metadata.PackageNotFoundError: return None
def command(args):
    try: return subprocess.check_output(args,cwd=PROJECT,text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError): return None

def config():
    c = json.loads((ROOT/'benchmark_config.json').read_text(encoding='utf8'))
    assert c['warmup_runs'] >= 3 and c['measured_runs'] >= 30, 'Reduced run counts require explicit documented methodology changes'
    expected = {'memory_mb':64,'time_cost':3,'parallelism':2,'output_bytes':32}
    assert c['paper_baseline'] == expected
    s = c['synthetic_inputs']
    lengths = {name+'_utf8':len(s[name].encode()) for name in ['username','domain','master_password','account_salt']}
    lengths.update(auth_salt_bytes=len(bytes.fromhex(s['auth_salt_hex'])), password_characters=s['password_length'])
    assert lengths == c['test_input_lengths'], f'Input-length metadata mismatch: {lengths}'
    return c

def environment(c):
    cpu = platform.processor() or None
    if os.name == 'nt':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as k:
                cpu = winreg.QueryValueEx(k,'ProcessorNameString')[0].strip()
        except OSError: pass
    source_files = [BASELINE, *sorted((ROOT.parent/'frontend/src/security').glob('*.js')), *sorted((ROOT/'scripts').glob('*.*')), ROOT/'benchmark_config.json', ROOT/'run_all_benchmarks.py', *sorted((ROOT/'notebooks').glob('*.ipynb'))]
    return {'timestamp_utc':now(),'timezone':'UTC; client local zone Asia/Calcutta','operating_system':platform.platform(),
      'cpu_model':cpu,'logical_cpu_count':psutil.cpu_count(),'physical_cpu_count':psutil.cpu_count(logical=False),
      'ram_bytes':psutil.virtual_memory().total,'python_version':platform.python_version(),'python_executable':sys.executable,
      'node_version':command(['node','--version']), 'browser':None, 'browser_note':'No browser/human/network latency in this compute-only experiment; V2 runs actual JS modules in Node.',
      'libraries':{n:version(n) for n in ['argon2-cffi','argon2-cffi-bindings','cryptography','numpy','pandas','matplotlib','psutil','nbformat','nbclient','ipykernel']},
      'v2_javascript_dependencies':json.loads((ROOT.parent/'frontend/package.json').read_text())['dependencies'],
      'git_commit':command(['git','rev-parse','HEAD']),'git_status':command(['git','status','--short']),
      'benchmark_configuration':c,'source_sha256':{str(p.relative_to(PROJECT)).replace('\\','/'):sha(p) for p in source_files},
      'peak_memory_measurement':None,'peak_memory_note':'Configured Argon2 memory is reported. No sampled RSS is claimed as an accurate peak.',
      'execution_plan':'Seeded randomized configuration/operation blocks, 3 sequential warm-ups then 30 sequential measurements per block. Single benchmark process; no intentional concurrent load.'}

def prepare_run():
    c=config()
    rid=datetime.now(timezone.utc).strftime('run_%Y%m%dT%H%M%S_%fZ')
    for directory in ['raw_results','processed_results','figures','executed']:
        (ROOT/directory/rid).mkdir(parents=True,exist_ok=False)
    ctx={'run_id':rid,'started_at':now(),'config':c}
    dump(ROOT/'RUN_CONTEXT.json',ctx)
    dump(ROOT/'raw_results'/rid/'benchmark_config.json',c)
    env=environment(c); dump(ROOT/'raw_results'/rid/'environment.json',env); dump(ROOT/'environment.json',env)
    return ctx

def context():
    rid=os.getenv('V2_BENCHMARK_RUN_ID')
    if rid:
        c=json.loads((ROOT/'raw_results'/rid/'benchmark_config.json').read_text())
        return {'run_id':rid,'config':c}
    return json.loads((ROOT/'RUN_CONTEXT.json').read_text())

def start_sweep():
    return context() if os.getenv('V2_BENCHMARK_RUN_ID') else prepare_run()

def raw_path(ctx,name): return ROOT/'raw_results'/ctx['run_id']/name
def processed_path(ctx,name): return ROOT/'processed_results'/ctx['run_id']/name
def figure_path(ctx,name): return ROOT/'figures'/ctx['run_id']/name
def publish(path):
    shutil.copy2(path,path.parent.parent/path.name)
    return path
def save_raw(ctx,name,rows):
    path=raw_path(ctx,name)
    with path.open('x',newline='',encoding='utf8') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    return path

def base_row(ctx,experiment,m,t,p):
    b=ctx['config']['paper_baseline']
    return {'run_id':ctx['run_id'],'experiment':experiment,'memory_mb':m,'time_cost':t,'parallelism':p,'output_bytes':32,
      'paper_baseline':m==b['memory_mb'] and t==b['time_cost'] and p==b['parallelism'],
      'python_version':platform.python_version(),'node_version':None,'argon2_library':'argon2-cffi','argon2_library_version':version('argon2-cffi')}

def measure(ctx,fn):
    c=ctx['config']; rows=[]
    for i in range(-c['warmup_runs'],c['measured_runs']):
        timestamp=now(); start=time.perf_counter_ns(); fn(); elapsed=(time.perf_counter_ns()-start)/1e6
        rows.append({'timestamp':timestamp,'duration_ms':elapsed,'run_number':i+c['warmup_runs']+1 if i<0 else i+1,'phase':'warmup' if i<0 else 'measured'})
    return rows

def run_sweep(ctx):
    c=ctx['config']; b=c['paper_baseline']; plan=[]
    for x in c['memory_values']: plan.append(('memory',x,b['time_cost'],b['parallelism']))
    for x in c['time_cost_values']: plan.append(('time',b['memory_mb'],x,b['parallelism']))
    for x in c['parallelism_values']: plan.append(('parallelism',b['memory_mb'],b['time_cost'],x))
    random.Random(c['random_seed']).shuffle(plan)
    dump(raw_path(ctx,'sweep_plan.json'),plan)
    collected={name:[] for name in ['memory','time','parallelism']}
    password=c['synthetic_inputs']['master_password'].encode(); salt=bytes.fromhex(c['synthetic_inputs']['auth_salt_hex'])
    for order,(experiment,m,t,p) in enumerate(plan):
        fn=lambda: hash_secret_raw(password,salt,time_cost=t,memory_cost=m*1024,parallelism=p,hash_len=32,type=Type.ID)
        measurements=measure(ctx,fn)
        collected[experiment].extend({**base_row(ctx,experiment,m,t,p),'block_order':order,'runtime':'CPython / native argon2-cffi','timer':'time.perf_counter_ns',**r} for r in measurements)
        print(f'{experiment}: {m} MiB / t={t} / p={p}: {c["measured_runs"]} actual measurements',flush=True)
    for name,rows in collected.items(): save_raw(ctx,f'argon2_{name}_sweep.csv',rows)

def baseline_module():
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location('frozen_v1_benchmark',BASELINE)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    assert (module.ARGON2_MEMORY_COST_KIB,module.ARGON2_TIME_COST,module.ARGON2_PARALLELISM,module.ARGON2_OUTPUT_LENGTH)==(65536,3,2,32)
    return module

class V2Worker:
    def __init__(self,ctx):
        self.process=subprocess.Popen(['node',str(ROOT/'scripts/v2_worker.mjs'),str(raw_path(ctx,'benchmark_config.json'))],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=ROOT)
        ready=json.loads(self.process.stdout.readline())
        if not ready.get('ready'): raise RuntimeError('V2 worker not ready')
        self.runtime_metadata={'argon2_library':ready['argon2_library'],'argon2_library_version':ready['argon2_library_version'],'node_version':ready['node']}
    def measure(self,ctx,operation,count=1):
        c=ctx['config']; self.process.stdin.write(json.dumps({'operation':operation,'count':count,'warmup_runs':c['warmup_runs'],'measured_runs':c['measured_runs']})+'\n'); self.process.stdin.flush()
        line=self.process.stdout.readline()
        if not line: raise RuntimeError('V2 worker exited unexpectedly; benchmark failed')
        result=json.loads(line)
        if 'error' in result: raise RuntimeError(result['error'])
        return [{**r,**self.runtime_metadata} for r in result['rows']]
    def close(self):
        self.process.stdin.close(); self.process.wait(timeout=30)
        if self.process.returncode: raise RuntimeError('V2 benchmark process failed')

def run_comparison(ctx):
    module=baseline_module(); c=ctx['config']; s=c['synthetic_inputs']; b=c['paper_baseline']
    args=(s['username'],s['domain'],s['master_password'],s['account_salt'],s['password_length'])
    def v1(count=1):
        for i in range(count): module.generate_password(args[0]+str(i),*args[1:])
    worker=V2Worker(ctx)
    rng=random.Random(c['random_seed']+1)
    operations=['v1_generation','v2_unlock','v2_generation']; rng.shuffle(operations)
    plan={'operations':operations}; rows=[]; session_rows=[]
    try:
        for order,operation in enumerate(operations):
            data=measure(ctx,lambda:module.generate_password(*args)) if operation=='v1_generation' else worker.measure(ctx,operation)
            rows.extend({**base_row(ctx,'operation_comparison',64,3,2),'operation':operation,'password_count':1,'block_order':order,
              'runtime':'CPython / native argon2-cffi' if operation.startswith('v1') else 'Node / hash-wasm + WebCrypto',
              'timer':'time.perf_counter_ns' if operation.startswith('v1') else 'process.hrtime.bigint',
              'argon2_in_timed_operation':operation!='v2_generation', **r} for r in data)
            print(f'{operation}: {c["measured_runs"]} actual measurements',flush=True)
        sessions=[(operation,n) for n in c['session_password_counts'] for operation in ['v1_session','v2_session']]; rng.shuffle(sessions)
        plan['sessions']=sessions
        for order,(operation,n) in enumerate(sessions):
            data=measure(ctx,lambda:v1(n)) if operation=='v1_session' else worker.measure(ctx,operation,n)
            session_rows.extend({**base_row(ctx,'session_comparison',64,3,2),'operation':operation,'password_count':n,'block_order':order,
              'runtime':'CPython / native argon2-cffi' if operation.startswith('v1') else 'Node / hash-wasm + WebCrypto',
              'timer':'time.perf_counter_ns' if operation.startswith('v1') else 'process.hrtime.bigint',**r} for r in data)
            print(f'{operation} / {n} passwords: {c["measured_runs"]} actual session measurements',flush=True)
    finally: worker.close()
    dump(raw_path(ctx,'comparison_plan.json'),plan)
    save_raw(ctx,'v1_v2_operation_latency.csv',rows); save_raw(ctx,'session_latency.csv',session_rows)

def load_raw(ctx):
    result={}
    c=ctx['config']
    for name in RAW_NAMES:
        frame=pd.read_csv(raw_path(ctx,name))
        assert frame.run_id.eq(ctx['run_id']).all() and frame.duration_ms.gt(0).all() and np.isfinite(frame.duration_ms).all()
        assert set(frame.phase)=={'warmup','measured'}
        keys=['experiment','memory_mb','time_cost','parallelism']
        if 'operation' in frame: keys+=['operation','password_count']
        for _,block in frame.groupby(keys):
            for phase,n in [('warmup',c['warmup_runs']),('measured',c['measured_runs'])]:
                numbers=block.loc[block.phase.eq(phase),'run_number']
                assert len(numbers)==n and set(numbers)==set(range(1,n+1))
        result[name]=frame
    return result

def stats(frame,keys):
    measured=frame.loc[frame.phase.eq('measured')]
    return measured.groupby(keys,dropna=False).duration_ms.agg(count='count',mean='mean',median='median',std_dev='std',minimum='min',maximum='max',p95=lambda s:s.quantile(.95,interpolation='linear')).reset_index()

def save_table(ctx,name,table):
    path=processed_path(ctx,name); table.to_csv(path,index=False); publish(path)

def setup_plot():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','figure.dpi':120,'savefig.dpi':300,'axes.labelcolor':'#24354a','text.color':'#142a43','axes.edgecolor':'#8e9cab'})

def finish_plot(ctx,name,fig):
    fig.tight_layout(rect=(0,.09,1,.94 if fig._suptitle else 1)); path=figure_path(ctx,name); fig.savefig(path,dpi=300,bbox_inches='tight',facecolor='white'); plt.close(fig); publish(path)
    return path

def sweep_analysis(ctx,raw=None):
    setup_plot(); result=[]
    for name,column,title,xlabel,out in [
      ('memory','memory_mb','Argon2 memory cost and derivation latency','Argon2 memory cost (MiB)','argon2_memory_vs_latency.png'),
      ('time','time_cost','Argon2 time cost and derivation latency','Argon2 time cost (iterations)','argon2_timecost_vs_latency.png'),
      ('parallelism','parallelism','Argon2 parallelism and derivation latency','Argon2 parallelism (lanes)','argon2_parallelism_vs_latency.png')]:
        frame=raw[f'argon2_{name}_sweep.csv'] if raw else pd.read_csv(raw_path(ctx,f'argon2_{name}_sweep.csv'))
        table=stats(frame,['experiment','memory_mb','time_cost','parallelism','paper_baseline']).sort_values(column)
        save_table(ctx,f'argon2_{name}_statistics.csv',table); result.append(table)
        fig,ax=plt.subplots(figsize=(8.4,5.4)); ax.errorbar(table[column],table['mean'],yerr=table.std_dev,fmt='o-',capsize=5,color='#087f8c',label=f'Mean ± sample standard deviation (n={ctx["config"]["measured_runs"]})')
        baseline=table.loc[table.paper_baseline].iloc[0]; ax.scatter([baseline[column]],[baseline['mean']],s=150,color='#c47e13',zorder=5,label='Paper Baseline: 64 MiB / t=3 / p=2')
        ax.set(title=title,xlabel=xlabel,ylabel='Derivation latency (ms)',ylim=(0,None)); ax.set_xticks(table[column]); ax.grid(axis='y',alpha=.2); ax.legend(loc='best',fontsize=9)
        fig.text(.5,.005,'Native argon2-cffi · 32-byte output · synthetic inputs · computation only',ha='center',fontsize=9)
        fig.subplots_adjust(bottom=.17); finish_plot(ctx,out,fig)
    return pd.concat(result,ignore_index=True)

def comparison_analysis(ctx,raw=None):
    setup_plot()
    frame=raw['v1_v2_operation_latency.csv'] if raw else pd.read_csv(raw_path(ctx,'v1_v2_operation_latency.csv'))
    table=stats(frame,['operation','runtime','paper_baseline']).set_index('operation').loc[['v1_generation','v2_unlock','v2_generation']].reset_index()
    save_table(ctx,'v1_v2_operation_statistics.csv',table)
    fig,axes=plt.subplots(1,2,figsize=(11,5.9),gridspec_kw={'width_ratios':[2,1]})
    labels=['V1 website generation\nNative Python Argon2','V2 cryptographic unlock\nJS/WASM Argon2 + WebCrypto','V2 post-unlock generation\nJS WebCrypto + formatter']
    axes[0].bar(range(3),table['mean'],yerr=table.std_dev,capsize=4,color=['#35516c','#087f8c','#7755a0'])
    axes[0].set_xticks(range(3),labels,fontsize=8); axes[0].set(ylabel='Operation latency (ms)',title='Different operations, different stages',ylim=(0,None))
    for i,row in table.iterrows(): axes[0].annotate(f'{row["mean"]:.3f} ms',(i,row['mean']+row.std_dev),xytext=(0,7),textcoords='offset points',ha='center',fontsize=9)
    generation=table.loc[table.operation.eq('v2_generation')].iloc[0]
    axes[1].bar([0],[generation['mean']],yerr=[generation.std_dev],capsize=5,color='#7755a0'); axes[1].set_xticks([0],['V2 after unlock'],fontsize=9); axes[1].set(ylabel='Operation latency (ms)',title='Post-unlock detail\n(separate linear scale)',ylim=(0,None))
    for ax in axes: ax.grid(axis='y',alpha=.2); ax.set_axisbelow(True)
    fig.suptitle('V1 and V2 cryptographic operation latency — mean ± SD',fontsize=14)
    fig.text(.5,.01,f'Paper Baseline: 64 MiB / t=3 / p=2 · n={ctx["config"]["measured_runs"]} · no biometric, SMS, network or IPC timing\nRuntime + algorithm differences confound absolute timings; no blanket speedup claim.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.09,1,.94)); finish_plot(ctx,'v1_v2_operation_latency.png',fig)
    frame=raw['session_latency.csv'] if raw else pd.read_csv(raw_path(ctx,'session_latency.csv'))
    sessions=stats(frame,['operation','password_count','runtime','paper_baseline'])
    save_table(ctx,'session_statistics.csv',sessions)
    fig,ax=plt.subplots(figsize=(9,5.8))
    for operation,label,color in [('v1_session','V1: native Argon2 for each password','#35516c'),('v2_session','V2: one JS/WASM unlock + N site derivations','#087f8c')]:
        group=sessions.loc[sessions.operation.eq(operation)].sort_values('password_count')
        ax.errorbar(group.password_count,group['mean'],yerr=group.std_dev,fmt='o-',capsize=5,label=label,color=color)
    ax.set(title='Measured cryptographic work for a multi-password session',xlabel='Passwords generated in session (count)',ylabel='Total cryptographic processing time (ms)',ylim=(0,None)); ax.set_xticks(ctx['config']['session_password_counts']); ax.legend(fontsize=9); ax.grid(axis='y',alpha=.2)
    fig.text(.5,.01,f'Paper Baseline: 64 MiB / t=3 / p=2 · mean ± SD · {ctx["config"]["measured_runs"]} full sessions per setting\nActual V1 Python / V2 JavaScript runtimes; excludes interaction, storage and network.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.07,1,1)); finish_plot(ctx,'session_password_count_vs_total_time.png',fig)
    return table,sessions

def final_analysis(ctx):
    raw=load_raw(ctx); sweep=sweep_analysis(ctx,raw); operations,sessions=comparison_analysis(ctx,raw)
    presentation=[]
    for _,row in sweep.loc[sweep.paper_baseline].iterrows():
        presentation.append({'Experiment':f'Paper Baseline / {row.experiment} sweep','Paper Baseline Value':'64 MiB / t=3 / p=2','Measured Mean':row['mean'],'Median':row['median'],'Std Dev':row.std_dev,'P95':row.p95,'Observation':'Independent native Argon2 baseline block; ms, n=30'})
    for _,row in operations.iterrows():
        presentation.append({'Experiment':row.operation,'Paper Baseline Value':'64 MiB / t=3 / p=2','Measured Mean':row['mean'],'Median':row['median'],'Std Dev':row.std_dev,'P95':row.p95,'Observation': 'Already-unlocked root; no timed Argon2' if row.operation=='v2_generation' else 'Full generation' if row.operation=='v1_generation' else 'Cryptographic unlock only; excludes human/transport'})
    for _,row in sessions.iterrows():
        presentation.append({'Experiment':f'{row.operation} / N={row.password_count}','Paper Baseline Value':'64 MiB / t=3 / p=2','Measured Mean':row['mean'],'Median':row['median'],'Std Dev':row.std_dev,'P95':row.p95,'Observation':'Actually timed complete session; ms, n=30'})
    summary=pd.DataFrame(presentation); save_table(ctx,'presentation_summary.csv',summary)
    return raw,sweep,operations,sessions,summary

def write_results(ctx,sweep,operations,sessions):
    rid=ctx['run_id']; env=json.loads(raw_path(ctx,'environment.json').read_text())
    lines=['# Executed experimental results',f'Run `{rid}`. All numbers below were computed from actual raw measurements.',
      f'Machine: {env["cpu_model"]}; {env["logical_cpu_count"]} logical CPUs; {env["ram_bytes"]/2**30:.1f} GiB RAM; {env["operating_system"]}.',
      f'{ctx["config"]["warmup_runs"]} warm-ups excluded from statistics; {ctx["config"]["measured_runs"]} measured runs per setting. Values are milliseconds. SD uses n−1; p95 uses linear interpolation. Timings are workload observations, not security percentages.',
      '## Argon2 parameter sweeps', '| Sweep | Setting (MiB/t/p) | Mean ± SD (ms) | Median | P95 |', '|---|---|---|---|---|']
    for _,r in sweep.iterrows():
        lines.append(f'| {r.experiment}{" — Paper Baseline" if r.paper_baseline else ""} | {int(r.memory_mb)}/{int(r.time_cost)}/{int(r.parallelism)} | {r["mean"]:.3f} ± {r.std_dev:.3f} | {r["median"]:.3f} | {r.p95:.3f} |')
    lines+=['','Each sweep holds the other two parameters fixed. Higher configured memory/time generally increases the work of legitimate derivation and guessing, with additional user latency/resource costs. This run is not an attack benchmark.']
    for name,col in [('memory','memory_mb'),('time','time_cost'),('parallelism','parallelism')]:
        g=sweep.loc[sweep.experiment.eq(name)].sort_values(col); low,high=g.iloc[0],g.iloc[-1]
        best=g.loc[g['mean'].idxmin()]
        lines.append(f'- {name}: measured mean at {int(low[col])} = {low["mean"]:.3f} ms; at {int(high[col])} = {high["mean"]:.3f} ms. Lowest tested mean: {int(best[col])} ({best["mean"]:.3f} ms). This does not prove a universal optimum.')
    lines+=['','Evidence: '+', '.join(f'[{n}](raw_results/{rid}/{n})' for n in RAW_NAMES[:3])+'.',
      f'Notebook: [01 executed](executed/{rid}/01_argon2_parameter_sweep_EXECUTED.ipynb).',
      'Figures: '+', '.join(f'[{n}](figures/{rid}/{n})' for n in FIGURE_NAMES[:3])+'.',
      '## Actual implementation operations','| Operation | Mean ± SD (ms) | Median | P95 |','|---|---|---|---|']
    for _,r in operations.iterrows(): lines.append(f'| {r.operation} | {r["mean"]:.4f} ± {r.std_dev:.4f} | {r["median"]:.4f} | {r.p95:.4f} |')
    lines+=['','V1 calls the actual frozen Python `generate_password` (concatenation, native Argon2id, paper conversion). V2 calls the actual frontend JS modules in Node: unlock includes hash-wasm Argon2id, HKDF and AES-GCM decryption; post-unlock generation includes HKDF K_site, HMAC and the policy formatter. Root/factor setup, process startup, IPC, database I/O, WebAuthn prompts, SMS delivery and human input are excluded.',
      '**Fairness:** both the stage of computation and the native-Python versus JS/WASM runtime differ. These are operational measurements of this implementation, not an equivalent-operation speedup ratio. V1 hardens every generated password; V2 hardens at unlock then derives from the unlocked random root.',
      f'Evidence: [operation CSV](raw_results/{rid}/v1_v2_operation_latency.csv), [02 executed](executed/{rid}/02_v1_v2_performance_comparison_EXECUTED.ipynb), [operation figure](figures/{rid}/v1_v2_operation_latency.png).',
      '## Complete multi-password sessions','| Operation | Passwords | Mean ± SD (ms) | P95 |','|---|---|---|---|']
    for _,r in sessions.iterrows(): lines.append(f'| {r.operation} | {int(r.password_count)} | {r["mean"]:.3f} ± {r.std_dev:.3f} | {r.p95:.3f} |')
    lines += ['',f'Evidence: [session CSV](raw_results/{rid}/session_latency.csv), [session figure](figures/{rid}/session_password_count_vs_total_time.png).',
      '## Presentation graph selection',
      'Use the memory sweep, time-cost sweep and complete-session graph to explain the measured cost trade-off and amortized architecture. Add the operation graph only with its two-stage V2 explanation and runtime caveat. Parallelism is a useful backup slide: measured performance depends on hardware and runtime.',
      '## Limits', 'Single Windows machine, sequential blocks with seeded block-order randomization, background activity/CPU scheduling/power/temperature not controlled. No accurate peak-RSS measurement, GPU guessing study, concurrency/load test, human/passkey/SMS latency or physical-phone PRF validation. Configured Argon2 memory is not a measured process-memory peak. Browser performance can differ from Node. Source hashes, environment and execution plans identify this run; hashes alone are not independent proof of execution.',
      f'Final tables: [presentation_summary.csv](processed_results/{rid}/presentation_summary.csv). Summary notebook: [03 executed](executed/{rid}/03_results_summary_EXECUTED.ipynb). Manifest: [RUN_MANIFEST.json](executed/{rid}/RUN_MANIFEST.json).']
    text='\n'.join(lines)+'\n'
    (ROOT/'BENCHMARK_RESULTS.md').write_text(text,encoding='utf8')
    archived=text
    for folder in ['raw_results','figures','executed','processed_results']:
        archived=archived.replace(f']({folder}/',f'](../../{folder}/')
    (ROOT/'processed_results'/rid/'BENCHMARK_RESULTS.md').write_text(archived,encoding='utf8')

def validate_outputs(ctx,require_notebooks=True):
    raw=load_raw(ctx)
    files=[raw_path(ctx,n) for n in RAW_NAMES]+[figure_path(ctx,n) for n in FIGURE_NAMES]
    files += [processed_path(ctx,n) for n in ['argon2_memory_statistics.csv','argon2_time_statistics.csv','argon2_parallelism_statistics.csv','v1_v2_operation_statistics.csv','session_statistics.csv','presentation_summary.csv']]
    for p in files: assert p.is_file() and p.stat().st_size>0, str(p)
    # Check every saved statistic against the retained individual measurements.
    for raw_name,out_name,keys in [
      ('argon2_memory_sweep.csv','argon2_memory_statistics.csv',['experiment','memory_mb','time_cost','parallelism','paper_baseline']),
      ('argon2_time_sweep.csv','argon2_time_statistics.csv',['experiment','memory_mb','time_cost','parallelism','paper_baseline']),
      ('argon2_parallelism_sweep.csv','argon2_parallelism_statistics.csv',['experiment','memory_mb','time_cost','parallelism','paper_baseline']),
      ('v1_v2_operation_latency.csv','v1_v2_operation_statistics.csv',['operation','runtime','paper_baseline']),
      ('session_latency.csv','session_statistics.csv',['operation','password_count','runtime','paper_baseline'])]:
        actual=stats(raw[raw_name],keys).sort_values(keys).reset_index(drop=True)
        saved=pd.read_csv(processed_path(ctx,out_name)).sort_values(keys).reset_index(drop=True)
        pd.testing.assert_frame_equal(actual,saved,check_exact=False,rtol=1e-10,atol=1e-10)
    if require_notebooks:
        import nbformat
        expected_figures={sha(figure_path(ctx,n)) for n in FIGURE_NAMES}
        for name in NB_NAMES:
            p=ROOT/'executed'/ctx['run_id']/(name+'_EXECUTED.ipynb'); nb=nbformat.read(p,as_version=4)
            cells=[c for c in nb.cells if c.cell_type=='code']
            assert cells and all(c.execution_count is not None for c in cells)
            assert not any(o.output_type=='error' for c in cells for o in c.get('outputs',[]))
            assert any(o.get('data',{}).get('image/png') for c in cells for o in c.get('outputs',[])), 'Notebook lacks stored graph output'
            images=[o.get('data',{}).get('image/png') for c in cells for o in c.get('outputs',[]) if o.get('data',{}).get('image/png')]
            assert len(images)=={'01_argon2_parameter_sweep':3,'02_v1_v2_performance_comparison':2,'03_results_summary':5}[name]
            assert all(hashlib.sha256(base64.b64decode(value)).hexdigest() in expected_figures for value in images), 'Stored notebook graph differs from exported PNG'
            files.append(p)
    return files
