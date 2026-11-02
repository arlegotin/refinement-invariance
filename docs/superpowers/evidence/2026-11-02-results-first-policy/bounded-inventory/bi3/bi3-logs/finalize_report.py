"""Assemble retained static gate evidence after the scoped source commit."""
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess

root=Path.cwd();logs=Path(__file__).resolve().parent;report=logs.parent/'bounded-inventory-task-3-report.md'
final=json.loads((logs/'green-full.json').read_text())
assert final['stable'] and final['before']==final['after']
paths=sorted(set(root.glob('src/rilo/**/*.py'))|set(root.glob('tests/**/*.py'))|{root/'bootstrap_smoke.py',root/'pyproject.toml'})
manifest={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
assert manifest==final['after'] and len(manifest)==90
digest=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert digest==final['digest']
def git(*args):return subprocess.check_output(['git',*args])
commit=git('rev-parse','HEAD').decode().strip()
committed={p:hashlib.sha256(git('show',commit+':'+p)).hexdigest() for p in manifest}
assert committed==manifest
changed=git('diff-tree','--no-commit-id','--name-only','-r',commit).decode().splitlines()
assert len(changed)==9 and all(p.startswith(('src/rilo/','tests/')) for p in changed)
assert not git('diff','--cached','--name-only').strip()
proof=dict(commit=commit,true_base='1e4d066949d4fafb6a410e733b665bf17d30ac88',
    parent=git('rev-parse','HEAD^').decode().strip(),source_file_count=len(manifest),digest=digest,
    final_gate='green-full',final_gate_manifest_equals_worktree=True,committed_manifest_equals_worktree=True,
    changed_paths=changed,index_empty=True,status=git('status','--short').decode(),manifest=manifest)
(logs/'post-commit-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
(logs/'source-manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
records=[]
for p in sorted(logs.glob('*.json'),key=lambda p:p.stat().st_mtime_ns):
    value=json.loads(p.read_text())
    if 'command' not in value:continue
    raw=p.with_suffix('.log').read_text();match=re.search(r'Ran (\d+) tests?',raw)
    assert match is not None
    records.append(dict(label=p.stem,tests=int(match[1]),exit=value['exit'],elapsed_seconds=value['elapsed_seconds'],
        stable=value['stable'],digest=value['digest'],command=value['command'],environment=value['environment'],
        log_sha256=hashlib.sha256(p.with_suffix('.log').read_bytes()).hexdigest()))
(logs/'gate-index.json').write_text(json.dumps(records,indent=2)+'\n')
text=report.read_text().split('\n## Final verification and committed identity')[0]
text=text.replace('Status: final verification pending.','Status: NEEDS_FIXES; candidate full verification complete; 2 Important static findings remain open.')
text=text.replace('Status: VERIFICATION_PENDING; source/tests frozen and final full discovery RUNNING.','Status: NEEDS_FIXES; candidate full verification complete; 2 Important static findings remain open.')
text=text.replace('it is absent from the nine staged BI3 paths.','it is absent from the BI3 source commit.')
text=text.replace('Controller documentation remains unstaged.','Controller documentation was committed separately as `049e6aa2dece488a7f06e700c19f4433a519f5a6`; it is absent from the BI3 source commit.')
text+='\n## Final verification and committed identity\n\n'
text+=f'Commit: `{commit}` (`feat: stream resource inventory through report barriers`). Parent is the controller documentation milestone `{proof["parent"]}`; true task BASE is unchanged. The scoped commit contains exactly the nine source/test paths listed in [post-commit-proof.json](bi3-logs/post-commit-proof.json), and its index is empty. The complete committed 90-file source/test manifest equals the final gate before/after maps and current worktree. Canonical manifest digest: `{digest}`. `git diff --check` passed.\n\n'
text+='The pre-final-fix eight-module covering gate passed 165 tests at digest `4d20edfb264491b9bdc3b6c8cf7aa2af81e467de514cd8721f8d9d36abc7e7fe`. Read-only review identified a direct-registration failure path: a provision first pinned as generic bytes, then replaced byte-identically, could leave a new inventory root after its final inode check failed. RED9 reproduced it. The narrow fix restores prior explicit-root registrations and removes only newly installed candidate pins/dependencies. The test also preserves an already valid inventory registration. GREEN7 passed 41 focused/affected tests on the final digest. The controller approved final full discovery as final-source coverage of all eight required modules, avoiding an extra separate repeated covering command.\n\n'
last=next(r for r in records if r['label']=='green-full')
text+=f'Reviewed-candidate full discovery: **{last["tests"]} tests, exit {last["exit"]}, {last["elapsed_seconds"]:.6f} seconds, complete source/test pre/post stability true**. This is the full gate for the reviewed candidate after the direct-registration rollback fix; the later static review findings remain open. Every retained gate below has its own exact command, log, manifest maps, digest, exit, and timing; all show stable complete source/test maps. The `green-*` label records intent, not a fabricated passing result for failed intermediate attempts.\n\n'
text+='Environment for every gate and inherited RSS child: `PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`. All interpreter commands use the locked `.venv/bin/python`. The raw harness returns its own successful completion after recording a failing unittest process; the table below reports the **unittest exit**.\n\n'
text+='| Gate | Tests | Exit | Elapsed seconds | Source/test stable | Evidence |\n|---|---:|---:|---:|---|---|\n'
for r in records:
    label=r['label'];text+=f'| {label} | {r["tests"]} | {r["exit"]} | {r["elapsed_seconds"]:.6f} | {str(r["stable"]).lower()} | [log](bi3-logs/{label}.log), [full record](bi3-logs/{label}.json) |\n'
text+='\nExact child commands (the harness launch prepends `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python .superpowers/sdd/2026-11-01-paired-training/bi3-logs/gate_runner.py LABEL` to the module arguments):\n\n'
for r in records:text+=f'- `{r["label"]}`: `{shlex.join(r["command"])}`; source digest `{r["digest"]}`.\n'
raw=(logs/'green-full.log').read_text();rss={}
for count,mode,encoded in re.findall(r'BI3_RSS (\d+) (\S+) (\{[^\n]+\})',raw):rss[int(count),mode]=json.loads(encoded)
assert len(rss)==14
text+='\n## Reviewed-candidate fresh-process RSS\n\nAll RSS quantities below are bytes from final full discovery; the 512 MiB absolute ceiling is 536,870,912 bytes and the 32 MiB growth ceiling is 33,554,432 bytes. Capacity checks are bounded scalar telemetry of actual guard calls, not retained call records.\n\n| Path | 1,000 entries RSS | 20,000 entries RSS | Growth | Guard calls small / large |\n|---|---:|---:|---:|---:|\n'
for mode in ('prepare','reprovision','cold','field','trajectory','report-cold','report-owned'):
    small=rss[1000,mode];large=rss[20000,mode];growth=large['peak']-small['peak']
    assert max(small['peak'],large['peak'])<=512*2**20 and growth<=32*2**20
    text+=f'| {mode} | {small["peak"]:,} | {large["peak"]:,} | {growth:,} | {small["capacity_checks"]:,} / {large["capacity_checks"]:,} |\n'
chains=[(int(length),json.loads(encoded)) for length,encoded in re.findall(r'BI3_CHAIN_RSS (\d+) (\{[^\n]+\})',raw)]
assert len(chains)==2
text+='\n| Chain length | Fresh-process RSS bytes | Flat refs | Ordinary dependencies | Inventory roots | Provision roots |\n|---:|---:|---:|---:|---:|---:|\n'
for length,value in chains:text+=f'| {length} | {value["peak"]:,} | {value["references"]} | {value["dependencies"]} | {value["inventories"]} | {value["provisions"]} |\n'
text+='\nThe exact same RSS tests passed earlier in GREEN4 and pre-final-fix covering; their complete observations remain in the corresponding raw logs. Candidate-source values above verify this reviewed candidate; they do not resolve the open static findings. The earlier recording-Mock measurements remain preserved solely as failed instrumentation evidence.\n\n'
text+='## Self-review and remaining limits\n\nReviewed the complete six-module source diff and three-module test diff against the named task and R71: exact descriptor and config-bound provision ownership, streamed full-identity fingerprints, prebinding before generic reads, nested propagation, failed-registration rollback, prewrite output aliases, conservative proof nonreuse, and legacy/RF5/R1/R69 preservation. No new source dependency, scientific hash waiver, schema promotion, project/count/runtime cap, actual execution, or future RF7 kind was introduced. BI1 inventory implementation, scientific math/data, RNG/seed maps, precision/confidence/materiality, physical memory/storage admission formulas, append-only identities, and initial-provision binding are unchanged.\n\nNo known unresolved BI3 implementation concern remains after the final gates. The evidence is finite-size synthetic coverage with fixed root count; explicit independent root state can grow with admitted roots, and streaming can take time proportional to history/inventory size and repeat at barriers. The retained BI2 observation that a trajectory constructor acquisition may surface `InventoryResourceError` before the later `TrajectoryResourceStop` catch remains an existing RF7/final-triage item; this task does not relabel historical cold shortages or alter that ownership boundary. Controller scoped review and the existing RF7 integrated release/source freeze still precede actual results-first execution.\n\n'
text+='## Reviewed-candidate complete static source/test manifest\n\nManifest definition: all `src/rilo/**/*.py`, all `tests/**/*.py`, `bootstrap_smoke.py`, and `pyproject.toml`, statically enumerated without scientific discovery. This is the entire committed set, including unchanged files. The digest is SHA-256 of UTF-8 JSON with sorted keys and compact separators `(\",\", \":\")`. The standalone artifact is [source-manifest.json](bi3-logs/source-manifest.json); [post-commit-proof.json](bi3-logs/post-commit-proof.json) independently hashes each committed blob.\n\n```json\n'+json.dumps(manifest,indent=2,sort_keys=True)+'\n```\n'
text=text.replace('No known unresolved BI3 implementation concern remains after the final gates.',
    'Static review identified 2 Important unresolved findings after the passing focused gates: FIELD predecessor backing prebinding and direct pin/raw predecessor interception. The exact findings are retained in bounded-inventory-task-3-review.md and bounded-inventory-task-3-open-findings-round1.md. This commit pins the reviewed candidate for FIX_BASE; BI3 is not complete. The controller must release the original-actor fix round before source/test edits. Full discovery also failed three assertions: two supplied-blueprint hash expectations and the unchanged RF5 audit tracemalloc limit (1,962,649 bytes versus 1,048,576). The blueprint and both failing test modules, plus bootstrap_samples.py, are byte-identical to true BASE; full-failure-baseline-identities.json records their exact hashes. The two blueprint expectations are therefore a preexisting mismatch. The RF5 result is retained for focused triage, not dismissed as a source-independent failure merely because its module is unchanged. All seven BI3 RSS modes passed. No source identity expectation or RF5 bound was weakened.')
report.write_text(text)
print(json.dumps(dict(commit=commit,tests=last['tests'],digest=digest,report=str(report),records=len(records))))
