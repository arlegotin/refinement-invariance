"""Immutable, non-scientific snapshots of genuinely unfinished execution."""
import json
from pathlib import Path

from .artifacts import IntegrityError, SuiteKey, RowKey, _read, _atomic_write, _envelope
from .configuration import fields, read_json
from .provenance import digest
from .trajectory_evidence import file_reference, verify_file, expected_keys

KIND='trajectory_unfinished_stage_v1'
FIELDS={'schema_version','kind','protocol','config','provenance','artifact_root','stage','reason',
        'claim_eligible','observation_eligible','stage_start','suite_journals','terminal_rows',
        'observation','planned_suite_ids','planned_keys','completed_suite_ids','known_elapsed_ns',
        'unknown_boundaries','accounting_status','accounting_complete','resource_ceiling_certified',
        'closure'}


def _journal(raw):
    try:events=[json.loads(line) for line in raw.decode('utf-8').splitlines()]
    except (ValueError,UnicodeError) as error:raise IntegrityError('invalid unfinished suite journal') from error
    outstanding=False;finalizing=False;known=0;starts=0
    for event in events:
        kind=event.get('kind')
        if kind=='start':
            fields(event,{'kind'},'suite start')
            if outstanding:raise IntegrityError('overlapping suite starts')
            outstanding=True;finalizing=False;starts+=1
        elif kind=='finalization_start':
            fields(event,{'kind'},'suite finalization start')
            if not outstanding or finalizing:raise IntegrityError('unpaired finalization start')
            finalizing=True
        elif kind=='end':
            fields(event,{'kind','elapsed_ns','finalization_elapsed_ns'},'suite end')
            if not outstanding or not finalizing:raise IntegrityError('unpaired suite end')
            if any(type(event[k]) is not int or event[k]<0 for k in ('elapsed_ns','finalization_elapsed_ns')):
                raise IntegrityError('invalid journal cost')
            if event['finalization_elapsed_ns']>event['elapsed_ns']:raise IntegrityError('overlapping journal windows')
            known+=event['elapsed_ns'];outstanding=False
        else:raise IntegrityError('unknown suite journal entry')
    if not starts:raise IntegrityError('empty suite journal')
    return known,outstanding


def _archive(output,ref,label):
    path=verify_file(ref);raw=path.read_bytes()
    suffix='.bin' if label=='operator_observation' else path.suffix
    archive=output.parent/'unfinished_archives'/(ref['sha256']+suffix)
    archive.parent.mkdir(parents=True,exist_ok=True)
    _atomic_write(archive,raw,immutable=True)
    return dict(origin_location=str(path.resolve()),origin_sha256=ref['sha256'],archive=file_reference(archive),label=label)



def _validate_operator_observation(raw,config,stage_start,journals,terminal_rows):
    """Read contextual metadata without following any of its embedded refs."""
    try:value=json.loads(raw)
    except (ValueError,UnicodeError) as error:raise IntegrityError('invalid operator observation bytes') from error
    if (not isinstance(value,dict) or value.get('kind')!='operator_stop_observation_v1' or
            value.get('scientific_receipt') is not False or
            value.get('accounting_status')!='lower_bound_unknown_unfinished_work' or
            value.get('run_id')!=config['run_id'] or value.get('replication_id')!=config['replication_id']):
        raise IntegrityError('operator observation identity/non-scientific status changed')
    def identity(ref):
        if not isinstance(ref,dict) or not {'path','sha256'}<=set(ref):
            raise IntegrityError('operator observation lacks explicit origin identity')
        return ref['path'],ref['sha256']
    if identity(value.get('stage_start'))!=identity(stage_start):
        raise IntegrityError('operator observation stage origin changed')
    for name,expected in (('suite_journals',journals),('terminal_rows',terminal_rows)):
        actual=value.get(name)
        if not isinstance(actual,list) or len(actual)!=len(expected) or {identity(r) for r in actual}!={identity(r) for r in expected}:
            raise IntegrityError('operator observation origins differ from captured '+name)
    if value.get('planned_suites',len(config['suite_ids']))!=len(config['suite_ids']) or value.get('planned_rows_per_suite',len(config['stratum_ids'])*len(config['method_configs']))!=len(config['stratum_ids'])*len(config['method_configs']):
        raise IntegrityError('operator observation planned membership changed')


