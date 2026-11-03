"""Immutable trajectory receipts and pure historical, finalized-suite readers.

No source discovery, random draws, registry allocation, repair or writer locks.
External references bind immutable files, never mutable registries/manifests.
"""
from pathlib import Path
import numpy as np
from .artifacts import (IntegrityError, SuiteKey, RowKey, _read, _suite_name,
                        _atomic_write, _envelope, _registry)
from .provenance import digest, file_hash, canonical
from .configuration import fields, read_json
from .trajectory_artifacts import _publish, _load
from .trajectory_config import validate_trajectory_config
from .trajectories import load_completed_admission, load_summary_index, _receipt_elapsed_allowance


def file_reference(path):
    path=Path(path).resolve()
    if path.is_symlink() or not path.is_file():raise IntegrityError('missing immutable evidence')
    return dict(path=str(path),sha256=file_hash(path))


def verify_file(ref):
    fields(ref,{'path','sha256'},'immutable reference')
    path=Path(ref['path'])
    if not path.is_absolute() or path.is_symlink() or not path.is_file() or file_hash(path)!=ref['sha256']:
        raise IntegrityError('immutable evidence hash/path mismatch')
    return path


def publish_receipt(root,kind,payload,arrays=None):
    """Return {path,sha256,kind}; typed arrays are outside checkpoint GC."""
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    ref=_publish(root,'trajectory_evidence',kind,payload,{} if arrays is None else arrays)
    return dict(path=str((root/ref['path']).resolve()),sha256=ref['sha256'],kind=kind)


def read_receipt(ref,kind=None):
    return _read_receipt(ref,kind)


def _read_receipt_payload(ref,kind=None,*,report_read=None):
    return _read_receipt(ref,kind,report_read=report_read)[0]


def _decode_receipt(ref,kind=None,*,report_read=None):
    fields(ref,{'path','sha256','kind'},'receipt reference')
    if kind is not None and ref['kind']!=kind:raise IntegrityError('receipt kind mismatch')
    path=verify_file({k:ref[k] for k in ('path','sha256')})
    if path.parent.name!='trajectory_evidence':raise IntegrityError('receipt outside immutable evidence directory')
    payload,arrays=_load(path.parent.parent,dict(path='trajectory_evidence/'+path.name,sha256=ref['sha256']),
                         'trajectory_evidence',ref['kind'],report_read=report_read)
    payload={k:v for k,v in payload.items() if k not in ('arrays','durability')}
    for array in arrays.values():array.setflags(write=False)
    return payload,arrays


def _read_receipt(ref,kind=None,*,report_read=None):
    payload,arrays=_decode_receipt(ref,kind,report_read=report_read)
    if ref['kind']=='trajectory_results_first_authorization_v1':
        from .trajectory_results_first import _validate_payload
        if arrays:raise IntegrityError('authority cannot contain numerical arrays')
        _validate_payload(payload,config=payload.get('initial_config'),reader=report_read)
    if ref['kind']=='trajectory_inference_v2':_validate_inference_v2_payload(payload,arrays,report_read=report_read)
    if ref['kind']=='trajectory_selection_v2':
        from .trajectory_oracle import _audit_selection_v2
        if arrays:raise IntegrityError('selection2 has no numerical arrays')
        _audit_selection_v2(payload,report_read=report_read)
    if ref['kind']=='trajectory_pilot_v2':
        from .trajectory_protocol import _validate_pilot_v2_payload
        if arrays:raise IntegrityError('pilot2 has no embedded numerical arrays')
        _validate_pilot_v2_payload(payload,report_read=report_read)
    if ref['kind']=='trajectory_replication_links_v1':
        from .trajectory_protocol import _qualification_protocol,_read_replication_links_v1
        _read_replication_links_v1(ref,parent=_qualification_protocol(payload['parent_protocol'],report_read=report_read),report_read=report_read)
    if ref['kind']=='trajectory_qualification_snapshot_v2':
        from .trajectory_protocol import _qualification_protocol,_validate_qualification_v2
        if arrays:raise IntegrityError('qualification2 has no numerical arrays')
        _validate_qualification_v2(_qualification_protocol(payload['parent_protocol'],report_read=report_read),payload,report_read=report_read)
    if ref['kind'] in ('trajectory_pilot_check_v2','trajectory_pilot_extension_v1'):
        from .trajectory_planning import _validate_check,_validate_extension
        from .trajectory_protocol import _validate_protocol
        protocol=(_validate_protocol(read_json(verify_file(payload['protocol']))) if report_read is None else report_read.protocol(payload['protocol']))
        if ref['kind']=='trajectory_pilot_check_v2':_validate_check(payload,arrays,config=protocol['config'],report_read=report_read)
        else:
            if arrays:raise IntegrityError('extension has no numerical arrays')
            _validate_extension(payload,config=protocol['config'],report_read=report_read)
    return payload,arrays


def write_pointer(path,ref):
    read_receipt(ref)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    _atomic_write(path,canonical(ref),immutable=True)


def allocation_snapshot(config,root):
    """Snapshot already allocated membership; never hash the whole registry."""
    from .runner import _registry_admits
    _registry_admits(config)
    registry=_registry(_read(Path(config['registry_path']),'registry'))
    record=next(r for r in registry['runs'] if r['run_id']==config['run_id'])
    return publish_receipt(root,'trajectory_allocation_v1',dict(schema_version=1,
        run_id=config['run_id'],replication_id=config['replication_id'],
        allocated_replication_ids=list(range(record['next_replication_id'])),
        policy='immutable membership snapshot; live registry may append'))


ADMISSION_ENCODINGS={
    'raw':dict(algorithm='sha256',input='exact prior JSONL record bytes excluding the line-ending newline'),
    'canonical':dict(algorithm='sha256',encoding='utf-8',sort_keys=True,ensure_ascii=True,
                     allow_nan=False,separators=[',',':'],trailing_newline=False)}
ADMISSION_POLICY_FIELDS={'prior_link_encoding','historical_prior_link_encodings',
                         'future_prior_link_encoding','prior_link_encoding_definitions'}


