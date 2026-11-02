import hashlib,json,pathlib,re,subprocess
root=pathlib.Path.cwd();base='db186a190c7782618c0e64320c8ba952af27ff06'
logs=root/'.superpowers/sdd/2026-11-01-paired-training/bi3-logs'
def git(*args):return subprocess.check_output(['git',*args])
def sha(data):return hashlib.sha256(data).hexdigest()
head=git('rev-parse','HEAD').decode().strip()
assert git('rev-parse','HEAD^').decode().strip()==base
paths=sorted(set(root.glob('src/rilo/**/*.py'))|set(root.glob('tests/**/*.py'))|{root/'bootstrap_smoke.py',root/'pyproject.toml'})
mf={str(p.relative_to(root)):sha(p.read_bytes()) for p in paths}
committed={p:sha(git('show',head+':'+p)) for p in mf}
assert len(mf)==90 and mf==committed
full_digest=sha(json.dumps(mf,sort_keys=True,separators=(',',':')).encode())
labels=['fix2-red-01','fix2-red-02','fix2-green-01','fix2-covering'];gates={}
for label in labels:
 d=json.loads((logs/(label+'.json')).read_text());assert d['stable'];raw=(logs/(label+'.log')).read_text()
 count=int(re.search(r'Ran (\d+) tests? in',raw).group(1))
 gates[label]={k:v for k,v in d.items() if k not in ('before','after')};gates[label]['count']=count
 if 'green' in label or 'covering' in label:assert d['exit']==0 and d['after']==mf
 else:assert d['exit']==1
changed=git('diff','--name-only',base,head).decode().splitlines()
assert changed==['src/rilo/reporting.py','src/rilo/trajectory_report_inputs.py','tests/test_trajectory_report_read.py']
assert not git('diff','--cached','--name-only')
unchanged={p:sha(git('show',base+':'+p))==h for p,h in mf.items() if p not in changed}
assert all(unchanged.values())
proof=dict(fix_base=base,commit=head,digest=full_digest,files=len(mf),manifest=mf,
 committed_equals_worktree_equals_final_gates=True,changed_paths=changed,index_empty=True,
 unchanged_since_fix_base=unchanged,rf5_test_and_production_unchanged=True,
 status=git('status','--short').decode())
