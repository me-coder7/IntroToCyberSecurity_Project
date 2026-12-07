"""Execute genuine notebooks, retain outputs and validate run-specific evidence."""
import os
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
for path in [ROOT/'.deps',ROOT.parent/'backend/.deps',ROOT/'scripts']:
    if path.exists(): sys.path.insert(0,str(path))
os.environ['PYTHONDONTWRITEBYTECODE']='1'
sys.dont_write_bytecode=True
import argparse
import json
import shutil
import traceback
import nbformat
from nbclient import NotebookClient
from lab import prepare_run, context, validate_outputs, dump, now, sha, raw_path, NB_NAMES


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validate-only',action='store_true',help='Validate retained outputs without rerunning any benchmark')
    args=parser.parse_args()
    if args.validate_only:
        ctx=context(); files=validate_outputs(ctx)
        manifest=json.loads((ROOT/'executed'/ctx['run_id']/'RUN_MANIFEST.json').read_text())
        assert manifest['success'] is True
        for name,digest in manifest['sha256'].items(): assert sha(ROOT/name)==digest, name
        print(f'VALIDATED {ctx["run_id"]}: {len(files)} required output files; all manifest hashes match.')
        return 0
    ctx=prepare_run(); rid=ctx['run_id']; destination=ROOT/'executed'/rid
    manifest={'run_id':rid,'start_timestamp':ctx['started_at'],'finish_timestamp':None,'success':False,'status':'running',
      'benchmark_config':ctx['config'],'notebooks_executed':[],'result_files_produced':[],'figure_files_produced':[]}
    def save_manifest():
        dump(destination/'RUN_MANIFEST.json',manifest); dump(ROOT/'RUN_MANIFEST.json',manifest)
    save_manifest()
    # Local kernelspec: no system-wide Jupyter registration or changed Python installation.
    kernel_dir=ROOT/'.jupyter/kernels/v2-benchmarks'; kernel_dir.mkdir(parents=True,exist_ok=True)
    paths=[str(p) for p in [ROOT/'.deps',ROOT.parent/'backend/.deps'] if p.exists()]
    pythonpath=os.pathsep.join(paths+[os.environ.get('PYTHONPATH','')])
    dump(kernel_dir/'kernel.json',{'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],'display_name':'V2 reproducible benchmarks','language':'python','env':{'PYTHONPATH':pythonpath,'PYTHONDONTWRITEBYTECODE':'1'}})
    os.environ['JUPYTER_PATH']=str(ROOT/'.jupyter')+os.pathsep+os.environ.get('JUPYTER_PATH','')
    os.environ['V2_BENCHMARK_RUN_ID']=rid
    os.environ['PYTHONPATH']=pythonpath
    try:
        for name in NB_NAMES:
            print(f'EXECUTING {name}.ipynb [{rid}]',flush=True)
            notebook=nbformat.read(ROOT/'notebooks'/(name+'.ipynb'),as_version=4)
            output=destination/(name+'_EXECUTED.ipynb')
            try:
                NotebookClient(notebook,timeout=1800,kernel_name='v2-benchmarks',resources={'metadata':{'path':str(ROOT)}}).execute()
            finally:
                # A failed notebook is saved too, with its actual error, never promoted as success.
                nbformat.write(notebook,output)
            manifest['notebooks_executed'].append(str(output.relative_to(ROOT)).replace('\\','/'))
            save_manifest()
            print(f'SAVED {output.name} with genuine execution counters/outputs',flush=True)
        files=validate_outputs(ctx)
        env=json.loads(raw_path(ctx,'environment.json').read_text())
        for relative,digest in env['source_sha256'].items():
            assert sha(ROOT.parents[1]/relative)==digest, 'Measured source changed during execution: '+relative
        manifest.update(success=True,status='complete',finish_timestamp=now(),environment=env,git_commit=env['git_commit'],
          result_files_produced=[str(p.relative_to(ROOT)).replace('\\','/') for p in files if p.suffix=='.csv'],
          figure_files_produced=[str(p.relative_to(ROOT)).replace('\\','/') for p in files if p.suffix=='.png'])
        hashed=[*files,raw_path(ctx,'environment.json'),raw_path(ctx,'benchmark_config.json'),raw_path(ctx,'sweep_plan.json'),raw_path(ctx,'comparison_plan.json'),ROOT/'processed_results'/rid/'BENCHMARK_RESULTS.md']
        manifest['sha256']={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in hashed}
        for name in NB_NAMES:
            filename=name+'_EXECUTED.ipynb'; shutil.copy2(destination/filename,ROOT/'executed'/filename)
        save_manifest()
        print(f'SUCCESS {rid}: 3 executed notebooks, 5 raw CSVs, 6 statistics/summary CSVs, 5 PNG figures. All outputs validated.',flush=True)
        return 0
    except Exception as exc:
        manifest.update(success=False,status='failed',finish_timestamp=now(),error=f'{type(exc).__name__}: {exc}')
        save_manifest(); traceback.print_exc()
        print(f'FAILED {rid}: partial evidence retained; no success claim.',flush=True)
        return 1
    finally:
        os.environ.pop('V2_BENCHMARK_RUN_ID',None)


if __name__=='__main__': raise SystemExit(main())