def _admission_records(records,*,report_read=None):
    """Pure explicit TRAJ-004 policy validation; never try alternative hashes."""
    import json,hashlib
    if not isinstance(records,list) or len(records)<4:
        raise ValueError('admission requires ordered TRAJ-001 through TRAJ-004 records')
    if any(not isinstance(raw,str) or raw.endswith(('\n','\r')) for raw in records):
        raise ValueError('supply exact original JSON record strings without line endings')
    parsed=[json.loads(raw) for raw in records];declaration=parsed[3]
    policy={k:declaration.get(k) for k in ADMISSION_POLICY_FIELDS}
    expected=dict(prior_link_encoding='canonical',historical_prior_link_encodings={
        'TRAJ-002':'raw','TRAJ-003':'canonical'},future_prior_link_encoding='canonical',
        prior_link_encoding_definitions=ADMISSION_ENCODINGS)
    if policy!=expected:raise ValueError('admission requires explicit TRAJ-004 hash encoding policy')
    decisions=[];documents=[]
    for index,(raw,record) in enumerate(zip(records,parsed)):
        identifier=f'TRAJ-{index+1:03d}'
        executed_key='trajectories_executed' if index<3 else 'actual_study_trajectories_executed'
        if record.get('decision_id')!=identifier or record.get(executed_key) is not False:
            raise ValueError('admission decisions must be ordered and prospective')
        raw_hash=hashlib.sha256(raw.encode('utf-8')).hexdigest();encoding=None
        if index:
            encoding=policy['historical_prior_link_encodings'].get(identifier,policy['future_prior_link_encoding'])
            if index>=3 and record.get('prior_link_encoding')!=encoding:
                raise ValueError('admission future link must explicitly declare canonical encoding')
            prior=decisions[-1]
            if (record.get('prior_decision_id')!=prior['decision_id'] or
                    record.get('prior_record_sha256')!=prior[encoding+'_sha256']):
                raise ValueError('admission declared prior-record hash/order mismatch')
        decisions.append(dict(decision_id=identifier,record=record,raw_sha256=raw_hash,
                              canonical_sha256=digest(record),prior_link_encoding=encoding))
        for item in record.get('current_prospective_documents',[])+record.get('historical_document_resolution',[]):
            ref=item['immutable_snapshot'];verify_file(ref) if report_read is None else report_read.bytes(ref)
            if ref not in documents:documents.append(ref)
    snapshots=declaration.get('decision_record_snapshots')
    if not isinstance(snapshots,list) or len(snapshots)!=3:
        raise ValueError('TRAJ-004 must bind the three historical decision records')
    for item,prior,raw in zip(snapshots,decisions,records):
        fields(item,{'decision_id','canonical_record_sha256','immutable_snapshot'},'historical record snapshot')
        if (item['decision_id']!=prior['decision_id'] or item['canonical_record_sha256']!=prior['canonical_sha256']
                or (verify_file(item['immutable_snapshot']).read_bytes() if report_read is None else report_read.bytes(item['immutable_snapshot']))!=raw.encode('utf-8')):
            raise IntegrityError('TRAJ-004 historical record snapshot changed')
    if not documents:raise ValueError('admission lacks immutable prospective document snapshots')
    return decisions,documents,policy


def admission_snapshot(records,root):
    """Retain original ordered JSON strings using only the declared TRAJ-004 policy.

    No mutable journal/latest lookup. Historical document hashes retain their
    original meaning; TRAJ-002 resolves them into immutable document snapshots.
    """
    decisions,documents,policy=_admission_records(records)
    directory=Path(root)/'admission_decisions';directory.mkdir(parents=True,exist_ok=True)
    for item,raw in zip(decisions,records):
        path=directory/(item['raw_sha256']+'.json');_atomic_write(path,raw.encode('utf-8'),immutable=True)
        item['raw_record']=file_reference(path)
    return publish_receipt(root,'trajectory_admission_v1',dict(schema_version=1,decisions=decisions,
        document_snapshots=documents,encoding_policy=policy))


def verify_admission_snapshot(ref):
    return _verify_admission_snapshot(ref)


def _verify_admission_snapshot(ref,*,report_read=None):
    value=(read_receipt(ref,'trajectory_admission_v1')[0] if report_read is None else report_read.receipt_payload(ref,kind='trajectory_admission_v1'))
    fields(value,{'schema_version','decisions','document_snapshots','encoding_policy'},'admission snapshot')
    if value['schema_version']!=1 or not isinstance(value['decisions'],list):
        raise IntegrityError('incomplete admission history')
    records=[]
    for item in value['decisions']:
        fields(item,{'decision_id','record','raw_sha256','canonical_sha256','raw_record','prior_link_encoding'},'decision snapshot')
        records.append((verify_file(item['raw_record']).read_bytes() if report_read is None else report_read.bytes(item['raw_record'])).decode('utf-8'))
    try:decisions,documents,policy=_admission_records(records,report_read=report_read)
    except ValueError as exc:raise IntegrityError('invalid explicit admission history') from exc
    actual=[{k:v for k,v in item.items() if k!='raw_record'} for item in value['decisions']]
    if actual!=decisions or value['document_snapshots']!=documents or value['encoding_policy']!=policy:
        raise IntegrityError('admission decision snapshot/policy changed')
    return dict(passed=True,decision_ids=[d['decision_id'] for d in decisions])


def _admission_closure(ref,*,report_read=None):
    """Project only verified decision references through their declared history.

    Raw decision files remain exact contextual bytes. External dependencies are
    returned for ordinary traversal; no resolution policy escapes this boundary.
    """
    _verify_admission_snapshot(ref,report_read=report_read)
    value=(read_receipt(ref,'trajectory_admission_v1')[0] if report_read is None else report_read.receipt_payload(ref,kind='trajectory_admission_v1'))
    records=[item['record'] for item in value['decisions']];resolutions={}
    for record in records:
        for item in record.get('historical_document_resolution',[]):
            origin=item.get('original_document_path');sha=item.get('original_sha256');snapshot=item['immutable_snapshot']
            if not isinstance(origin,str) or not Path(origin).is_absolute() or sha!=snapshot['sha256']:
                raise IntegrityError('historical document resolution identity changed')
            key=(origin,sha)
            if key in resolutions and resolutions[key]!=snapshot:
                raise IntegrityError('ambiguous historical document resolution')
            resolutions[key]=snapshot
    def project(item):
        if isinstance(item,dict):
            if {'path','sha256'}<=set(item):
                replacement=resolutions.get((item['path'],item['sha256']))
                if replacement is not None:return dict(item,**replacement)
            return {k:project(v) for k,v in item.items()}
        if isinstance(item,list):return [project(v) for v in item]
        return item
    contextual=[(item['raw_record'],project(item['record'])) for item in value['decisions']]
    contextual.extend((item['immutable_snapshot'],project(record))
        for item,record in zip(records[3]['decision_record_snapshots'],records))
    return contextual,value['document_snapshots']


def expected_keys(config,suite_id):
    return {RowKey(config['run_id'],config['replication_id'],'trajectories',suite_id,
                   f'tr-s{s:03d}-d0',m['method_id'],0)
            for s in config['stratum_ids'] for m in config['method_configs']}


def finalized_suites(config,provenance,*,suite_ids=None,pilot_extensions=None):
    """Read complete planned suites without mutating SuiteStore or live discovery."""
    validate_trajectory_config(config)
    if provenance['configuration_hash']!=digest(config):raise IntegrityError('historical configuration changed')
    ids=config['suite_ids'] if suite_ids is None else suite_ids
    admitted=config['suite_ids']
    if pilot_extensions is not None:
        from .trajectory_planning import admitted_pilot_ids
        admitted=admitted_pilot_ids(config,pilot_extensions)
    if any(type(s) is not int or s not in admitted for s in ids) or len(ids)!=len(set(ids)):
        raise ValueError('suite subset outside configured plan')
    return _finalized_suites(config,provenance,ids)


