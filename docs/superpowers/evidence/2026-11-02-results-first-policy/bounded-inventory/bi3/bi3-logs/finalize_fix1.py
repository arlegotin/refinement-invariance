import ast,hashlib,json,re,shlex,subprocess
from pathlib import Path
root=Path.cwd();logs=Path(__file__).resolve().parent;report=logs.parent/'bounded-inventory-task-3-report.md'
fix_base='495d225e3df138b37c5cc65f1348ca9efa662a01'
cover=json.loads((logs/'fix1-covering.json').read_text());prefix=json.loads((logs/'fix1-rf5-prefix-final.json').read_text())
assert cover['exit']==prefix['exit']==0 and cover['stable'] and prefix['stable']
assert cover['before']==cover['after']==prefix['before']==prefix['after']
paths=sorted(set(root.glob('src/rilo/**/*.py'))|set(root.glob('tests/**/*.py'))|{root/'bootstrap_smoke.py',root/'pyproject.toml'})
manifest={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
assert manifest==cover['after'] and len(manifest)==90
digest=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert digest==cover['digest']
def git(*args):return subprocess.check_output(['git',*args])
commit=git('rev-parse','HEAD').decode().strip();parent=git('rev-parse','HEAD^').decode().strip()
assert parent==fix_base
committed={p:hashlib.sha256(git('show',commit+':'+p)).hexdigest() for p in manifest}
assert committed==manifest
changed=git('diff-tree','--no-commit-id','--name-only','-r',commit).decode().splitlines()
expected={'src/rilo/reporting.py','src/rilo/resource_provision.py','src/rilo/trajectory_report_inputs.py','src/rilo/trajectory_report_read.py',
    'tests/test_bootstrap_samples.py','tests/test_environment.py','tests/test_resource_inventory_integration.py','tests/test_trajectory_report_read.py'}
assert set(changed)==expected and not git('diff','--cached','--name-only').strip()
preservation=json.loads((logs/'fix1-static-preservation.json').read_text())
assert preservation['rf5_measured_body_ast_identical'] and preservation['digest']==digest
pin_tree=ast.parse((root/'tests/test_environment.py').read_text());pins={}
for node in pin_tree.body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ('SOURCE_HASHES','ORIGINAL_SOURCE_HASHES') for t in node.targets):
        pins.update(ast.literal_eval(node.value))
for path,sha in pins.items():assert hashlib.sha256((root/path).read_bytes()).hexdigest()==sha
proof=dict(commit=commit,fix_base=fix_base,true_base='1e4d066949d4fafb6a410e733b665bf17d30ac88',
    file_count=90,digest=digest,manifest=manifest,committed_equals_worktree_equals_both_final_gates=True,
    changed_paths=changed,index_empty=True,status=git('status','--short').decode(),preservation=preservation,pinned_sources=pins)
