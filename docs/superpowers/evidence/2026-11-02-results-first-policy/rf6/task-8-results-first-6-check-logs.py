"""Read-only controller proof over completed RF6 raw unittest gates."""
from pathlib import Path
import hashlib,json,re
root=Path(__file__).parent
logs=root/'rf6-logs'
canonical=lambda d:json.dumps(d,sort_keys=True,separators=(',',':')).encode()
flags={'PYTHONDONTWRITEBYTECODE','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS'}
results=[]
for path in sorted(logs.glob('*.json')):
 if not path.name.startswith(('red-','green-')):continue
 d=json.loads(path.read_text())
 assert set(d)=={'command','environment','exit','elapsed_seconds','stable','before','after','digest'},path
 assert d['stable'] is True and d['before']==d['after'],path
 assert set(d['environment'])==flags and set(d['environment'].values())=={'1'},path
 assert d['digest']==hashlib.sha256(canonical(d['after'])).hexdigest(),path
 assert d['command'][:3]==['.venv/bin/python','-m','unittest'] and d['command'][-1]=='-v',path
 raw=path.with_suffix('.log').read_bytes();lines=raw.decode().splitlines()
 if path.name=='green-base.json' and d['exit']==-2:
  assert hashlib.sha256(raw).hexdigest()=='eb2a64fb00c1d7864394c135f34d98e562687b639e653cd230c1a58909d5072c'
  assert d['digest']=='233b96c1a5c31f03ccbc21409cc1e51bbc96caa69719ba22e0fa5dcf26df12f1'
  assert lines[-1]=='KeyboardInterrupt' and sum('for ref in finalization_references([value]):candidate.file(ref)' in line for line in lines)>=3
  assert not any(re.fullmatch(r'Ran \d+ tests? in [\d.]+s',line) for line in lines)
  results.append(dict(meta=path.name,raw=path.with_suffix('.log').name,exit=-2,tests=None,
   individually_passed_lines=sum(bool(re.fullmatch(r'test_\S+ \(.*\) \.\.\. ok',line)) for line in lines),
   source_files=len(d['after']),digest=d['digest'],source_and_tests_stable=True,
   verdict='administratively_interrupted_proven_closure_recursion_NOT_passed',ruling=83,
   wall_seconds=d['elapsed_seconds'],raw_sha256=hashlib.sha256(raw).hexdigest()))
  continue
 if path.name=='green-base-02.json' and d['exit']==-2:
  assert d['digest']=='d957178093ad86e8376521c4306d0b38126c3a6be862ccabd76babf46231e26d'
  assert hashlib.sha256(raw).hexdigest()=='e8f18078a25a599ad1351c602cf8c340beaa75a67ff1127f1afb8ff93bb2b09f'
  assert lines[-1]=='KeyboardInterrupt' and 'run_trajectory_phase' in raw.decode()
  assert not any(re.fullmatch(r'Ran \d+ tests? in [\d.]+s',line) for line in lines)
  results.append(dict(meta=path.name,raw=path.with_suffix('.log').name,exit=-2,tests=None,
   individually_passed_lines=sum(bool(re.fullmatch(r'test_\S+ \(.*\) \.\.\. ok',line)) for line in lines),
   source_files=len(d['after']),digest=d['digest'],source_and_tests_stable=True,
   verdict='administratively_cancelled_known_I2_review_defect_NOT_passed',ruling=83,
   wall_seconds=d['elapsed_seconds'],raw_sha256=hashlib.sha256(raw).hexdigest()))
  continue
 counts=[re.fullmatch(r'Ran (\d+) tests? in ([\d.]+)s',line) for line in lines]
 counts=[x for x in counts if x]
 assert len(counts)==1,path
 count=int(counts[0][1]);passed=[line for line in lines if re.fullmatch(r'test_\S+ \(.*\) \.\.\. ok',line)]
 summary=[line for line in lines if line=='OK' or line.startswith('FAILED (')]
 assert len(summary)==1,path
 if d['exit']==0:
  assert summary==['OK'],(path,summary)
  rss=[]
  # Existing BI3 test emits two declared RSS rows inside one verbose line.
  normalized=[];rss=[];i=0
  while i<len(lines):
   line=lines[i]
   m=re.fullmatch(r'(test_provision_chain_keeps_bounded_typed_children \(tests\.test_trajectory_report_read\.ReportReadScopeTests\.test_provision_chain_keeps_bounded_typed_children\) \.\.\. )BI3_CHAIN_RSS 1 (\{.*\})',line)
   if m:
    assert i+2<len(lines) and lines[i+2]=='ok',(path,line)
    m2=re.fullmatch(r'BI3_CHAIN_RSS 35 (\{.*\})',lines[i+1]);assert m2,(path,lines[i+1])
    pair=[json.loads(m[2]),json.loads(m2[1])]
    for row in pair:
     assert set(row)=={'peak','references','dependencies','inventories','provisions'}
     assert {k:v for k,v in row.items() if k!='peak'}==dict(references=3,dependencies=3,inventories=1,provisions=1)
     assert type(row['peak']) is int and 0<row['peak']<512*1024**2
    assert pair[1]['peak']-pair[0]['peak']<32*1024**2
    rss.extend(pair);normalized.append(m[1]+'ok');i+=3;continue
   normalized.append(line);i+=1
  passed=[line for line in normalized if re.fullmatch(r'test_\S+ \(.*\) \.\.\. ok',line)]
  assert len(passed)==count,(path,count,len(passed))
  allowed=set(passed)|{'','-'*70,counts[0][0],'OK'}
  noise=[line for line in normalized if line not in allowed]
  assert not noise,(path,'unexpected successful test output',noise)

  verdict=('passed_every_verbose_line_only_declared_bi3_rss' if rss else 'passed_every_verbose_line_pristine')
 else:
  assert d['exit']==1 and summary[0].startswith('FAILED ('),(path,summary)
  verdict='failed_retained_not_promoted';rss=[]
 results.append(dict(meta=path.name,raw=path.with_suffix('.log').name,exit=d['exit'],tests=count,
  individually_passed_lines=len(passed),source_files=len(d['after']),digest=d['digest'],
  source_and_tests_stable=True,verdict=verdict,unittest_seconds=float(counts[0][2]),wall_seconds=d['elapsed_seconds'],
  raw_sha256=hashlib.sha256(raw).hexdigest(),declared_bi3_chain_rss=rss))