def _finalized_suites(config,provenance,ids):
    # Callers validate either the base membership or immutable extension chain.
    root=Path(config['artifact_root']);result=[];missing=[]
    manifest=_read(root/'manifest.json','manifest') if (root/'manifest.json').exists() else None
    if manifest and manifest['provenance']!=provenance:raise IntegrityError('historical store provenance changed')
    for sid in ids:
        key=SuiteKey(config['run_id'],config['replication_id'],'trajectories',sid)
        if not manifest or not any(e['key']==key.to_json() for e in manifest['suites']):
            missing.append(sid);continue
        receipt=load_completed_admission(root,key,provenance)
        path=root/'suites'/_suite_name(key);saved=_read(path,'suite');expected=expected_keys(config,sid)
        if {RowKey.from_json(k) for k in saved['expected_keys']}!=expected:
            raise IntegrityError('historical suite differs from full configured denominator')
        refs=load_summary_index(root,receipt['summary_index_ref'],key,provenance,expected)
        summaries=[_read(root/r['path'],'trajectory_evaluator_summary') for r in refs]
        token=digest(key.to_json())
        closure=[file_reference(path),file_reference(root/f'completed-admission-{token}.json'),
                 file_reference(root/f'completed-finalization-{token}.json'),file_reference(root/f'suite-cost-{token}.jsonl'),
                 file_reference(root/receipt['summary_index_ref']['path'])]
        closure.extend(file_reference(root/r['path']) for r in refs)
        for r in receipt['direct_work_refs']:
            closure.append(file_reference(root/r['path']))
            direct_token=digest(r['key'])
            closure.append(file_reference(root/f'direct-cost-{direct_token}.jsonl'))
        result.append(dict(suite_id=sid,rows=saved['rows'],summaries=summaries,receipt=receipt,evidence=closure))
    return dict(suites=result,missing_suite_ids=missing,planned_suite_ids=list(ids))


def suite_endpoints(snapshot,config):
    """Complete all strata/twins before any suite contributes a finite endpoint."""
    output={name:[] for name in ('primary','final_risk','D')};detail=[]
    by_id={s['suite_id']:s for s in snapshot['suites']}
    for sid in snapshot['planned_suite_ids']:
        suite=by_id.get(sid);cells=[];failed=[]
        summaries={} if suite is None else {(s['key']['case_id'],s['key']['method_id']):s['summary'] for s in suite['summaries']}
        rows={} if suite is None else {(r['case_id'],r['method_id']):r for r in suite['rows']}
        for stratum in config['stratum_ids']:
            cid=f'tr-s{stratum:03d}-d0';r=summaries.get((cid,'right_raw'));g=summaries.get((cid,'gd_raw'))
            if not r or not g or not r['complete'] or not g['complete']:
                failed.append(cid);continue
            rr=r['arms']['rewritten'];ru=r['arms']['unrewritten'];gr=g['arms']['rewritten'];gu=g['arms']['unrewritten']
            if r['target_signal']!=g['target_signal']:raise IntegrityError('methods do not share target signal')
            c=rr['normalized_risk_auc']-gr['normalized_risk_auc']
            final=(rr['final_total_risk']-gr['final_total_risk'])/r['target_signal']
            d=c-(ru['normalized_risk_auc']-gu['normalized_risk_auc'])
            costs={m:{arm:rows[(cid,m)]['arms'][arm]['cost'] for arm in ('rewritten','unrewritten')} for m in ('right_raw','gd_raw')}
            cells.append(dict(case_id=cid,primary=c,final_risk=final,D=d,actual_costs=costs,
                arms={'right_rewritten':rr,'right_unrewritten':ru,'gd_rewritten':gr,'gd_unrewritten':gu}))
        for name in output:output[name].append(None if failed else sum(c[name] for c in cells)/len(config['stratum_ids']))
        detail.append(dict(suite_id=sid,planned_strata=len(config['stratum_ids']),failed_cases=failed,cells=cells))
    return output,detail


def resource_totals(refs,*,exclude_root=None):
    """Sum nonoverlapping stage receipts once. No mutable registry hash dependency."""
    seen=set();roots=set();work=set();elapsed=0;peak=0;exact=True;root_elapsed={};expected_journals=set();root_versions={}
    for ref in refs:
        if ref['sha256'] in seen:raise IntegrityError('duplicate resource receipt would double count work')
        seen.add(ref['sha256']);value,_=(read_stage_receipt(ref) if ref['kind'] in FINALIZED_KINDS else read_receipt(ref))
        root=str(Path(value['artifact_root']).resolve())
        if exclude_root is not None and root==str(Path(exclude_root).resolve()):continue
        category='execution' if ref['kind'] in ('trajectory_stage_v1','trajectory_pilot_v1','trajectory_pilot_v2') else ref['kind']
        if (root,category) in work:raise IntegrityError('overlapping stage accounting work')
        work.add((root,category))
        for field in ('elapsed_ns','peak_rss_bytes'):
            if type(value[field]) is not int or value[field]<0:raise IntegrityError('invalid physical accounting')
        cost=value['elapsed_ns'];observed_peak=value['peak_rss_bytes']
        owner=value.get('execution_owner');operation_root=owner['artifact_root'] if owner else root
        if owner:expected_journals.add(owner['journal_origin'])
        roots.update((root,operation_root));peak=max(peak,observed_peak)
        version=value.get('finalization',{}).get('schema_version',1)
        if operation_root in root_versions and root_versions[operation_root]!=version:raise IntegrityError('mixed execution policies in one operation root')
        root_versions[operation_root]=version
        previous=root_elapsed.get(operation_root,0)
        if version==2:
            # Each new seal observes a cumulative prefix of this root's one
            # parent journal set. Multiple anchors cannot add that prefix twice.
            root_elapsed[operation_root]=max(previous,cost);elapsed+=max(0,cost-previous)
        else:
            elapsed+=cost;root_elapsed[operation_root]=previous+cost
        exact=exact and value['accounting_status']=='exact'
        for item in value.get('evidence',[]):verify_file(item)
    from .trajectory_execution_scope import _operation_accounting
    exact=exact and all(Path(path).is_file() for path in expected_journals)
    for root in root_elapsed:
        operations=_operation_accounting(root)
        elapsed+=max(0,operations['known_elapsed_ns']-root_elapsed[root])
        exact=exact and operations['accounting_complete']
    storage=0;files=set()
    for root in roots:
        for p in Path(root).rglob('*'):
            if p.is_symlink():raise IntegrityError('symlink in retained stage evidence')
            if p.is_file() and p.resolve() not in files:
                storage+=p.stat().st_size;files.add(p.resolve())
    return dict(prior_scientific_elapsed_ns=elapsed,prior_retained_artifact_bytes=storage,
                prior_peak_rss_bytes=peak,accounting_complete=exact)


ATTEMPT_KINDS={'trajectory_eta_controls_v1','trajectory_oracle_v1','trajectory_calibration_v1'}


def verify_producer_attempt(ref,configuration_hash,kind,pointer):
    return _verify_producer_attempt(ref,configuration_hash,kind,pointer)


def _verify_producer_attempt(ref,configuration_hash,kind,pointer,*,report_read=None):
    """Pure validation of the immutable pre-work boundary, closed by final seal."""
    path=verify_file(ref);pointer=(Path(pointer).resolve() if report_read is None else report_read.location(pointer))
    value=(_read(path,'trajectory_producer_attempt_v1') if report_read is None else report_read.envelope(ref,'trajectory_producer_attempt_v1'))
    expected=dict(schema_version=1,configuration_hash=configuration_hash,receipt_kind=kind,
                  pointer=str(pointer),accounting_status='lower_bound_until_final_seal')
    if (value!=expected or kind not in ATTEMPT_KINDS or
            path!=pointer.with_name(pointer.stem+'-attempt.json')):
        raise IntegrityError('producer attempt identity/path changed')
    return value


