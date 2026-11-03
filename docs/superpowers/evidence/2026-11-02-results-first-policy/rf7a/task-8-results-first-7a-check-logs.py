"""Read-only RF7A completed-gate evidence check; never imports project code."""
from pathlib import Path
import hashlib,json,re
root=Path(__file__).parent;logs=root/'rf7a-logs';rows=[]
flags={'PYTHONDONTWRITEBYTECODE','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS'}
for p in sorted(logs.glob('*-meta.json')):
 label=p.name.removesuffix('-meta.json');meta=json.loads(p.read_text())
 before=json.loads((logs/(label+'-before.json')).read_text());after=json.loads((logs/(label+'-after.json')).read_text())
 assert meta['source_tests_stable'] is True and before==after and len(after)==meta['files'],p
 digest=hashlib.sha256(json.dumps(after,sort_keys=True,separators=(',',':')).encode()).hexdigest();assert digest==meta['digest'],p
 assert set(meta['flags'])==flags and set(meta['flags'].values())=={'1'},p
 raw=(logs/(label+'.log')).read_bytes();original_lines=raw.decode().splitlines();lines=[];rss=[];i=0
 while i<len(original_lines):
  line=original_lines[i]
  m=re.fullmatch(r'(test_provision_chain_keeps_bounded_typed_children \(tests\.test_trajectory_report_read\.ReportReadScopeTests\.test_provision_chain_keeps_bounded_typed_children\) \.\.\. )BI3_CHAIN_RSS 1 (\{.*\})',line)
  if m:
   assert i+2<len(original_lines) and original_lines[i+2]=='ok'
   m2=re.fullmatch(r'BI3_CHAIN_RSS 35 (\{.*\})',original_lines[i+1]);assert m2
   pair=[json.loads(m[2]),json.loads(m2[1])]
   for item in pair:
    assert set(item)=={'peak','references','dependencies','inventories','provisions'}
    assert {k:v for k,v in item.items() if k!='peak'}==dict(references=3,dependencies=3,inventories=1,provisions=1)
    assert type(item['peak']) is int and 0<item['peak']<512*1024**2
   assert pair[1]['peak']-pair[0]['peak']<32*1024**2
   rss.extend(pair);lines.append(m[1]+'ok');i+=3;continue
  lines.append(line);i+=1
 counts=[m for line in lines if (m:=re.fullmatch(r'Ran (\d+) tests? in ([\d.]+)s',line))];assert len(counts)==1,p
 count=int(counts[0][1]);passed=[l for l in lines if re.fullmatch(r'test_\S+ \(.*\) \.\.\. ok',l)]
 summary=[l for l in lines if l=='OK' or l.startswith('FAILED (')];assert len(summary)==1,p
 if meta['exit']==0:
  assert summary==['OK'] and len(passed)==count,(p,count,len(passed),summary)
  allowed=set(passed)|{'','-'*70,counts[0][0],'OK'};noise=[l for l in lines if l not in allowed]
  assert not noise,(p,'unexpected successful-gate output',noise)
  verdict=('passed_every_verbose_line_only_declared_bi3_rss' if rss else 'passed_every_verbose_line_pristine')
 else:
  assert meta['exit']==1 and summary[0].startswith('FAILED ('),(p,summary)
  verdict='failed_retained_not_promoted'
 rows.append(dict(label=label,tests=count,exit=meta['exit'],individually_passed_lines=len(passed),source_files=len(after),digest=digest,stable=True,unittest_seconds=float(counts[0][2]),wall_seconds=meta['elapsed_seconds'],verdict=verdict,raw_sha256=hashlib.sha256(raw).hexdigest(),declared_bi3_rss=rss))
# R89/R90 preserve actual passing subgroups from failed broad gates, without relabeling them.
for row in rows:
 if row['label']=='affected-01':
  assert row['tests']==120 and row['exit']==1 and row['individually_passed_lines']==114,row
 if row['label']=='affected-final-migrations':
  assert row['tests']==77 and row['exit']==1 and row['individually_passed_lines']==76,row
  text=(logs/'affected-final-migrations.log').read_text()
  unmodified=[l for l in text.splitlines() if l.startswith('test_') and ('(tests.test_trajectory_analysis.' in l or '(tests.test_trajectory_report_read.' in l) and l.endswith(' ... ok')]
  # One report-read parent is split by its two explicitly validated RSS rows.
  assert len(unmodified)==41 and len(row['declared_bi3_rss'])==2
  row['analysis_and_report_read_all42_pass_verified']=True
(root/'task-8-results-first-7a-controller-logs-check.json').write_text(json.dumps(dict(kind='rf7a_controller_completed_gate_readback_v1',passed=True,gates=rows,limits='Completed raw gates only; no current or committed identity assertion.'),indent=2)+'\n')
for r in rows:print(r['label'],r['tests'],r['exit'],r['verdict'])