def snapshot_unfinished_stage(output, *, protocol, reason, stage_start,
                              suite_journals, terminal_rows, observation=None):
    from .trajectory_protocol import validate_protocol
    from .trajectory_report_inputs import EvidenceClosure,protect_output
    output=Path(output)
    if output.exists() or output.is_symlink():raise IntegrityError('unfinished snapshot is immutable')
    p=validate_protocol(read_json(verify_file(protocol)));c=p['config'];root=Path(c['artifact_root']).resolve()
    if not isinstance(reason,str) or not reason.strip():raise ValueError('unfinished snapshot requires a reason')
    marker=verify_file(stage_start)
    if marker.resolve()!=root/'stage-start.json' or read_json(marker)!={'configuration_hash':digest(c)}:
        raise IntegrityError('unfinished stage marker/config/root changed')
    planned={sid:expected_keys(c,sid) for sid in c['suite_ids']}
    journal_paths={str(root/('suite-cost-'+digest(SuiteKey(c['run_id'],c['replication_id'],'trajectories',sid).to_json())+'.jsonl')):sid for sid in c['suite_ids']}
    supplied=[str(verify_file(r).resolve()) for r in suite_journals]
    existing={path for path in journal_paths if Path(path).exists()}
    if len(set(supplied))!=len(supplied) or set(supplied)!=existing:
        raise IntegrityError('omitted, duplicate or unplanned unfinished suite journal')
    keys=set().union(*planned.values());row_paths={str(root/('terminal-row-'+digest(k.to_json())+'.json')):k for k in keys}
    actual_rows=[str(verify_file(r).resolve()) for r in terminal_rows]
    if len(set(actual_rows))!=len(actual_rows) or set(actual_rows)!={p for p in row_paths if Path(p).exists()}:
        raise IntegrityError('omitted, duplicate or unplanned terminal rows')
    closure=EvidenceClosure();closure.walk(protocol)
    for ref in terminal_rows:closure.file(ref,root)
    for ref in [stage_start,*suite_journals]:closure.file(ref,root)
    if observation is not None:
        _validate_operator_observation(verify_file(observation).read_bytes(),c,stage_start,suite_journals,terminal_rows)
    archives=['unfinished_archives/'+r['sha256']+Path(r['path']).suffix for r in [stage_start,*suite_journals]]
    if observation is not None:archives.append('unfinished_archives/'+observation['sha256']+'.bin')
    protected_refs=closure.result()+([] if observation is None else [observation])
    protect_output(output.parent,protected_refs,sorted(closure.roots|{str(root)}),[output.name,*archives])
    archived_marker=_archive(output,stage_start,'stage_start');journals=[];known=0;unknown=['stage_controller_unclosed']
    completed=[]
    for ref in suite_journals:
        sid=journal_paths[str(verify_file(ref).resolve())];elapsed,unmatched=_journal(verify_file(ref).read_bytes());known+=elapsed
        journals.append(dict(suite_id=sid,**_archive(output,ref,'suite_journal')))
        if unmatched:unknown.append('suite_'+str(sid)+'_unmatched_start')
        token=digest(SuiteKey(c['run_id'],c['replication_id'],'trajectories',sid).to_json())
        if (root/('completed-finalization-'+token+'.json')).exists():
            from .trajectories import load_completed_admission
            load_completed_admission(root,SuiteKey(c['run_id'],c['replication_id'],'trajectories',sid),p['provenance'])
            completed.append(sid)
    archived_observation=None if observation is None else dict(_archive(output,observation,'operator_observation'),
        scientific_receipt=False,observation_eligible=False)
    value=dict(schema_version=1,kind=KIND,protocol=protocol,config=c,provenance=p['provenance'],
        artifact_root=str(root),stage=c['stage'],reason=reason,claim_eligible=False,observation_eligible=False,
        stage_start=archived_marker,suite_journals=journals,terminal_rows=terminal_rows,
        observation=archived_observation,planned_suite_ids=c['suite_ids'],planned_keys=[k.to_json() for k in sorted(keys)],
        completed_suite_ids=completed,known_elapsed_ns=known,unknown_boundaries=unknown,
        accounting_status='lower_bound',accounting_complete=False,resource_ceiling_certified=False,closure=[])
    # Mutable origins are descriptive strings only. Freeze only archived bytes.
    frozen=EvidenceClosure();frozen.walk(protocol)
    frozen.walk(archived_marker);frozen.walk(journals)
    if archived_observation is not None:frozen.walk(archived_observation)
    for ref in terminal_rows:frozen.file(ref,root)
    value['closure']=frozen.result()
    _validate(value)
    _atomic_write(output,_envelope(KIND,value),immutable=True)
    return dict(file_reference(output),kind=KIND)