def begin_producer_attempt(config,pointer,kind):
    """Durable before discovery/scientific work; never reset an unfinished attempt.

    The lock makes the existence check plus immutable publication one operation.
    A final raw receipt and its validated seal are the only completion evidence.
    """
    from .artifacts import _locked
    from .runner import GateError
    config=validate_trajectory_config(config)
    from .execution_policy import require_trajectory_producer
    require_trajectory_producer(config)
    pointer=Path(pointer).resolve()
    if kind not in ATTEMPT_KINDS:raise ValueError('unknown scientific producer attempt')
    pointer.parent.mkdir(parents=True,exist_ok=True)
    path=pointer.with_name(pointer.stem+'-attempt.json')
    with _locked(path.with_suffix('.lock')):
        if path.exists():
            verify_producer_attempt(file_reference(path),digest(config),kind,pointer)
            raise GateError('unfinished producer attempt has unknown work; accounting lower_bound, no recomputation')
        value=dict(schema_version=1,configuration_hash=digest(config),receipt_kind=kind,
                   pointer=str(pointer),accounting_status='lower_bound_until_final_seal')
        _atomic_write(path,_envelope('trajectory_producer_attempt_v1',value),immutable=True)
    return file_reference(path)


def collect_trajectory_calibration(config):
    """Task8 safe producer: bracket Task5 collection and finalize its exact costs."""
    from .trajectory_config import validate_trajectory_config
    config=validate_trajectory_config(config)
    cached=_legacy_cached_stage(config,Path(config['artifact_root'])/'calibration.json','trajectory_calibration_v1')
    if cached is not None:return cached[0]
    from .trajectory_execution_scope import _open_stage_execution
    with _open_stage_execution(config,purpose="calibration",operation_kind="calibration") as execution:
        return _collect_calibration_in_execution(config,execution)


def _collect_calibration_in_execution(config,execution):
    config=execution.config
    pointer=Path(config['artifact_root'])/'calibration.json'
    if pointer.exists():
        ref=read_json(pointer);value,_=read_stage_receipt(ref,'trajectory_calibration_v1')
        if value['provenance']['configuration_hash']!=digest(config):raise IntegrityError('calibration config changed')
        return ref
    from .trajectory_profiles import _collect_trajectory_profiles_in_execution
    return _retain_calibration(config,_collect_trajectory_profiles_in_execution(config,execution),execution=execution)


def retain_trajectory_calibration(config,result):
    """Retain Task5's explicit collector result as cross-stage cost evidence."""
    return _retain_calibration(config,result)


def _retain_calibration(config,result,execution=None):
    config=validate_trajectory_config(config)
    from .execution_policy import require_trajectory_producer
    require_trajectory_producer(config)
    if not config['resources']['profiling']['enabled']:
        raise ValueError('only explicit calibration can publish a profiling cost receipt')
    calibration_suite=config['suite_ids'][0] if config['execution_scope']=='fixture' else 10000000
    if (result.get('kind')!='trajectory_calibration_v1' or result.get('claim_eligible') is not False
            or result['provenance']['configuration_hash']!=digest(config) or result['suite_id']!=calibration_suite
            or len(result['profiles'])!=38):
        raise IntegrityError('calibration identity/coverage differs')
    from .configuration import read_json
    protocol_path=Path(config['protocol_path'])
    if 'attempt' not in result:raise IntegrityError('calibration lacks a pre-collection attempt')
    verify_producer_attempt(result['attempt'],digest(config),'trajectory_calibration_v1',Path(config['artifact_root'])/'calibration.json')
    retained=dict(result,config=config,stage='calibration',artifact_root=str(Path(config['artifact_root']).resolve()),
        peak_rss_bytes=result['resource_gate']['peak_rss_bytes'],
        accounting_status='exact' if result['resource_gate']['accounting_complete'] else 'lower_bound',
        resource_passed=result['resource_gate']['status']=='passed',evidence=[file_reference(protocol_path)])
    pointer=Path(config['artifact_root'])/'calibration.json'
    prior={k:result['admission'][k] for k in ('prior_scientific_elapsed_ns','prior_retained_artifact_bytes','prior_peak_rss_bytes')}
    prior['accounting_complete']=True
    finalize_stage_receipt(config['artifact_root'],'trajectory_calibration_v1',retained,pointer,config=config,prior=prior,execution=execution)
    return read_json(pointer)


FINALIZED_KINDS={'trajectory_selection_v2','trajectory_pilot_v2','trajectory_stage_v1','trajectory_pilot_v1','trajectory_selection_v1',
                 'trajectory_calibration_v1','trajectory_inference_v1','trajectory_inference_v2','trajectory_eta_controls_v1','trajectory_oracle_v1'}


def finalize_stage_receipt(root,kind,value,pointer,*,config,prior=None,arrays=None,execution=None):
    """Publish large data first, then close its cost journal with a bounded seal.

    Returns a historical JOIN. The raw payload is immutable and its original
    elapsed_ns excludes this measured finalization and its terminal reserve.
    """
    import os
    from time import perf_counter_ns
    from .runner import _whole_peak,_storage_bytes,GateError
    config=validate_trajectory_config(config);root=Path(root);pointer=Path(pointer)
    if not pointer.exists():
        from .execution_policy import require_trajectory_producer
        require_trajectory_producer(config)
    root.mkdir(parents=True,exist_ok=True)
    if pointer.parent.resolve()!=root.resolve() or kind not in FINALIZED_KINDS:raise ValueError('invalid finalized stage destination/kind')
    if config['schema_version']==2:return _finalize_stage_v2(root,kind,value,pointer,config,execution,arrays)
    if pointer.exists():
        cached=read_stage_receipt(read_json(pointer),kind)[0]
        if cached['provenance']['configuration_hash']!=digest(config):raise IntegrityError('cached finalization configuration changed')
        return cached
    journal=root/(pointer.stem+'-finalization.jsonl')
    if journal.exists():raise GateError('interrupted stage finalization has unknown work; no orphan adoption')
    if execution is not None:
        execution.publication()
        value=dict(value,elapsed_ns=execution.local_prior_ns+execution.elapsed_ns,
            execution_owner=dict(operation_kind=execution.operation_kind,config=execution.config,artifact_root=str(execution.root),journal_origin=str(execution.journal),
                                 configuration_hash=execution.configuration_hash))
        prior=execution.prior
    started=perf_counter_ns()
    def append(event):
        with journal.open('ab') as stream:
            stream.write(canonical(event)+b'\n');stream.flush();os.fsync(stream.fileno())
    payload=dict(value,finalization_pointer=pointer.stem+'-admission.json')
    append(dict(kind='start',configuration_hash=digest(config),receipt_kind=kind,base_elapsed_ns=payload['elapsed_ns']))
    ref=publish_receipt(root,kind,payload,arrays);write_pointer(pointer,ref)
    prior=prior or dict(prior_scientific_elapsed_ns=0,prior_retained_artifact_bytes=0,prior_peak_rss_bytes=0,accounting_complete=True)
    peak=max(_whole_peak(),prior['prior_peak_rss_bytes'],payload.get('peak_rss_bytes',0),
             execution.observed_peak if execution is not None else 0);storage=_storage_bytes(root)+prior['prior_retained_artifact_bytes']
    memory=min(config['resources']['memory_budget_bytes'],execution.memory) if execution is not None else config['resources']['memory_budget_bytes']
    if 'memory_allowance_bytes' in payload:memory=min(memory,payload['memory_allowance_bytes'])
    observed=perf_counter_ns()-started
    elapsed=payload['elapsed_ns']+observed+10**9
    passed=(payload.get('resource_passed',payload.get('resource_gate',{}).get('status','passed')=='passed') and
        payload['accounting_status']=='exact' and prior['accounting_complete'] and peak<=memory and
        storage+65536<=config['resources']['storage_budget_bytes'] and
        elapsed+prior['prior_scientific_elapsed_ns']<=(execution.runtime_limit_ns if execution is not None else config['resources']['runtime_budget_seconds']*1e9))
    if execution is not None:execution.check_boundary('finalization')
    append(dict(kind='end',raw=ref,measured_finalization_ns=observed))
    seal=dict(schema_version=1,raw=ref,journal=file_reference(journal),configuration_hash=digest(config),
        resource_passed=bool(passed),accounting_status=payload['accounting_status'],
        measured_finalization_ns=observed,finalized_elapsed_ns=elapsed,peak_rss_bytes=peak,retained_bytes=storage,
        terminal_reserve_ns=10**9,terminal_reserve_bytes=65536,
        policy='large data and arrays published before measured finalization; bounded terminal seal')
    raw=_envelope('trajectory_stage_finalization_v1',seal)
    if len(raw)>65536:raise IntegrityError('final stage seal exceeds declared bound')
    _atomic_write(root/payload['finalization_pointer'],raw,immutable=True)
    # A rare slow/oversized final boundary cannot silently reuse optimistic admission.
    if perf_counter_ns()-started-observed>10**9 or _storage_bytes(root)+prior['prior_retained_artifact_bytes']>config['resources']['storage_budget_bytes']:
        _atomic_write(root/(payload['finalization_pointer']+'.overrun'),b'finalization allowance exceeded',immutable=True)
        raise GateError('stage finalization exceeded its declared terminal allowance')
    return read_stage_receipt(ref,kind)[0]


