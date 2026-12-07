from __future__ import annotations
import csv, hashlib, importlib.metadata, importlib.util, json, os, platform, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
import psutil
sys.dont_write_bytecode=True

E=Path(__file__).resolve().parents[1]
V2=E.parent
CFG=json.loads((E/'benchmark_config.json').read_text())
V1=Path(os.environ.get('EVALUATION_V1',CFG['v1_path']))
for name in ['notebooks','executed','raw_results','processed_results','figures','tables','runtime']:
    (E/name).mkdir(exist_ok=True)

def load_json(path):return json.loads((E/path).read_text(encoding='utf-8'))
def save_json(path,value):(E/path).write_text(json.dumps(value,indent=2,default=str),encoding='utf-8')
def run_node(script,*args):
    p=subprocess.run(['node',str(E/'scripts'/script),*args],cwd=V2,capture_output=True,text=True,timeout=1800)
    if p.returncode:raise RuntimeError(f'{script}: {p.stdout}\n{p.stderr}')
    print(p.stdout.strip())
    return p

def baseline():
    spec=importlib.util.spec_from_file_location('frozen_v1_generator',V1/'backend/app/services/original_password_generator.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def snapshot(root):
    excluded={'node_modules','.git','.venv','venv','__pycache__','.pytest_cache','dist','evaluation','.local','.agents','.codex'}
    result={}
    for parent,dirs,files in os.walk(root):
        dirs[:]=[d for d in dirs if d not in excluded]
        for name in files:
            p=Path(parent)/name
            if p.suffix in {'.pyc','.tsbuildinfo'}:continue
            result[str(p.relative_to(root)).replace('\\','/')]=hashlib.sha256(p.read_bytes()).hexdigest()
    return result

def capture_environment():
    def command(args,cwd=None):
        p=subprocess.run(args,capture_output=True,text=True,cwd=cwd)
        return p.stdout.strip() if p.returncode==0 else None
    def version(name):
        try:return importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:return None
    cpu=command(['powershell','-NoProfile','-Command','(Get-CimInstance Win32_Processor).Name'])
    env={'captured_utc':datetime.now(timezone.utc).isoformat(),'user_timezone':'Asia/Calcutta','os':platform.platform(),'cpu':cpu or platform.processor() or None,'physical_cores':psutil.cpu_count(logical=False),'logical_cores':psutil.cpu_count(),'ram_bytes':psutil.virtual_memory().total,'python':sys.version,'python_executable':sys.executable,'node':command(['node','--version']),'libraries':{n:version(n) for n in ['argon2-cffi','argon2-cffi-bindings','cryptography','nbclient','nbformat','ipykernel','pandas','numpy','matplotlib','psutil']},'v1_path':str(V1),'v2_path':str(V2),'v1_git_commit':command(['git','rev-parse','HEAD'],V1),'v2_git_commit':command(['git','rev-parse','HEAD'],V2),'node_libraries':{n:json.loads((V2/'node_modules'/n/'package.json').read_text())['version'] for n in ['argon2-browser','otpauth','express','react','vite','@noble/hashes','@scure/base']},'crypto_provider':'Actual Chrome Web Crypto and Node built-in crypto; Python cryptography not required','existing_notebooks_before_evaluation':[]}
    save_json('environment.json',env);return env

def stats(df,groups):
    return df.groupby(groups,dropna=False).latency_ms.agg(count='count',mean_ms='mean',median_ms='median',std_ms='std',min_ms='min',max_ms='max',p95_ms=lambda x:x.quantile(.95)).reset_index()

def clock_ms(fn):
    start=time.perf_counter_ns();result=fn();return (time.perf_counter_ns()-start)/1e6,result

def run_argon2():
    from argon2.low_level import hash_secret_raw,Type
    configs=[('memory',m,3,2) for m in CFG['memory_mib']]+[('time',64,t,2) for t in CFG['time_costs']]+[('parallelism',64,3,p) for p in CFG['parallelism']]
    rows=[];salt=bytes(range(1,17))
    for sweep,m,t,p in configs:
        fn=lambda:hash_secret_raw(CFG['master_password'].encode(),salt,t,m*1024,p,32,Type.ID)
        for _ in range(CFG['warmups']):fn()
        for i in range(CFG['repetitions']):rows.append(dict(sweep=sweep,memory_mib=m,time_cost=t,parallelism=p,engine='V1 native C (argon2-cffi)',run=i+1,latency_ms=clock_ms(fn)[0]))
    run_node('browser_driver.mjs','argon2');browser=load_json('raw_results/browser_argon2.json');rows+=browser['rows']
    actual=hash_secret_raw(CFG['master_password'].encode(),salt,3,65536,1,32,Type.ID).hex()
    assert actual==browser['vector']['hash_hex'],'Native/WASM cross-runtime output mismatch'
    save_json('raw_results/argon2_cross_runtime_vector.json',dict(native_hex=actual,browser=browser['vector'],match=True))
    env=load_json('environment.json');env['browser']=browser['browser'];env['browser_user_agent']=browser['userAgent'];save_json('environment.json',env)
    df=pd.DataFrame(rows);df.to_csv(E/'raw_results/argon2_measurements.csv',index=False)
    summary=stats(df,['engine','sweep','memory_mib','time_cost','parallelism']);summary.to_csv(E/'processed_results/argon2_statistics.csv',index=False)
    return df,summary

def run_performance():
    v1=baseline();salt='00112233445566778899aabbccddeeff';rows=[];sessions=[]
    for length,operation in [(20,'V1 full generation (20 chars)'),(10,'V1 default generation (10 chars)')]:
        fn=lambda:v1.generate_password(CFG['site_username'],CFG['site_domain'],CFG['master_password'],salt,length)
        for _ in range(CFG['warmups']):fn()
        for i in range(CFG['repetitions']):rows.append(dict(version='V1',operation=operation,run=i+1,latency_ms=clock_ms(fn)[0]))
    for n in CFG['session_counts']:
        def fn():
            for j in range(n):v1.generate_password(CFG['site_username'],f'site{j}.example.com',CFG['master_password'],salt,20)
        for _ in range(CFG['warmups']):fn()
        for i in range(CFG['repetitions']):sessions.append(dict(version='V1',password_count=n,run=i+1,latency_ms=clock_ms(fn)[0]))
    run_node('browser_driver.mjs','performance');b=load_json('raw_results/browser_performance.json');rows+=b['rows'];sessions+=b['sessions']
    df=pd.DataFrame(rows);sd=pd.DataFrame(sessions);df.to_csv(E/'raw_results/operation_measurements.csv',index=False);sd.to_csv(E/'raw_results/session_measurements.csv',index=False)
    op=stats(df,['version','operation']);ss=stats(sd,['version','password_count']);op.to_csv(E/'processed_results/operation_statistics.csv',index=False);ss.to_csv(E/'processed_results/session_statistics.csv',index=False);return df,sd,op,ss

def run_guessing():
    v1=baseline();salt='8f731a9bd251c3a7654ecb9881af0253';candidates=[f'BenchmarkPass{i:04d}!' for i in range(1,CFG['candidate_count']+1)]
    assert candidates[CFG['correct_candidate_position']-1]==CFG['attack_master_password']
    (E/'raw_results/synthetic_candidates.txt').write_text('\n'.join(candidates)+'\n')
    known=v1.generate_password(CFG['site_username'],CFG['site_domain'],CFG['attack_master_password'],salt,20)
    assert known==v1.generate_password(CFG['site_username'],CFG['site_domain'],CFG['attack_master_password'],salt,20)
    rows=[];start=time.perf_counter();found=False
    for i,c in enumerate(candidates,1):
        ms,pw=clock_ms(lambda:v1.generate_password(CFG['site_username'],CFG['site_domain'],c,salt,20));elapsed=time.perf_counter()-start;match=pw==known
        rows.append(dict(scenario='V1 records + leaked site password',candidate=i,latency_ms=ms,elapsed_seconds=elapsed,match=match,cumulative_guesses=i,guesses_per_second=i/elapsed))
        if match:found=True;break
        if elapsed>CFG['attack_deadline_seconds_per_scenario']:raise RuntimeError('Bounded V1 attack deadline exceeded')
    assert found and i==CFG['correct_candidate_position']
    run_node('browser_driver.mjs','guessing');b=load_json('raw_results/browser_guessing.json');rows+=b['rows'];df=pd.DataFrame(rows);df.to_csv(E/'raw_results/offline_guessing_measurements.csv',index=False)
    throughput=df.groupby('scenario').agg(guesses=('candidate','max'),elapsed_seconds=('elapsed_seconds','max')).reset_index();throughput['guesses_per_second']=throughput.guesses/throughput.elapsed_seconds;throughput.to_csv(E/'processed_results/offline_guessing_statistics.csv',index=False)
    projected=[{'scenario':r.scenario,'N':n,'projected_seconds':n/r.guesses_per_second,'label':'EXTRAPOLATED FROM MEASURED THROUGHPUT'} for r in throughput.itertuples() for n in [1000,10000,100000]]
    pd.DataFrame(projected).to_csv(E/'processed_results/extrapolated_guess_times.csv',index=False)
    return df,throughput,pd.DataFrame(projected)

def run_security():
    run_node('backend_tests.mjs');run_node('browser_driver.mjs','storage')
    b=load_json('raw_results/browser_storage.json');totp=load_json('raw_results/totp_tests.json');pd.DataFrame(totp['rows']).to_csv(E/'tables/totp_security_tests.csv',index=False);pd.DataFrame(b['checks']).to_csv(E/'raw_results/browser_functional_checks.csv',index=False);pd.DataFrame(b['marker_scan']).to_csv(E/'raw_results/browser_storage_markers.csv',index=False)
    # Run V1's actual Database class in a fresh evaluation-only SQLite file.
    spec=importlib.util.spec_from_file_location('v1_db',V1/'backend/app/database.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    path=E/'runtime'/f'v1-synthetic-{time.time_ns()}.sqlite';d=module.Database(path);d.initialize();u=d.create_user('+910000000001');a=d.create_account(u['id'],CFG['site_username'],CFG['site_domain'],'0123456789abcdef0123456789abcdef',20)
    mp='SYNTHETIC_V1_MP_MARKER_837!';v1=baseline();pw=v1.generate_password(a['website_user_id'],a['domain'],mp,a['salt'],20)
    with d.connection() as con:
        schema=[dict(r) for r in con.execute("SELECT name,sql FROM sqlite_master WHERE type='table'")];users=[dict(r) for r in con.execute('SELECT * FROM users')];accounts=[dict(r) for r in con.execute('SELECT * FROM website_accounts')]
    text=json.dumps(dict(schema=schema,users=users,accounts=accounts));assert mp not in text and pw not in text
    old=v1.generate_password(a['website_user_id'],a['domain'],mp,a['salt'],20);rot=d.replace_account_salt(a['id'],u['id'],'fedcba9876543210fedcba9876543210',20);assert v1.generate_password(rot['website_user_id'],rot['domain'],mp,rot['salt'],20)!=old
    save_json('raw_results/v1_storage.json',dict(database_path=str(path),schema=schema,users=users,accounts=accounts,master_plaintext_found=mp in text,password_plaintext_found=pw in text,salt_rotation_changed_password=True))
    return b,totp