# R85 independently count every one of141passing parent tests and the sole old assertion.
affected=logs/'green-affected-02.log'
if affected.exists() and affected.with_suffix('.json').exists():
 raw=affected.read_text();lines=raw.splitlines();normalized=[];i=0;rss=[]
 while i<len(lines):
  m=re.fullmatch(r'(test_provision_chain_keeps_bounded_typed_children \(tests\.test_trajectory_report_read\.ReportReadScopeTests\.test_provision_chain_keeps_bounded_typed_children\) \.\.\. )BI3_CHAIN_RSS 1 (\{.*\})',lines[i])
  if m:
   assert i+2<len(lines) and lines[i+2]=='ok'
   m2=re.fullmatch(r'BI3_CHAIN_RSS 35 (\{.*\})',lines[i+1]);assert m2
   pair=[json.loads(m[2]),json.loads(m2[1])]
   for row in pair:
    assert set(row)=={'peak','references','dependencies','inventories','provisions'}
    assert {k:v for k,v in row.items() if k!='peak'}==dict(references=3,dependencies=3,inventories=1,provisions=1)
    assert type(row['peak']) is int and 0<row['peak']<512*1024**2
   assert pair[1]['peak']-pair[0]['peak']<32*1024**2
   rss.extend(pair);normalized.append(m[1]+'ok');i+=3;continue
  normalized.append(lines[i]);i+=1
 passed=[l for l in normalized if re.fullmatch(r'test_\S+ \(.*\) \.\.\. ok',l)]
 failed=[l for l in normalized if re.fullmatch(r'test_\S+ \(.*\) \.\.\. FAIL',l)]
 expected='test_null_authorized_v3_fixture_is_constructible_but_not_production (tests.test_execution_policy.ExecutionPolicyTests.test_null_authorized_v3_fixture_is_constructible_but_not_production) ... FAIL'
 assert len(passed)==141 and len(set(passed))==141 and failed==[expected] and len(rss)==2
 assert 'Ran 142 tests in 294.368s' in normalized and normalized[-1]=='FAILED (failures=1)'
 row=next(r for r in results if r['meta']=='green-affected-02.json')
 assert row['exit']==1 and row['tests']==142 and row['digest']=='d03afefad53c0bcba661ca8448f36b8ca8eefd81673826cccbeba779b5842c12'
 row.update(individually_passed_lines=141,all_141_passlines_verified=True,only_failed_parent_test=expected,declared_bi3_chain_rss=rss,ruling=85)
out=dict(kind='rf6_controller_completed_gate_readback_v1',passed=True,gates=results,
 limitations='Completed gates only; no current source/commit comparison and no full-discovery success inferred.')
(root/'task-8-results-first-6-controller-logs-check.json').write_text(json.dumps(out,indent=2)+'\n')
for row in results:print(row['meta'],row['exit'],row['tests'],row['verdict'],row['digest'])