def _validate_stage_policy_payload(payload,config,kind,*,report_read=None):
    version=2 if kind in ('trajectory_inference_v2','trajectory_selection_v2','trajectory_pilot_v2') else 1
    if type(payload.get('schema_version')) is not int or payload['schema_version']!=version:
        raise IntegrityError('generic stage numerical payload version changed')
    if kind=='trajectory_inference_v2':_validate_inference_v2_payload(payload,{})
    if kind=='trajectory_selection_v2':
        from .trajectory_oracle import _audit_selection_v2
        _audit_selection_v2(payload,report_read=report_read)
    if kind=='trajectory_pilot_v2':
        from .trajectory_protocol import _validate_pilot_v2_payload
        _validate_pilot_v2_payload(payload,report_read=report_read)
    if payload.get('kind',kind)!=kind:raise IntegrityError('mixed stage payload kind')
    for key in ('config','search_config'):
        if key in payload and payload[key]!=config:raise IntegrityError('new stage cannot wrap capped or foreign configuration')
    if 'artifact_root' in payload and Path(payload['artifact_root']).resolve()!=Path(config['artifact_root']).resolve():
        raise IntegrityError('stage payload artifact root differs from owner')
    if 'claim_eligible' in payload and payload['claim_eligible'] is not False:
        raise IntegrityError('operational fixture stage cannot promote claim eligibility')
    if payload['accounting_status'] not in ('exact','lower_bound'):raise IntegrityError('unknown stage accounting status')
    if 'resource_passed' in payload and type(payload['resource_passed']) is not bool:raise IntegrityError('nonboolean stage resource outcome')


def _finalize_stage_v2(root,kind,value,pointer,config,execution,arrays):
    """Observed parent prefix, immutable journal snapshot, excluded terminal seal."""
    from .trajectory_profiles import resource_receipt,TERMINAL_EXCLUSION
    from .trajectory_execution_scope import _journal_accounting
    from .runner import GateError
    if execution is None:raise ValueError('results-first finalization requires an admitted operation owner')
    _validate_stage_policy_payload(value,config,kind)
    if root.resolve()!=execution.root:raise IntegrityError('new stage publication outside owned root')
    execution.fresh(config,execution.store);execution.publication()
    if kind in ('trajectory_pilot_v1','trajectory_selection_v1','trajectory_inference_v1'):
        raise ValueError('results-first statistical payload closed pending RF5/RF6 integration')
    if pointer.exists():return read_stage_receipt(read_json(pointer),kind)[0]
    journal=root/(pointer.stem+'-finalization.jsonl')
    if journal.exists():raise GateError('interrupted stage finalization has unknown work')
    base=execution.local_prior_ns+execution.elapsed_ns
    owner=dict(operation_kind=execution.operation_kind,config=config,artifact_root=str(root.resolve()),
        journal_origin=str(execution.journal),configuration_hash=digest(config))
    payload=dict(value,elapsed_ns=base,execution_owner=owner,finalization_pointer=pointer.stem+'-admission.json')
    _atomic_write(journal,canonical(dict(kind='start',configuration_hash=digest(config),receipt_kind=kind,base_elapsed_ns=base))+b'\n',immutable=True)
    ref=publish_receipt(root,kind,payload,arrays);write_pointer(pointer,ref)
    # Freeze exact journal prefixes and their unbounded index before the final
    # physical/time observation. Only this owner's final start remains open.
    snapshots=[]
    for path in sorted(root.glob('execution-*.jsonl')):
        raw=path.read_bytes();checked=raw
        if path==execution.journal:
            checked+=canonical(dict(kind='end',configuration_hash=digest(config),elapsed_ns=0))+b'\n'
        account=_journal_accounting(checked,digest(config))
        if not account['accounting_complete']:raise GateError('unknown parent operation tail')
        target=root/'trajectory_evidence'/('execution-'+digest(raw.decode())+'.jsonl')
        _atomic_write(target,raw,immutable=True)
        snapshots.append(dict(origin=str(path.resolve()),snapshot=file_reference(target)))
    index=dict(schema_version=1,kind='trajectory_operation_journal_index_v1',configuration_hash=digest(config),
        artifact_root=str(root.resolve()),current_journal=owner['journal_origin'],journals=snapshots,
        policy='exact journal prefixes; only current owner final start is observed open')
    index_path=root/'trajectory_evidence'/('operation-journals-'+digest(index)+'.json')
    _atomic_write(index_path,canonical(index),immutable=True)
    index_ref=file_reference(index_path);protocol_ref=file_reference(execution.protocol_path)
    gate=resource_receipt(config,root,execution.evidence['discovery'],elapsed_ns=execution.cumulative_ns,
        accounting_complete=payload['accounting_status']=='exact' and execution.prior['accounting_complete'],
        prior_peak_rss_bytes=max(execution.observed_peak,payload.get('peak_rss_bytes',0),execution.prior['prior_peak_rss_bytes']),
        resource_provision=execution.admission['resource_provision'])
    execution.check_boundary('finalization')
    current=execution.elapsed_ns;total=execution.local_prior_ns+current
    segments=dict(prior_operations_ns=execution.local_prior_ns,current_operation_ns=current)
    observed=total-base
    import os,hashlib
    end=canonical(dict(kind='end',raw=ref,measured_finalization_ns=observed))+b'\n'
    journal_ref=dict(path=str(journal.resolve()),sha256=hashlib.sha256(journal.read_bytes()+end).hexdigest())
    passed=bool(payload.get('resource_passed',True) and gate['status']=='passed')
    seal=dict(schema_version=2,raw=ref,journal=journal_ref,configuration_hash=digest(config),
        execution_policy=config['execution_policy'],resource_provision=execution.admission['resource_provision'],
        resource_gate=gate,resource_passed=passed,accounting_status=payload['accounting_status'],
        protocol=protocol_ref,operation_journal_index=index_ref,segments=segments,measured_finalization_ns=observed,finalized_elapsed_ns=total,
        peak_rss_bytes=gate['peak_rss_bytes'],retained_bytes=gate['storage_bytes'],
        terminal_reserve_bytes=65536,terminal_exclusion=TERMINAL_EXCLUSION)
    raw=_envelope('trajectory_stage_finalization_v2',seal)
    if len(end)+len(raw)>65536:raise IntegrityError('final stage journal end and seal exceed declared bound')
    with journal.open('ab') as stream:
        stream.write(end);stream.flush();os.fsync(stream.fileno())
    _atomic_write(root/payload['finalization_pointer'],raw,immutable=True)
    return read_stage_receipt(ref,kind)[0]