def _validate(value):
    from .trajectory_protocol import validate_protocol
    from .trajectory_artifacts import validate_trajectory_rows,validate_trajectory_evidence
    fields(value,FIELDS,'unfinished stage')
    if value['schema_version']!=1 or value['kind']!=KIND:raise IntegrityError('unknown unfinished stage schema')
    p=validate_protocol(read_json(verify_file(value['protocol'])));c=p['config'];root=Path(c['artifact_root']).resolve()
    if (value['config']!=c or value['provenance']!=p['provenance'] or value['artifact_root']!=str(root)
            or value['stage']!=c['stage'] or value['planned_suite_ids']!=c['suite_ids']):
        raise IntegrityError('unfinished stage identity changed')
    if any(value[k] is not False for k in ('claim_eligible','observation_eligible','accounting_complete','resource_ceiling_certified')) or value['accounting_status']!='lower_bound':
        raise IntegrityError('unfinished stage acquired exact cost or scientific eligibility')
    keys=set().union(*(expected_keys(c,sid) for sid in c['suite_ids']))
    if value['planned_keys']!=[k.to_json() for k in sorted(keys)]:raise IntegrityError('unfinished planned membership changed')
    marker=value['stage_start'];fields(marker,{'origin_location','origin_sha256','archive','label'},'archived marker')
    if marker['origin_location']!=str(root/'stage-start.json') or marker['archive']['sha256']!=marker['origin_sha256'] or read_json(verify_file(marker['archive']))!={'configuration_hash':digest(c)}:
        raise IntegrityError('archived stage marker changed')
    known=0;unknown=['stage_controller_unclosed'];seen=set()
    for item in value['suite_journals']:
        fields(item,{'origin_location','origin_sha256','archive','label','suite_id'},'archived suite journal')
        sid=item['suite_id'];token=digest(SuiteKey(c['run_id'],c['replication_id'],'trajectories',sid).to_json())
        if sid not in c['suite_ids'] or sid in seen or item['origin_location']!=str(root/('suite-cost-'+token+'.jsonl')) or item['archive']['sha256']!=item['origin_sha256']:
            raise IntegrityError('archived suite identity changed')
        seen.add(sid);elapsed,unmatched=_journal(verify_file(item['archive']).read_bytes());known+=elapsed
        if unmatched:unknown.append('suite_'+str(sid)+'_unmatched_start')
    if known!=value['known_elapsed_ns'] or unknown!=value['unknown_boundaries']:raise IntegrityError('unfinished cost arithmetic changed')
    seen=set()
    for ref in value['terminal_rows']:
        path=verify_file(ref);row=_read(path,'trajectory_terminal_row');key=RowKey.from_json(row['key'])
        if key not in keys or key in seen or path.resolve()!=root/('terminal-row-'+digest(key.to_json())+'.json') or row['provenance']!=p['provenance']:
            raise IntegrityError('unfinished terminal row identity changed')
        seen.add(key);validate_trajectory_rows([row['row']],{key},p['provenance']);validate_trajectory_evidence(root,[row['row']],p['provenance'])
    if (not isinstance(value['completed_suite_ids'],list) or len(set(value['completed_suite_ids']))!=len(value['completed_suite_ids'])
            or any(sid not in c['suite_ids'] for sid in value['completed_suite_ids'])):
        raise IntegrityError('unfinished completed-suite membership changed')
    if not isinstance(value['reason'],str) or not value['reason'].strip():raise IntegrityError('unfinished reason missing')
    if value['observation'] is not None:
        observation=value['observation']
        fields(observation,{'origin_location','origin_sha256','archive','label','scientific_receipt','observation_eligible'},'archived operator observation')
        if (observation['label']!='operator_observation' or observation['scientific_receipt'] is not False or
                observation['observation_eligible'] is not False or observation['origin_sha256']!=observation['archive']['sha256'] or
                Path(observation['archive']['path']).suffix!='.bin'):
            raise IntegrityError('operator observation must remain opaque non-scientific evidence')
        marker=value['stage_start']
        _validate_operator_observation(verify_file(observation['archive']).read_bytes(),c,
            dict(path=marker['origin_location'],sha256=marker['origin_sha256']),
            [dict(path=j['origin_location'],sha256=j['origin_sha256']) for j in value['suite_journals']],value['terminal_rows'])
    from .trajectory_report_inputs import EvidenceClosure
    frozen=EvidenceClosure();frozen.walk(value['protocol']);frozen.walk(value['stage_start']);frozen.walk(value['suite_journals'])
    if value['observation'] is not None:frozen.walk(value['observation'])
    for ref in value['terminal_rows']:frozen.file(ref,root)
    if value['closure']!=frozen.result():raise IntegrityError('unfinished transitive closure changed')
    return value


def read_unfinished_stage(ref):
    fields(ref,{'path','sha256'}|({'kind'} if 'kind' in ref else set()),'unfinished reference')
    if 'kind' in ref and ref['kind']!=KIND:raise IntegrityError('unfinished reference kind changed')
    return _validate(_read(verify_file({k:ref[k] for k in ('path','sha256')}),KIND))