(logs/'fix2-source-manifest.json').write_text(json.dumps(mf,indent=2)+'\n')
(logs/'fix2-post-commit-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
(logs/'fix2-gate-index.json').write_text(json.dumps(gates,indent=2)+'\n')
report=root/'.superpowers/sdd/2026-11-01-paired-training/bounded-inventory-task-3-report.md'
s=report.read_text();s=re.sub(r'^Status:.*$', 'Status: DONE — FIX ROUND2 implemented and verified; fresh controller scoped review pending. Implementation/evidence status only; actual/source release remains held.',s,count=1,flags=re.M)
section=f'''

## FULL FIX ROUND2 — post-return FIELD and nested adoption rollback

FIX_BASE `{base}`; fix commit `{head}`. True original BI3 BASE remains `1e4d066949d4fafb6a410e733b665bf17d30ac88`. This round addresses the remaining original I1 finding in `bounded-inventory-task-3-open-findings-round2.md` and the same contextual-adoption failure in nested FIELD views. It does not reopen addressed I2 or change the RF5 measured helper.

The retained FIELD reader now returns its validated immutable resource view without installing roots in the caller. Direct FIELD adoption and nested unfinished-view merging share `_adopt_view`: exact resource replay, contextual conflict checks, pending-context adoption, reference retention, bootstrap obligations, and roots are one rollback unit. Existing resource-registration rollback protects scope roots/pins; the enclosing view operation restores only touched closure entries and preserves prior registrations. Snapshot state scales with explicit view members, never provision ancestors. A rejected direct FIELD manifest is removed from the closure's newly retained references so retry cannot skip validation through the prior `seen` shortcut. R77 pre-read protection/fingerprint matching and I2 direct raw-read guards remain unchanged.

Tests use the genuine FIELD fixture with two provision receipts and distinct inventory backings. Eight direct cases span cold/owned readers, with/without a prior valid inventory registration, and post-return context conflict/physical output mutation. Two nested cases adopt a real validated FIELD view and fail at context conflict or late output hash retention. They compare prior references, contexts, pending entries, namespace roots, closure resource maps, and scope resource maps; restore the deliberately damaged fixture/context, then successfully retry in the same caller and run result/barrier checks. The preexisting R77 prebinding/fingerprint test is preserved using the extracted common fixture.

### Frozen gates

All commands ran through `bi3-logs/gate_runner.py` with `.venv/bin/python -m unittest ... -v`, `PYTHONDONTWRITEBYTECODE=1`, and `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=VECLIB_MAXIMUM_THREADS=NUMEXPR_NUM_THREADS=1`. ALL 90 source/test files were frozen through every command exit; each raw JSON contains complete before/after manifests and `stable: true`. Exact command/output pairs follow.

'''
for label,g in gates.items():
 outcome={'fix2-red-01':'Expected RED: 8 failing subcases in the new direct test; existing prebinding test passes.',
 'fix2-red-02':'Expected RED: both nested conflict/hash subcases fail on leaked resource registrations.',
 'fix2-green-01':'PASS: all focused direct/nested rollback and prebinding tests.',
 'fix2-covering':'PASS: full report_read, reporting, trajectory_reporting, historical admission class, full bootstrap, and 26-batch physical-guard integration.'}[label]
 section+=f"- `{label}`: {g['count']} tests, exit {g['exit']}, {g['elapsed_seconds']:.6f}s harness elapsed; {outcome} Source digest `{g['digest']}`. Raw `{label}.log` / `{label}.json`.\n\n```sh\n"+' '.join(g['command'])+'\n```\n\n'
section+=f'''### Current source identity and limits

Complete current/committed static 90-file digest: `{full_digest}` (SHA-256 of sorted compact JSON path→SHA-256 map). `fix2-post-commit-proof.json` confirms all committed bytes equal current bytes and both final GREEN manifests; only the three scoped source/test paths changed from FIX_BASE. All other 87 source/test files, including the entire RF5 test file and production bootstrap implementation, are byte-identical to FIX_BASE. The index is empty; controller docs/evidence remain unstaged. `git diff --check` passed before commit. Gate index: `fix2-gate-index.json`; complete standalone map: `fix2-source-manifest.json`.

No seven-mode RSS, loaded47 prefix, or full discovery rerun was requested for this narrow rollback fix; the affected gate includes existing resource-chain bounded-metadata/RSS and bootstrap memory/physical-guard checks. Existing full discovery625/3fail evidence and FIX1 diagnosis remain intact above. The mandatory final RF7 full release gate and fresh controller scoped fix review remain pending; this implementation report does not authorize actual operations or source release. No unresolved implementation concern was observed in these focused/affected gates.

Complete current static manifest:

```json
'''+json.dumps(mf,indent=2)+'\n```\n'
assert '## FULL FIX ROUND2' not in s
report.write_text(s+section)
with (root/'.superpowers/sdd/2026-11-01-paired-training/bi3-progress.md').open('a') as f:
 f.write(f'\nFIX ROUND2 DONE: {head}; focused 3/3 and covering {gates["fix2-covering"]["count"]}/{gates["fix2-covering"]["count"]}, all frozen/stable; full current90 digest {full_digest}. Full report appended, fresh controller scoped review pending.\n')
print(json.dumps({k:v for k,v in proof.items() if k not in ('manifest','unchanged_since_fix_base','status')},indent=2))
print(json.dumps({k:{x:v[x] for x in ('exit','count','elapsed_seconds','stable','digest')} for k,v in gates.items()},indent=2))