def _read_stage_v2(ref,payload,seal,root,*,report_read=None):
    from .trajectory_profiles import _validate_resource_receipt,TERMINAL_EXCLUSION
    from .trajectory_execution_scope import _journal_accounting
    from .resource_provision import _integer
    fields(seal,{'schema_version','raw','journal','configuration_hash','execution_policy','resource_provision','resource_gate',
        'resource_passed','accounting_status','protocol','operation_journal_index','segments','measured_finalization_ns','finalized_elapsed_ns',
        'peak_rss_bytes','retained_bytes','terminal_reserve_bytes','terminal_exclusion'},'stage finalization v2')
    owner=payload.get('execution_owner')
    if owner is None:raise IntegrityError('results-first stage requires execution owner')
    config=validate_trajectory_config(owner['config'])
    root=root.resolve() if report_read is None else report_read.location(root)
    if root!=Path(owner['artifact_root']) or root!=Path(config['artifact_root']).resolve():
        raise IntegrityError('stage receipt root differs from owner/provisioned root')
    _validate_stage_policy_payload(payload,config,ref['kind'],report_read=report_read)
    if (config['schema_version']!=2 or type(seal['schema_version']) is not int or seal['schema_version']!=2 or
        seal['configuration_hash']!=digest(config) or seal['execution_policy']!=config['execution_policy'] or
        seal['terminal_exclusion']!=TERMINAL_EXCLUSION or type(seal['terminal_reserve_bytes']) is not int or seal['terminal_reserve_bytes']!=65536 or
        seal['raw']!=ref or seal['accounting_status']!=payload['accounting_status']):raise IntegrityError('stage policy/config/raw binding changed')
    if ref['kind'] in ('trajectory_pilot_v1','trajectory_selection_v1','trajectory_inference_v1'):
        raise IntegrityError('new finalization cannot promote capped statistical payload')
    gate=_validate_resource_receipt(seal['resource_gate'],config,source_tree_hash=payload['provenance']['source_tree_hash'],report_read=report_read)
    if seal['resource_provision']!=gate['resource_provision']:raise IntegrityError('stage provision mismatch')
    from .trajectory_protocol import validate_protocol
    protocol=validate_protocol(read_json(verify_file(seal['protocol']))) if report_read is None else report_read.protocol(seal['protocol'])
    if (protocol['config']!=config or protocol['provenance']!=payload['provenance'] or protocol['resource_provision']!=seal['resource_provision']):
        raise IntegrityError('stage protocol authorization mismatch')
    if ref['kind']=='trajectory_inference_v2' and payload['protocol_hash']!=protocol['seal_hash']:
        raise IntegrityError('inference samples differ from finalized protocol authorization')
    if 'resource_gate' in payload:_validate_resource_receipt(payload['resource_gate'],config,source_tree_hash=payload['provenance']['source_tree_hash'],report_read=report_read)
    if ref['kind']=='trajectory_calibration_v1':
        expected_suite=config['suite_ids'][0] if config['execution_scope']=='fixture' else 10000000
        methods=[None]+[m['method_id'] for m in config['method_configs']]
        if (not config['resources']['profiling']['enabled'] or payload['suite_id']!=expected_suite or payload['claim_eligible'] is not False or
            len(payload['profiles'])!=38 or [p['method_id'] for p in payload['profiles']]!=methods*2 or
            [p['dimension'] for p in payload['profiles']]!=[2]*19+[8]*19):
            raise IntegrityError('calibration namespace/coverage changed')
    for key in ('measured_finalization_ns','finalized_elapsed_ns','peak_rss_bytes','retained_bytes'):_integer(seal[key],key)
    fields(seal['segments'],{'prior_operations_ns','current_operation_ns'},'observed parent segments')
    for key,val in seal['segments'].items():_integer(val,key)
    index_ref=seal['operation_journal_index']
    index_path=verify_file(index_ref) if report_read is None else report_read.location(index_ref['path'])
    index=read_json(index_path) if report_read is None else report_read.json(index_ref)
    fields(index,{'schema_version','kind','configuration_hash','artifact_root','current_journal','journals','policy'},'operation journal index')
    if (type(index['schema_version']) is not int or index['schema_version']!=1 or
        index['kind']!='trajectory_operation_journal_index_v1' or index['configuration_hash']!=digest(config) or
        index['artifact_root']!=str(root) or index['current_journal']!=owner['journal_origin'] or
        index['policy']!='exact journal prefixes; only current owner final start is observed open' or
        index_path!=root/'trajectory_evidence'/('operation-journals-'+digest(index)+'.json')):
        raise IntegrityError('operation journal index identity changed')
    if not isinstance(index['journals'],list) or not index['journals']:raise IntegrityError('missing operation journal snapshots')
    accounted=0;seen=set();current_seen=False
    for item in index['journals']:
        fields(item,{'origin','snapshot'},'operation journal index entry')
        origin=Path(item['origin'])
        if (origin.parent!=root or origin.name not in {'execution-'+k+'.jsonl' for k in
            ('phase','calibration','eta_controls','selection','suite','twins')} or str(origin) in seen):
            raise IntegrityError('foreign/duplicate operation journal origin')
        seen.add(str(origin));snapshot=item['snapshot']
        path=verify_file(snapshot) if report_read is None else report_read.location(snapshot['path'])
        raw=path.read_bytes() if report_read is None else report_read.bytes(snapshot)
        if path!=root/'trajectory_evidence'/('execution-'+digest(raw.decode())+'.jsonl'):
            raise IntegrityError('foreign operation journal snapshot')
        if item['origin']==index['current_journal']:
            current_seen=True
            # This is an observed prefix, not a claim that the physical owner
            # journal closed. Appending exactly one virtual end also rejects any
            # earlier unknown tail, or an already closed current snapshot.
            raw+=canonical(dict(kind='end',configuration_hash=digest(config),
                elapsed_ns=seal['segments']['current_operation_ns']))+b'\n'
        value=_journal_accounting(raw,digest(config))
        if not value['accounting_complete']:raise IntegrityError('unknown operation tail cannot be complete')
        accounted+=value['known_elapsed_ns']
    if not current_seen:raise IntegrityError('operation index lacks current observed prefix')
    journal=verify_file(seal['journal']) if report_read is None else report_read.location(seal['journal']['path'])
    if journal.parent!=root:raise IntegrityError('foreign finalization journal')
    raw=journal.read_bytes() if report_read is None else report_read.bytes(seal['journal'])
    import json
    events=[json.loads(line) for line in raw.splitlines()]
    seal_path=root/payload['finalization_pointer']
    seal_raw=seal_path.read_bytes() if report_read is None else report_read.bytes(report_read.pin(seal_path))
    if (json.loads(seal_raw)!=json.loads(_envelope('trajectory_stage_finalization_v2',seal)) or
        len(events)!=2 or len(raw.splitlines(keepends=True)[-1])+len(seal_raw)>seal['terminal_reserve_bytes']):
        raise IntegrityError('stage terminal bytes exceed bound or differ from validated seal')
    expected=[dict(kind='start',configuration_hash=digest(config),receipt_kind=ref['kind'],base_elapsed_ns=payload['elapsed_ns']),
        dict(kind='end',raw=ref,measured_finalization_ns=seal['measured_finalization_ns'])]
    passed=bool(payload.get('resource_passed',True) and gate['status']=='passed')
    if (events!=expected or seal['finalized_elapsed_ns']!=accounted or accounted!=sum(seal['segments'].values()) or
        accounted!=payload['elapsed_ns']+seal['measured_finalization_ns'] or
        seal['peak_rss_bytes']!=gate['peak_rss_bytes'] or seal['retained_bytes']!=gate['storage_bytes'] or
        type(seal['resource_passed']) is not bool or seal['resource_passed']!=passed or
        gate['accounting_complete']!=(payload['accounting_status']=='exact')):
        raise IntegrityError('stage observed accounting/outcome changed')
    if report_read is not None:report_read.mark_nonreusable('results-first provision cold validation')
    return seal



