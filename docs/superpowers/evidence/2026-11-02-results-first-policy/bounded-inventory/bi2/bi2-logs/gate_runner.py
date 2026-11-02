import hashlib,json,os,pathlib,subprocess,sys,time
root=pathlib.Path.cwd(); logs=root/'.superpowers/sdd/2026-11-01-paired-training/bi2-logs';label=sys.argv[1]
def manifest():
 paths=sorted(set(root.glob('src/rilo/**/*.py'))|set(root.glob('tests/**/*.py'))|{root/'bootstrap_smoke.py',root/'pyproject.toml'})
 return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
before=manifest();env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
cmd=['.venv/bin/python','-m','unittest',*(sys.argv[2:] or ['tests.test_resource_inventory']),'-v'];start=time.monotonic()
with (logs/(label+'.log')).open('w') as f:p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,env=env)
after=manifest();result=dict(command=cmd,environment={k:env[k] for k in ['PYTHONDONTWRITEBYTECODE','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS']},exit=p.returncode,elapsed_seconds=time.monotonic()-start,stable=before==after,before=before,after=after,digest=hashlib.sha256(json.dumps(after,sort_keys=True,separators=(',',':')).encode()).hexdigest())
(logs/(label+'.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('before','after')}));print((logs/(label+'.log')).read_text()[-9000:])
