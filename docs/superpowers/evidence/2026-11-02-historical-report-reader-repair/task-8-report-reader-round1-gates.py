"""Serial source gates; no actual report/audit or producer operation."""
import hashlib,json,os,re,subprocess,time
from pathlib import Path
from rilo.provenance import canonical,digest
WORK=Path('.superpowers/sdd/2026-11-01-paired-training')
def manifest():
    paths=sorted(set(Path('.').glob('src/rilo/**/*.py'))|set(Path('.').glob('tests/**/*.py'))|{Path('bootstrap_smoke.py'),Path('pyproject.toml')})
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
source=manifest();source_hash=digest(source)
(WORK/'task-8-renderer-source-manifest-round1.json').write_bytes(canonical(source))
env=os.environ|dict(PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
summary=dict(source_hash=source_hash,source_files=len(source),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),gates=[])
commands=[('focused',['-m','unittest','tests.test_trajectory_report_read','-v']),
          ('covering',['-m','unittest','discover','-s','tests','-p','test_traject*.py','-v']),
          ('full',['-m','unittest','discover','-s','tests','-v'])]
for name,args in commands:
    assert manifest()==source,'source changed before '+name
    log=WORK/('task-8-report-reader-round1-'+name+'.log');command=['.venv/bin/python',*args]
    began=time.monotonic()
    with log.open('w') as stream:result=subprocess.run(command,env=env,stdout=stream,stderr=subprocess.STDOUT)
    elapsed=time.monotonic()-began;assert manifest()==source,'source changed during '+name
    matches=re.findall(r'Ran (\d+) tests? in ([\d.]+)s',log.read_text())
    entry=dict(name=name,command=command,environment={k:env[k] for k in ('PYTHONDONTWRITEBYTECODE','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS')},exit=result.returncode,elapsed_seconds=elapsed,test_count=int(matches[-1][0]) if matches else None,source_unchanged=True,log=str(log))
    summary['gates'].append(entry);(WORK/'task-8-report-reader-round1-gates.json').write_bytes(canonical(summary))
    print(json.dumps(entry),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
print('All serial gates passed on '+source_hash,flush=True)