def read_stage_receipt(ref,kind=None):
    return _read_stage_receipt(ref,kind)


def _read_stage_payload(ref,kind=None,*,report_read=None):
    return _read_stage_receipt(ref,kind,report_read=report_read)[0]


def _read_stage_receipt(ref,kind=None,*,report_read=None):
    """Pure raw+array+seal+journal closure, with measured final costs joined in."""
    import json
    payload,arrays=_read_receipt(ref,kind,report_read=report_read)
    if ref['kind'] not in FINALIZED_KINDS:raise IntegrityError('not a finalized scientific stage receipt')
    root=Path(ref['path']).parent.parent;name=payload.get('finalization_pointer')
    if 'execution_owner' in payload:
        owner=payload['execution_owner'];fields(owner,{'operation_kind','config','artifact_root','journal_origin','configuration_hash'},'stage execution owner')
        owner_config=validate_trajectory_config(owner['config'])
        if (owner['operation_kind'] not in ('phase','calibration','eta_controls','selection','suite','twins') or
                not Path(owner['artifact_root']).is_absolute() or '..' in Path(owner['artifact_root']).parts or
                owner['journal_origin']!=str(Path(owner['artifact_root'])/('execution-'+owner['operation_kind']+'.jsonl')) or
                owner['configuration_hash']!=payload['provenance']['configuration_hash'] or
                digest(owner_config)!=owner['configuration_hash'] or
                str(Path(owner_config['artifact_root']).resolve() if report_read is None else report_read.location(owner_config['artifact_root']))!=owner['artifact_root']):
            raise IntegrityError('stage execution ownership changed')
        config=payload.get('config',payload.get('search_config'))
        if config is not None and str(Path(config['artifact_root']).resolve() if report_read is None else report_read.location(config['artifact_root']))!=owner['artifact_root']:
            raise IntegrityError('stage execution owner differs from configuration root')
    if not isinstance(name,str) or Path(name).name!=name:raise IntegrityError('invalid finalization pointer')
    if ref['kind'] in ATTEMPT_KINDS:
        if 'attempt' not in payload:raise IntegrityError('scientific producer lacks pre-work attempt')
        config_hash=payload.get('configuration_hash',payload.get('provenance',{}).get('configuration_hash'))
        attempt=(_read(verify_file(payload['attempt']),'trajectory_producer_attempt_v1') if report_read is None else report_read.envelope(payload['attempt'],'trajectory_producer_attempt_v1'))
        pointer=Path(attempt['pointer'])
        if pointer.parent!=root or pointer.stem+'-admission.json'!=name:
            raise IntegrityError('attempt points outside finalized receipt')
        _verify_producer_attempt(payload['attempt'],config_hash,ref['kind'],pointer,report_read=report_read)
    seal_path=root/name
    if not seal_path.exists() or (root/(name+'.overrun')).exists():raise IntegrityError('stage lacks completed bounded finalization')
    if report_read is not None:report_read.absent(root/(name+'.overrun'))
    new=payload.get('execution_owner',{}).get('config',{}).get('schema_version')==2
    seal_kind='trajectory_stage_finalization_v2' if new else 'trajectory_stage_finalization_v1'
    seal=(_read(seal_path,seal_kind) if report_read is None else report_read.envelope(report_read.pin(seal_path),seal_kind))
    if new:
        _read_stage_v2(ref,payload,seal,root,report_read=report_read)
        joined=dict(payload,finalization=seal,elapsed_ns=seal['finalized_elapsed_ns'],peak_rss_bytes=seal['peak_rss_bytes'],resource_passed=seal['resource_passed'])
        if 'controller_elapsed_ns' in joined:joined['controller_elapsed_ns']+=seal['measured_finalization_ns']
        if not seal['resource_passed']:
            for key in ('passed','primary_eligible','claim_eligible'):
                if key in joined:joined[key]=False
        return joined,arrays
    fields(seal,{'schema_version','raw','journal','configuration_hash','resource_passed','accounting_status',
        'measured_finalization_ns','finalized_elapsed_ns','peak_rss_bytes','retained_bytes',
        'terminal_reserve_ns','terminal_reserve_bytes','policy'},'stage finalization seal')
    if seal['schema_version']!=1 or type(seal['resource_passed']) is not bool:raise IntegrityError('invalid finalization schema/status')
    for field in ('measured_finalization_ns','finalized_elapsed_ns','peak_rss_bytes','retained_bytes'):
        if type(seal[field]) is not int or seal[field]<0:raise IntegrityError('invalid measured finalization cost')
    if seal['raw']!=ref:raise IntegrityError('final stage seal refers to different raw data')
    journal=verify_file(seal['journal'])
    if journal.parent.resolve()!=root.resolve():raise IntegrityError('stage finalization journal outside root')
    events=[json.loads(line) for line in (journal.read_text() if report_read is None else report_read.bytes(seal['journal']).decode()).splitlines()]
    if len(events)==2:
        fields(events[0],{'kind','configuration_hash','receipt_kind','base_elapsed_ns'},'finalization start')
        fields(events[1],{'kind','raw','measured_finalization_ns'},'finalization end')
    if (len(events)!=2 or events[0]['kind']!='start' or events[1]['kind']!='end'
            or events[0]['receipt_kind']!=ref['kind'] or events[1]['raw']!=ref
            or seal['accounting_status']!=payload['accounting_status']
            or events[0]['base_elapsed_ns']!=payload['elapsed_ns']
            or events[0]['configuration_hash']!=seal['configuration_hash']
            or events[1]['measured_finalization_ns']!=seal['measured_finalization_ns']
            or seal['terminal_reserve_ns']!=10**9 or seal['terminal_reserve_bytes']!=65536
            or seal['finalized_elapsed_ns']!=payload['elapsed_ns']+seal['measured_finalization_ns']+10**9):
        raise IntegrityError('stage finalization transaction/cost closure changed')
    joined=dict(payload,finalization=seal,elapsed_ns=seal['finalized_elapsed_ns'],peak_rss_bytes=seal['peak_rss_bytes'],
                resource_passed=seal['resource_passed'])
    if 'controller_elapsed_ns' in joined:
        joined['controller_elapsed_ns']+=seal['measured_finalization_ns'];joined['publication_reserve_ns']=10**9
    if not seal['resource_passed']:
        if 'passed' in joined:joined['passed']=False
        if 'primary_eligible' in joined:joined['primary_eligible']=False
        if 'claim_status' in joined:joined['claim_status']='resource_limited'
        if 'planning_status' in joined:joined['planning_status']='resource_limited'
    return joined,arrays


