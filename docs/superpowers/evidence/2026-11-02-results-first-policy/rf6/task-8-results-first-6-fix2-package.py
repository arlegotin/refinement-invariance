"""Verify a frozen corrected staged candidate and package only the candidate3-e7 delta."""
from pathlib import Path
import difflib,hashlib,json,subprocess,sys
root=Path(__file__).parent;logs=root/'rf6-logs';label=sys.argv[1];author=Path(sys.argv[2])
base='22142a546d43095bd1f94a422361e8c9bab8ce49'
assert subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()==base
record=json.loads(author.read_text());assert set(record)=={'digest','count','files'}
mf=record['files'];canonical=lambda d:json.dumps(d,sort_keys=True,separators=(',',':')).encode()
assert record['count']==len(mf)==92 and record['digest']==hashlib.sha256(canonical(mf)).hexdigest()
old=json.loads((logs/'candidate3-controller-source-manifest-flat.json').read_text());assert set(mf)==set(old)
snapshot=root/'rf6-snapshots/candidate3-e7b70c7a';saved=json.loads((snapshot/'manifest.json').read_text());assert len(saved)==14
changed=[name for name in sorted(mf) if mf[name]!=old[name]];assert changed and set(changed)<=set(saved),changed
for name,h in mf.items():
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h,name
 assert hashlib.sha256(subprocess.check_output(['git','show',':'+name])).hexdigest()==h,name
parts=[];stats=[]
for name in changed:
 before=(snapshot/name).read_bytes();after=Path(name).read_bytes();assert hashlib.sha256(before).hexdigest()==old[name]==saved[name],name
 delta=list(difflib.unified_diff(before.decode().splitlines(keepends=True),after.decode().splitlines(keepends=True),fromfile='a/'+name,tofile='b/'+name,n=10))
 parts.append('diff --git a/'+name+' b/'+name+'\n'+''.join(delta))
 stats.append(dict(path=name,old_sha256=old[name],new_sha256=mf[name],added=sum(s.startswith('+') and not s.startswith('+++') for s in delta),removed=sum(s.startswith('-') and not s.startswith('---') for s in delta)))
flat=logs/(label+'-controller-source-manifest-flat.json');flat.write_text(json.dumps(mf,indent=2)+'\n')
history=subprocess.run(['python3',str(root/'task-8-results-first-source-history-check.py'),'',str(flat)],capture_output=True,text=True)
assert history.returncode==0,(history.stdout,history.stderr)
(logs/(label+'-controller-staged-history.json')).write_text(history.stdout)
fmt=subprocess.run(['git','diff','--cached','--check'],capture_output=True,text=True);assert fmt.returncode==0,(fmt.stdout,fmt.stderr)
patch=subprocess.check_output(['git','diff','--cached',base]);patchpath=logs/(label+'-controller-source.patch');patchpath.write_bytes(patch)
package=root/('review-rf6-fix2-candidate3-to-'+label+'.diff')
header=f'''RF6 second correction wave — SCOPED delta only
True task BASE/held HEAD: {base}
FIX_BASE: immutable staged source92 e7b70c7a2d2066a65e798d4308323d5b4d2dff7014883594e3d096772f5ddb32, not a commit
Old source patch SHA256 83e06965f5081cc414cad5ec037341145aa45077f4025a49185955fd3db225cc; exact old files retained in rf6-snapshots/candidate3-e7b70c7a
Corrected candidate: {label}, source92 {record['digest']}; source commit PENDING
New complete staged task patch SHA256 {hashlib.sha256(patch).hexdigest()}
Only new I3 rooted-relative typed normalization plus new breakage in THIS delta; original I1/I2/M1 are addressed. M2 inherited diagnostic remains deferred. Unchanged source outside delta was already reviewed.
R84: required base03 actually passed80 on prior candidate3-e7; final-source focused and affected evidence pending. No all-final-source base rerun is claimed. STATIC ONLY; root later requires actual final affected exit and exact committed identity.

Fix delta stats:
'''
package.write_text(header+json.dumps(stats,indent=2)+'\n\n'+''.join(parts))
proof=dict(kind='rf6_corrected_staged_identity_v1',source_commit=None,head_held=base,label=label,source_files=len(mf),source_hash=record['digest'],author_manifest=str(author),old_source_hash=hashlib.sha256(canonical(old)).hexdigest(),changed_paths=changed,exact_old_snapshot_verified=True,all_current_and_index_match=True,staged_format_exit=0,source_patch_sha256=hashlib.sha256(patch).hexdigest(),source_patch=str(patchpath),fix_delta_package=str(package),fix_delta_sha256=hashlib.sha256(package.read_bytes()).hexdigest(),fix_delta_bytes=package.stat().st_size,final_validation='PENDING')
(logs/(label+'-controller-staged-identity.json')).write_text(json.dumps(proof,indent=2)+'\n')
print(json.dumps(proof,indent=2))
