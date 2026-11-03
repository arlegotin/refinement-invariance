from pathlib import Path
import hashlib,json,subprocess
root=Path(__file__).parent;logs=root/'rf6-logs'
base='22142a546d43095bd1f94a422361e8c9bab8ce49'
assert subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()==base
record=json.loads((logs/'candidate-source-manifest.json').read_text())
assert set(record)=={'digest','count','files'} and record['count']==92
mf=record['files'];assert len(mf)==92
canonical=lambda d:json.dumps(d,sort_keys=True,separators=(',',':')).encode()
assert record['digest']==hashlib.sha256(canonical(mf)).hexdigest()=='233b96c1a5c31f03ccbc21409cc1e51bbc96caa69719ba22e0fa5dcf26df12f1'
flat=logs/'controller-candidate-source-manifest-flat.json';flat.write_text(json.dumps(mf,indent=2)+'\n')
report=(root/'task-8-results-first-6-report.md').read_text()
assert json.loads(report.split('```json\n',1)[1].split('\n```',1)[0])==mf
for name,h in mf.items():
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h,name
 assert hashlib.sha256(subprocess.check_output(['git','show',':'+name])).hexdigest()==h,name
patch=subprocess.check_output(['git','diff','--cached',base])
assert patch==(logs/'candidate-source.patch').read_bytes()
assert hashlib.sha256(patch).hexdigest()=='dc2283cd7069fe8706b129cd557ca0ce0657d3b16ed1882fe6ade1faabcb5b2d'
files=subprocess.check_output(['git','diff','--cached','--name-only',base]).decode().splitlines();assert len(files)==14
assert all(n.startswith(('src/rilo/','tests/')) for n in files)
expected="""    # Import locally to keep manifests/data types independent of runtime config.
    from .trajectory_config import validate_trajectory_config
    config = validate_trajectory_config(config)
    for key in ('run_id','replication_id','stage'):
        if config[key] != seed_spec[key]:
            raise ValueError(f'seed/config {key} mismatch')
    if config['schema_version']==2 and config['stage']=='pilot':
        from .trajectory_planning import _pilot_membership
        _pilot_membership(config,seed_spec['suite_id'])
    elif seed_spec['suite_id'] not in config['suite_ids']:
        raise ValueError('seed identity is outside the admitted task set')
    if seed_spec['stratum_id'] not in config['stratum_ids']:
        raise ValueError('seed identity is outside the admitted task set')
    rng, words = trajectory_rng(seed_spec)
""".encode()
actual=Path('src/rilo/trajectory_tasks.py').read_bytes().split(b'def _draw(config, seed_spec) -> RegressionCase:\n',1)[1].split(b"    stratum = trajectory_population_manifest()['strata'][seed_spec['stratum_id']]\n",1)[0]
assert actual==expected
(root/'task-8-results-first-6-approved-draw-prefix.txt').write_bytes(expected)
result=subprocess.run(['python3',str(root/'task-8-results-first-source-history-check.py'),'',str(flat)],capture_output=True,text=True)
assert result.returncode==0,(result.stdout,result.stderr)
(logs/'controller-staged-source-history-check.json').write_text(result.stdout)
format_check=subprocess.run(['git','diff','--cached','--check'],capture_output=True,text=True)
assert format_check.returncode==2 and format_check.stdout=='tests/test_trajectory_planning.py:320: new blank line at EOF.\n' and not format_check.stderr
(logs/'controller-staged-format-check.json').write_text(json.dumps(dict(exit=format_check.returncode,stdout=format_check.stdout,stderr=format_check.stderr,waived=False),indent=2)+'\n')
package=root/'review-rf6-staged-233b96c1.diff'
header=(f'RF6 frozen staged task candidate\nTrue BASE: {base}\nHEAD held at BASE; no source commit yet.\nCandidate92 source digest: 233b96c1a5c31f03ccbc21409cc1e51bbc96caa69719ba22e0fa5dcf26df12f1\nExact staged patch SHA256: {hashlib.sha256(patch).hexdigest()}\nFinal base and affected tests PENDING; static review only under R82.\nEventual commit must match this patch and every source/index/current blob.\n\nCommits: none yet (provisional staged source)\n\n').encode()
stat=subprocess.check_output(['git','diff','--cached','--stat',base]);diff=subprocess.check_output(['git','diff','--cached','-U10',base])
package.write_bytes(header+stat+b'\n'+diff)
proof=dict(kind='rf6_staged_candidate_identity_v1',source_commit=None,head_held=base,source_files=92,source_hash=hashlib.sha256(canonical(mf)).hexdigest(),source_patch_sha256=hashlib.sha256(patch).hexdigest(),staged_paths=files,current_and_index_all_match=True,report_manifest_matches=True,exact_reviewed_draw_admission_prefix_sha256=hashlib.sha256(expected).hexdigest(),review_package=str(package),review_package_bytes=package.stat().st_size,source_history_helper_empty_revision_means='git index, NOT a commit',final_base_and_affected_validation='PENDING',staged_format_check='exit2: single new test EOF blank, NOT waived; fix after frozen gates/review disposition')
(logs/'controller-staged-candidate-identity.json').write_text(json.dumps(proof,indent=2)+'\n')
p=root/'task-8-results-first-6-review-brief.md';s=p.read_text().replace('# UNRELEASED — fill HEAD/package after stable RF6 handoff','# RF6 frozen staged static review — released under R82').replace('RF6_HEAD_PENDING','STAGED_CANDIDATE_233b96c1_HEAD_HELD_AT_BASE').replace('RF6_DIFF_PENDING',str(package))
s+='\nR82: this is an exact STAGED source candidate, no source commit yet. Root has independently verified all92 current/index/report blobs, exact source patch SHA and history/math preservation; identity proofs in rf6-logs/controller-staged-*.json. Required final base and affected tests are running/pending on identical frozen bytes. Staged format check records exit2 at tests/test_trajectory_planning.py:320 (extra EOF blank), not waived; its eventual fix requires an exact new identity/delta review. Perform static review only; no tests, source/index/HEAD mutation or acceptance claim from pending validation. Report code spec/quality verdict independently; root later requires actual gate exits and final committed patch/source identity before applying it.\n'
p.write_text(s)
(root/'task-8-results-first-6-provisional-report-snapshot.md').write_bytes((root/'task-8-results-first-6-report.md').read_bytes())
print(json.dumps({k:v for k,v in proof.items() if k!='staged_paths'},indent=2))
print(result.stdout)