def finalization_references(refs):
    return _finalization_references(refs)


def _finalization_references(refs,*,report_read=None):
    """Freeze final seals/journals separately from their immutable raw receipts."""
    result=[];seen=set()
    for ref in refs:
        if ref is None or ref['sha256'] in seen or ref['kind'] not in FINALIZED_KINDS:continue
        seen.add(ref['sha256']);value=read_stage_receipt(ref)[0] if report_read is None else report_read.stage_payload(ref)
        root=Path(ref['path']).parent.parent
        for item in ((file_reference(root/value['finalization_pointer']) if report_read is None else report_read.pin(root/value['finalization_pointer'])),value['finalization']['journal']):
            if item not in result:result.append(item)
    return result


def suite_resource_measurements(snapshot,*,memory_budget):
    """Maximum measured suite cost, with external storage and prior suites removed."""
    previous=0;increments=[];times=[];allowances=[memory_budget]
    for suite in snapshot['suites']:
        receipt=suite['receipt'];external=receipt['admission'].get('prior_retained_artifact_bytes',0)
        local=receipt['finalization']['measured_storage_bytes']-external
        if local<0:raise IntegrityError('negative within-store retained byte measurement')
        increment=max(0,local-previous);previous=local
        increments.append(dict(suite_id=suite['suite_id'],store_bytes=local,increment_bytes=increment,
                               terminal_seal_allowance_bytes=receipt['receipt_allowance']['bytes']))
        times.append(receipt['finalized_elapsed_ns']+_receipt_elapsed_allowance(receipt))
        allowances.append(receipt['resource_gate']['memory_admission']['allowance_bytes'])
    return dict(measured_suite_bytes=max([0]+[r['increment_bytes']+r['terminal_seal_allowance_bytes'] for r in increments]),
                measured_suite_elapsed_ns=max([0]+times),memory_allowance_bytes=min(allowances),
                suite_storage_increments=increments)


def validate_inference_samples(payload,arrays,*,report_read=None):
    """Bind new numeric samples to exact scientific config/source/protocol."""
    from .trajectory_analysis import bootstrap_budget,bootstrap_spec
    from .trajectory_oracle import audit_resamples,_validate_results_first_endpoint_inputs
    from .bootstrap_samples import read_bootstrap_samples
    config=payload['config'];inference=payload['inference']
    if (payload.get('schema_version')!=2 or payload.get('kind')!='trajectory_inference_v2' or
            config.get('schema_version')!=2 or inference.get('schema_version')!=2 or arrays):
        raise IntegrityError('new inference cannot wrap legacy config/payload/arrays')
    if payload['provenance']['configuration_hash']!=digest(config):raise IntegrityError('inference configuration changed')
    if inference['effective_bootstrap_budget']!=bootstrap_budget(config):raise IntegrityError('inference budget differs from configuration')
    if type(inference['planned_n']) is not int or inference['planned_n']!=config['statistics']['fixed_n']:
        raise IntegrityError('inference fixed N changed')
    fields(payload['values'],{'primary','final_risk','D'},'inference values')
    _validate_results_first_endpoint_inputs(inference,payload['values'],planned_n=config['statistics']['fixed_n'],
        confidence=config['statistics']['confidence'])
    for name,entry in inference['endpoints'].items():
        boot=entry['bootstrap']
        if boot is None:continue
        memory=inference['effective_bootstrap_budget']['max_memory_bytes']
        saved=(read_bootstrap_samples(boot['samples'],memory_bytes=memory) if report_read is None else
               report_read.bootstrap_samples(boot['samples'],memory_bytes=memory))
        expected=dict(configuration_hash=digest(config),source_tree_hash=payload['provenance']['source_tree_hash'],
                      protocol_hash=payload['protocol_hash'],endpoint=name,rng_spec=bootstrap_spec(config,name))
        if saved.identity!=expected:raise IntegrityError('bootstrap scientific identity differs from inference')
        if not saved.root.is_relative_to(Path(config['artifact_root']).resolve()):raise IntegrityError('bootstrap samples outside scientific root')
        if boot['endpoint_mc_target']!=config['statistics']['h']/10:raise IntegrityError('bootstrap target changed')
    audit_resamples(inference,arrays,payload['values'])


_INFERENCE_V2_FIELDS={'schema_version','kind','protocol_hash','config','provenance','values','details','inference',
    'cost_tradeoff','evidence','claim_eligible','passed','claim_status','artifact_root','elapsed_ns',
    'peak_rss_bytes','accounting_status','resource_passed'}


def _validate_inference_v2_payload(payload,arrays,*,report_read=None):
    fields(payload,_INFERENCE_V2_FIELDS|({'execution_owner','finalization_pointer'} if 'execution_owner' in payload else set()),
           'results-first inference receipt')
    for key in ('passed','resource_passed','claim_eligible'):
        if type(payload[key]) is not bool:raise IntegrityError('inference receipt boolean field changed')
    expected=bool(payload['resource_passed'] and payload['inference']['claim_status'] in ('nonpositive','positive_pending_replication'))
    if (payload['claim_eligible'] is not False or payload['passed']!=expected or
            payload['claim_status']!=payload['inference']['claim_status']):raise IntegrityError('inference receipt summary differs from numeric payload')
    validate_inference_samples(payload,arrays,report_read=report_read)


def _legacy_cached_stage(config,pointer,kind):
    """Historical production cache only; a miss grants no producer admission."""
    config=validate_trajectory_config(config);pointer=Path(pointer)
    if config['schema_version']!=1 or config['execution_scope']!='production' or not pointer.exists():return None
    ref=read_json(pointer);value=read_stage_receipt(ref,kind)[0]
    if value['provenance']['configuration_hash']!=digest(config) or value.get('config',value.get('search_config',config))!=config:
        raise IntegrityError('historical cache configuration differs from request')
    return ref,value
