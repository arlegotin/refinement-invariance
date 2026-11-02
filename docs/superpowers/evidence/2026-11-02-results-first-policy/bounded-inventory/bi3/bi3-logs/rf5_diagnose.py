import hashlib,json,os,pathlib,sys,time,tracemalloc,unittest
root=pathlib.Path.cwd();logs=pathlib.Path(__file__).resolve().parent;mode=sys.argv[1]
def manifest():
    paths=sorted(set(root.glob('src/rilo/**/*.py'))|set(root.glob('tests/**/*.py'))|{root/'bootstrap_smoke.py',root/'pyproject.toml'})
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
before=manifest();started=time.monotonic();events=[]
target='tests.test_bootstrap_samples.BootstrapSamplesTests.test_audit_memory_growth_is_bounded_across_many_batches'
def flatten(suite):
    for item in suite:
        if isinstance(item,unittest.TestSuite):yield from flatten(item)
        else:yield item
print('INITIAL_TRACE',tracemalloc.is_tracing(),tracemalloc.get_traced_memory(),os.environ.get('PYTHONTRACEMALLOC'),flush=True)
loader=unittest.TestLoader()
if mode in ('prefix','prefix-intern','prefix-fixed','prefix-final','loaded'):
    loaded=list(flatten(loader.discover('tests',top_level_dir='.')))
    stop=next(i for i,t in enumerate(loaded) if t.id()==target)
    chosen=loaded[:stop+1] if mode.startswith('prefix') else [loaded[stop]]
else:chosen=list(flatten(loader.loadTestsFromName(target)))
print('LOADED_TRACE',tracemalloc.is_tracing(),tracemalloc.get_traced_memory(),'SELECTED',len(chosen),flush=True)
original_start=tracemalloc.start;original_get=tracemalloc.get_traced_memory
def start(*args,**kwargs):
    event=dict(point='before_start',tracing=tracemalloc.is_tracing(),memory=original_get());events.append(event);print('TRACE',json.dumps(event),flush=True)
    return original_start(*args,**kwargs)
def get():
    measured=original_get()
    top=[dict(traceback=str(s.traceback),size=s.size,count=s.count) for s in tracemalloc.take_snapshot().statistics('traceback')[:20]]
    events.append(dict(point='measured_audit',tracing=tracemalloc.is_tracing(),memory=measured,top=top))
    return measured
tracemalloc.start=start;tracemalloc.get_traced_memory=get
original_intern=sys.intern
def intern(value):
    if not tracemalloc.is_tracing():return original_intern(value)
    before=original_get();result=original_intern(value);after=original_get()
    if after[0]-before[0]>100000:
        events.append(dict(point='intern_allocation',length=len(value),value=value[:120],before=before,after=after))
    return result
if mode=='prefix-intern':sys.intern=intern
result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(chosen))
sys.intern=original_intern
tracemalloc.start=original_start;tracemalloc.get_traced_memory=original_get
after=manifest();record=dict(mode=mode,command=[sys.executable,*sys.argv],exit=0 if result.wasSuccessful() else 1,
    tests=result.testsRun,elapsed_seconds=time.monotonic()-started,stable=before==after,before=before,after=after,
    digest=hashlib.sha256(json.dumps(after,sort_keys=True,separators=(',',':')).encode()).hexdigest(),events=events,
    selected=[t.id() for t in chosen],environment={k:os.environ.get(k) for k in ('PYTHONDONTWRITEBYTECODE','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS')})
(logs/('fix1-rf5-'+mode+'.json')).write_text(json.dumps(record,indent=2)+'\n')
print('DIAGNOSTIC',json.dumps({k:v for k,v in record.items() if k not in ('before','after','selected')}),flush=True)
sys.exit(record['exit'])