(logs/'fix1-post-commit-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
(logs/'fix1-source-manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
records=[]
for p in sorted(logs.glob('fix1-*.json'),key=lambda p:p.stat().st_mtime_ns):
    data=json.loads(p.read_text())
    if 'command' not in data:continue
    raw=p.with_suffix('.log').read_text();match=re.search(r'Ran (\d+) tests?',raw)
    assert match
    records.append(dict(label=p.stem,tests=int(match[1]),exit=data['exit'],elapsed_seconds=data['elapsed_seconds'],
        stable=data['stable'],digest=data['digest'],command=data['command'],environment=data['environment'],
        log_sha256=hashlib.sha256(p.with_suffix('.log').read_bytes()).hexdigest()))
(logs/'fix1-gate-index.json').write_text(json.dumps(records,indent=2)+'\n')
text=report.read_text().split('\n## FIX ROUND1 final verification and committed identity')[0]
text=text.replace('Status: NEEDS_FIXES; candidate full verification complete; 2 Important static findings remain open.',
    'Status: DONE — FIX ROUND1 implemented and verified; fresh controller scoped review pending.')
text=text.replace('both Important findings are open.','both findings are addressed in FIX ROUND1 below, pending fresh scoped review.')
text=text.replace('No fix is applied while the full gate runs.','The reviewed candidate full gate exited before the fix round began.')
text=text.replace('BI3 changes six source modules and three test modules, including one new test module.',
    'The initial BI3 candidate changed six source modules and three test modules, including one new test module. FIX ROUND1 also changes two existing test modules under Ruling76; the complete BI3 task changes six source and five test modules.')
text=text.replace('## Final verification and committed identity','## Reviewed candidate verification and committed identity')
text=text.replace('The complete committed 90-file source/test manifest equals the final gate before/after maps and current worktree.',
    'At candidate handoff, the complete committed 90-file source/test manifest equaled that candidate gate before/after maps and then-current worktree; the final fix identity is recorded below.')
text=text.replace('Static review identified 2 Important unresolved findings after the passing focused gates:',
    'At candidate handoff, static review had identified 2 Important unresolved findings after the passing focused gates:')
text=text.replace('## FIX ROUND1 — in progress','## FIX ROUND1 — completed implementation')
text=text.replace('I1 source integration and affected coverage remain in progress.',
    'At that intermediate checkpoint, I1 source integration and affected coverage remained in progress; the final results follow.')
text+='\n## FIX ROUND1 final verification and committed identity\n\n'
text+=f'Fix commit **`{commit}`** (`fix: guard ancestor inventory reads and isolate memory checks`), parent/FIX_BASE `{fix_base}`. Exactly eight authorized source/test paths are committed; controller decisions/design/plan edits remain unstaged. The complete current **90-file** source/test digest is **`{digest}`**. Every committed blob equals the worktree and both final frozen gates. The index is empty. [Post-commit proof](bi3-logs/fix1-post-commit-proof.json), [static preservation proof](bi3-logs/fix1-static-preservation.json), and [complete current manifest](bi3-logs/fix1-source-manifest.json) are retained. `git diff --check` passed.\n\n'
text+='**I1:** Ruling77 permits the existing hash-bound protection-only walker at the FIELD pre-read boundary. It streams full child validation while retaining only explicit provision roots and their original complete identity fingerprints; `config=None` grants no closure, admission or cache authority. A bounded membership lookup rejects ancestor backings used as declared input/config metadata before ordinary reads. The actual validated FIELD config must then pass strict provision semantics and match the original fingerprint before temporary ownership is admitted. The active/caller scope receives roots only after the complete FIELD report, including outputs, succeeds. Transactional root adoption preserves prior registrations and rolls back new typed pins/maps on failure. Ordinary legacy metadata follows its existing reads without a new W/16 size ceiling. No per-ancestor identity or byte graph is retained.\n\n'
text+='The genuine FIELD tests pass in both cold and owned routes with two independently prepared provision receipts and distinct backing files. They cover a valid baseline; predecessor backing before its root; a forged run-role pointing to that backing with the valid config elsewhere; a later invalid output preserving preexisting descriptor authority; and byte-identical replacement of a historical measurement between protection and strict binding. The latter requires rejection against the original fingerprint, preventing identity refresh. Every backing path is exercised under the unsized-read trap.\n\n'
text+='**I2:** The common `_raw` boundary now checks ancestor membership before opening a stream for generic reads. Its path-only lookup is rejection-only; typed admission still supplies and checks the exact hash. No growing ancestor map is installed. The real distinct-backing chain rejects `_raw`, `pin`, `read_input`, and `bytes` reentry before an unsized read and leaves the backing out of ordinary dependency/path maps; unrelated ordinary input pinning still works.\n\n'
text+='**Ruling76:** Discovery expectations now pin the authorized live blueprint (`96b0d50dce722439f3c35181e66566bc2f01cb3a0383540a5ed23164e0f5f103`), while the archived original blueprint (`3c2e3141fae888a8255f62331b7a8c08c7800afb2b403b6e6e54471d519d86c1`) and original notebook (`a50d87b15fcaa3a9d4bf7bb49cc18844750fe1f697c461ff5eea3e9510cc8758`) remain separately asserted. Production discovery/provenance is unchanged. RF5 measured-helper AST is exactly identical to the original FIX_BASE test body:128batches/512draws,1MiBworking bound and5MiBRSS-growth bound remain unchanged. Only the parent test launches that measurement in a fresh interpreter; no production bootstrap/oracle code, threshold, or scientific arithmetic changed. The direct sys.intern allocation evidence supports process-history-dependent runtime intern-table resizing; it does not establish arbitrary-process total-memory bounds. Fresh-child results have an explicit controlled runtime baseline.\n\n'
text+='The first I1 focused GREEN attempt (`fix1-green-02`) passed both new regressions but exited1 with15 existing FIELD hash-tamper subtest errors: pre-read recognition raised `ValueError` instead of the historical `IntegrityError`. The source correction restores that integrity classification and preserves `InventoryResourceError` unchanged. The test expectations were not weakened. Focused `fix1-green-03` then passed5tests, and final affected coverage passed111tests. All intermediate logs remain intact.\n\n'
text+=f'**Final affected gate:111/111, exit0, {cover["elapsed_seconds"]:.6f}s, stable. Final loaded discovery-prefix reproduction:47/47, exit0, {prefix["elapsed_seconds"]:.6f}s, stable.** Both use the complete current digest above. The affected command includes full trajectory report-read, full trajectory reporting, full FIELD reporting, historical admission/FIELD closure, environment, full bootstrap tests, and the26-saved-batch owner/sample integration. The final47-test prefix was repeated after the later shared-reader edits to bind the original full-only failure reproduction to this exact final source.\n\n'
text+='All gates/diagnostics use the locked interpreter and `PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`. Source/tests stayed frozen through every subprocess exit. The table records actual child/test exits, including failures, not the gate harness exit.\n\n'
text+='| Fix gate/diagnostic | Tests | Exit | Elapsed seconds | Complete source/test stable | Evidence |\n|---|---:|---:|---:|---|---|\n'
for r in records:
    label=r['label'];text+=f'| {label} | {r["tests"]} | {r["exit"]} | {r["elapsed_seconds"]:.6f} | {str(r["stable"]).lower()} | [log](bi3-logs/{label}.log), [record](bi3-logs/{label}.json) |\n'
text+='\nExact commands and complete source digests:\n\n'
for r in records:text+=f'- `{r["label"]}`: `{shlex.join(r["command"])}`; digest `{r["digest"]}`.\n'
text+='\nFinal-source RF5/chain observations (bytes; raw output retained):\n\n```text\n'
for label in ('fix1-covering','fix1-rf5-prefix-final'):
    for line in (logs/(label+'.log')).read_text().splitlines():
        for marker in ('RF5_MEMORY','BI3_CHAIN_RSS'):
            if marker in line:text+=label+': '+line[line.index(marker):]+'\n'
text+='```\n\nSelf-review checked the full eight-path fix diff, root-only bounded state, unchanged ordinary metadata contracts, exact original-fingerprint matching, failed-registration rollback, cold shortage classification, ancestor raw interception, and the two test-only R76 corrections. Static preservation additionally verifies bootstrap_samples.py, trajectory_oracle.py, environment.py, resource_inventory.py, trajectory_protocol.py and trajectory_evidence.py unchanged from FIX_BASE. Strict initial trajectory provision binding, old flat/v1 behavior, RF5 independent chunk checks, source identities, and scientific math/data remain intact. No RF7 kind/hook or actual execution is introduced.\n\n'
text+='No known unresolved fix-round implementation concern remains; fresh controller scoped review is pending. The old625-test full run remains **failed with3assertions**, not relabeled GREEN. The two source expectations and the reproduced RF5 process-history failure are addressed and verified by the111-test affected gate and47-test prefix under the controller-approved validation plan. The seven-mode RSS gate and full suite were not rerun in fix1; prior candidate measurements retain their exact source identity and finite-size limits. The mandatory final RF7 full release gate and parent acceptance still precede actual results-first execution.\n\n'
text+='## Complete current FIX ROUND1 source/test manifest\n\nAll `src/rilo/**/*.py`, all `tests/**/*.py`, `bootstrap_smoke.py`, and `pyproject.toml`, statically enumerated without scientific discovery. SHA-256 digest of sorted compact JSON: `'+digest+'`. All90 committed blobs were independently hashed after commit; this is the complete set, not merely changed paths.\n\n```json\n'+json.dumps(manifest,indent=2,sort_keys=True)+'\n```\n'
report.write_text(text)
print(json.dumps(dict(commit=commit,digest=digest,files=len(manifest),gates=len(records),report=str(report))))
