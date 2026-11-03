"""Immutable authority for a fresh, source-bound trajectory graph.

Stopped attempts are retained lineage only. No historical observation, elapsed
remainder, selected setting or mutable document grants new scientific authority.
"""
import copy
import hashlib
from pathlib import Path
from .artifacts import IntegrityError, _atomic_write
from .configuration import fields, read_json
from .provenance import canonical, digest, build_provenance, write_evidence
from .trajectory_config import validate_trajectory_config, SUITE_STARTS, PRIMARY_METHOD_IDS
from .trajectory_evidence import file_reference, verify_file, read_receipt, publish_receipt

KIND='trajectory_results_first_authorization_v1'
RULE='same_identity_append_only_provision_and_bootstrap_memory_v1'
ROLES=('calibration','eta_controls','selection','development','frontier','pilot','confirmatory')
CONTEXT_ROLES=('results_first_design','planning_contracts','resource_update_contracts','source_release')
FIELDS=set('schema_version kind allocation amendment run_id replication_id execution_scope fresh_root stage_roots initial_config provenance provenance_evidence execution_policy historical_inputs prior_storage_roots initial_resource_provision resource_update_rule'.split())
AMENDMENT_FIELDS=set('schema_version kind decision_id prior_decision_id prior_record_sha256 prior_link_encoding decision_records contextual_documents original_admission allocation run_id replication_id execution_scope fresh_root stage_roots initial_config_sha256 source_manifest source_tree_hash generator_hash dependencies_hash environment_hash execution_policy historical_inputs prior_storage_roots initial_resource_provision resource_update_rule scientific_execution_started'.split())


def _path(value):
    if type(value) is not str:raise IntegrityError('authority path must be canonical absolute text')
    path=Path(value)
    if not path.is_absolute() or '..' in path.parts or str(path)!=value:
        raise IntegrityError('authority path must be canonical absolute text')
    return path


def _ref(ref, *, kind=None):
    fields(ref,{'path','sha256'}|({'kind'} if kind else set()),'authority immutable reference')
    _path(ref['path'])
    sha=ref['sha256']
    if type(sha) is not str or len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha):raise IntegrityError('invalid immutable SHA256')
    if kind is not None and ref['kind']!=kind:raise IntegrityError('authority reference kind changed')
    return ref


def _json(ref,reader=None):
    _ref(ref)
    return read_json(verify_file(ref)) if reader is None else reader.json(ref,retain=True)


def _bytes(ref,reader=None):
    _ref(ref)
    return verify_file(ref).read_bytes() if reader is None else reader.bytes(ref)


def _receipt(ref,kind,reader=None):
    _ref(ref,kind=kind)
    return read_receipt(ref,kind)[0] if reader is None else reader.receipt_payload(ref,kind=kind)


def _allocation(ref,config,*,initial=False,reader=None):
    value=_receipt(ref,'trajectory_allocation_v1',reader)
    fields(value,{'schema_version','run_id','replication_id','allocated_replication_ids','policy'},'immutable allocation')
    if (type(value['schema_version']) is not int or value['schema_version']!=1 or
        any(type(value[k]) is not int or value[k]!=config[k] for k in ('run_id','replication_id')) or
        type(value['allocated_replication_ids']) is not list or
        any(type(v) is not int for v in value['allocated_replication_ids']) or
        value['allocated_replication_ids']!=list(range(len(value['allocated_replication_ids']))) or
        config['replication_id'] not in value['allocated_replication_ids'] or
        value['policy']!='immutable membership snapshot; live registry may append' or
        initial and value['allocated_replication_ids']!=[0]):raise IntegrityError('immutable allocation does not admit fresh identity')
    return value


def _roots(value):
    if type(value) is not list or not value:raise IntegrityError('prior storage roots require canonical directories')
    roots=[_path(v) for v in value]
    if len(set(roots))!=len(roots) or any(a!=b and a.is_relative_to(b) for a in roots for b in roots):
        raise IntegrityError('prior storage roots overlap')
    return roots


def _initial(config):
    config=validate_trajectory_config(config)
    root=_path(config['artifact_root'])
    if (config['schema_version']!=2 or config['replication_id']!=0 or config['replication']['is_replication'] or
        root.name!='calibration' or config['stage']!='development' or not config['resources']['profiling']['enabled'] or
        config['selection_binding']!=dict(receipt_path=None,receipt_sha256=None,selected_rates_hash=None) or
        config['protocol_path']!=str(root/'protocol.json')):raise IntegrityError('initial authority requires unselected calibration config')
    if config['execution_scope']=='production' and config['suite_ids']!=[10000000]:raise IntegrityError('dedicated calibration suite required')
    return config,root.parent


def _history(inputs,original_admission,*,reader=None):
    from .trajectory_report_inputs import _load_trajectory_report_inputs
    from .trajectory_protocol import _validate_protocol
    from .trajectory_unfinished import read_unfinished_stage
    from .trajectory_recovery import _read_execution_recovery
    if type(inputs) is not list or len(inputs)!=2 or inputs[0]==inputs[1]:raise IntegrityError('exactly two ordered stopped inputs required')
    histories=[]
    for ref in inputs:
        _ref(ref)
        if Path(ref['path']).name!='report-input.json':raise IntegrityError('historical input must be frozen report-input.json')
        _json(ref,reader)
        index,_,roots=_load_trajectory_report_inputs([Path(ref['path']).parent],report_read=reader)
        protocols=[_validate_protocol(_json(r,reader),report_read=reader) for s in index['stages'].values() for r in s['protocols']]
        attempts=[read_unfinished_stage(r) if reader is None else reader.unfinished(r).payload_copy()
            for s in index['stages'].values() if s['status'] in ('incomplete','failed') for r in s['attempts'] if r.get('kind')=='trajectory_unfinished_stage_v1']
        if not protocols or not attempts:raise IntegrityError('historical input lacks genuine stopped interruption')
        identity={(p['config']['run_id'],p['config']['replication_id']) for p in protocols}
        sources={p['provenance']['source_tree_hash'] for p in protocols}
        if len(identity)!=1 or next(iter(identity))[1]!=0 or len(sources)!=1:raise IntegrityError('mixed stopped identity/source')
        for attempt in attempts:
            if (attempt['accounting_complete'] is not False or attempt['claim_eligible'] is not False or
                attempt['config']['run_id']!=next(iter(identity))[0] or not attempt['unknown_boundaries']):
                raise IntegrityError('historical interruption was relabeled completed')
        histories.append(dict(index=index,roots=roots,protocols=protocols,identity=next(iter(identity)),source=next(iter(sources))))
    first,second=histories
    if first['identity']==second['identity'] or first['source']==second['source']:raise IntegrityError('stopped histories must be identity/source distinct')
    if any(p['admission']!=original_admission or p['kind']!='trajectory_protocol_v1' for p in first['protocols']):
        raise IntegrityError('first stopped history lacks original admission')
    recoveries=[]
    for protocol in second['protocols']:
        if protocol['kind']!='trajectory_protocol_v2':raise IntegrityError('second stopped history lacks corrected recovery')
        recovery=_read_execution_recovery(protocol['execution_recovery'],report_read=reader)
        if (recovery['original_admission']!=original_admission or recovery['previous_report_input']!=inputs[0] or
            (recovery['previous_run_id'],recovery['previous_replication_id'])!=first['identity'] or
            (recovery['run_id'],recovery['replication_id'])!=second['identity']):raise IntegrityError('original to corrected stopped lineage changed')
        recoveries.append(recovery)
    second['storage_paths']=[p for recovery in recoveries for p in recovery['prior_storage_roots']+recovery['standalone_storage_files']]
    return histories,recoveries


def _amendment(ref,config,allocation,inputs,prior_roots,*,reader=None):
    change=_json(ref,reader);fields(change,AMENDMENT_FIELDS,'results-first amendment')
    config,fresh=_initial(config);roots={role:str(fresh/role.replace('_','-')) for role in ROLES}
    fixed=dict(schema_version=1,kind='trajectory_results_first_amendment_v1',prior_link_encoding='canonical',
        scientific_execution_started=False,allocation=allocation,run_id=config['run_id'],replication_id=0,
        execution_scope=config['execution_scope'],fresh_root=str(fresh),stage_roots=roots,initial_config_sha256=digest(config),
        execution_policy=config['execution_policy'],historical_inputs=inputs,prior_storage_roots=prior_roots,resource_update_rule=RULE)
    if any(type(change[k]) is not type(v) or change[k]!=v for k,v in fixed.items()):raise IntegrityError('amendment authority/config bindings changed')
    if digest(_json(change['source_manifest'],reader))!=change['source_tree_hash']:raise IntegrityError('amendment source manifest changed')
    records=change['decision_records']
    if type(records) is not list or len(records)<7:raise IntegrityError('complete ordered TRAJ-001 through predecessor required')
    parsed=[];raws=[]
    for i,record in enumerate(records):
        raw=_bytes(record,reader)
        if raw.endswith((b'\n',b'\r')):raise IntegrityError('decision snapshot includes JSONL line ending')
        value=_json(record,reader);identifier=f'TRAJ-{i+1:03d}'
        if type(value.get('schema_version')) is not int or value['schema_version']!=1 or value.get('decision_id')!=identifier:
            raise IntegrityError('decision byte order/identity changed')
        if i:
            encoding='raw' if i==1 else 'canonical'
            expected=hashlib.sha256(raws[-1]).hexdigest() if encoding=='raw' else digest(parsed[-1])
            if (value.get('prior_decision_id')!=f'TRAJ-{i:03d}' or value.get('prior_record_sha256')!=expected or
                i>=3 and value.get('prior_link_encoding')!=encoding):raise IntegrityError('declared decision link encoding/hash changed')
        raws.append(raw);parsed.append(value)
    if (change['decision_id']!=f'TRAJ-{len(records)+1:03d}' or change['prior_decision_id']!=parsed[-1]['decision_id'] or
        change['prior_record_sha256']!=digest(parsed[-1])):raise IntegrityError('amendment must follow exact immutable predecessor')
    from .trajectory_evidence import _verify_admission_snapshot
    _verify_admission_snapshot(change['original_admission'],report_read=reader)
    admission=_receipt(change['original_admission'],'trajectory_admission_v1',reader)
    if len(admission['decisions'])!=4 or [_bytes(v['raw_record'],reader) for v in admission['decisions']]!=raws[:4]:
        raise IntegrityError('original admission does not bind the first four exact decision bytes')
    contexts=change['contextual_documents']
    if type(contexts) is not list or len(contexts)!=4:raise IntegrityError('four ordered reviewed contextual snapshots required')
    for role,item in zip(CONTEXT_ROLES,contexts):
        fields(item,{'role','reference'},'contextual snapshot')
        if item['role']!=role:raise IntegrityError('contextual snapshot role/order changed')
        _bytes(item['reference'],reader)  # Context is exact bytes, never recursive policy.
    histories,recoveries=_history(inputs,change['original_admission'],reader=reader)
    for recovery in recoveries:
        if ([_bytes(r,reader) for r in recovery['actual_decision_records']]!=raws[4:6] or
            _bytes(recovery['amendment'],reader)!=raws[6]):raise IntegrityError('TRAJ-005/006/007 recovery evidence differs from decision chain')
    if any(h['identity'][0]==config['run_id'] for h in histories):raise IntegrityError('fresh allocation reuses stopped run')
    prior=_roots(prior_roots)
    scientific=[_path(p['config']['artifact_root']) for h in histories for p in h['protocols']]
    if any(not any(_path(root).is_relative_to(p) for p in prior) for h in histories for root in h['roots']):
        raise IntegrityError('prior storage roots omit stopped scientific graph')
    if any(fresh.is_relative_to(old) or old.is_relative_to(fresh) for old in scientific):raise IntegrityError('fresh science overlaps stopped science')
    return change,histories


def _validate_payload(value,*,config,live=False,reader=None):
    fields(value,FIELDS,'results-first authorization')
    initial,fresh=_initial(value['initial_config']);_allocation(value['allocation'],initial,initial=True,reader=reader)
    fixed=dict(schema_version=1,kind=KIND,run_id=initial['run_id'],replication_id=0,execution_scope=initial['execution_scope'],
        fresh_root=str(fresh),stage_roots={role:str(fresh/role.replace('_','-')) for role in ROLES},
        execution_policy=initial['execution_policy'],resource_update_rule=RULE)
    if any(type(value[k]) is not type(v) or value[k]!=v for k,v in fixed.items()):raise IntegrityError('fresh authority identity/policy/root changed')
    change,histories=_amendment(value['amendment'],initial,value['allocation'],value['historical_inputs'],value['prior_storage_roots'],reader=reader)
    from .trajectory_protocol import _verify_provenance
    from .artifacts import _provenance
    _provenance(value['provenance']);_verify_provenance(value,live=live,report_read=reader)
    if value['provenance']['configuration_hash']!=digest(initial):raise IntegrityError('authority initial provenance/config mismatch')
    if any(change[k]!=value['provenance'][k] for k in ('source_tree_hash','generator_hash','dependencies_hash','environment_hash')):
        raise IntegrityError('amendment source/dependency/environment differs from authority')
    if any(h['source']==value['provenance']['source_tree_hash'] for h in histories):raise IntegrityError('fresh source must differ from stopped source')
    if value['initial_resource_provision']!=change['initial_resource_provision']:raise IntegrityError('initial provision differs from reviewed amendment')
    from .resource_provision import _read_resource_provision, _small_reference, _v2_shape
    # Version discrimination must precede inventory dispatch on both cold paths.
    # require_v2 selects acquisition limits/holds, not just a schema filter.
    _v2_shape(_small_reference(value['initial_resource_provision']))
    provision=_read_resource_provision(value['initial_resource_provision'],config=initial,live=live,require_v2=live,report_read=reader)
    if provision['schema_version']!=2 or provision['source_tree_hash']!=value['provenance']['source_tree_hash'] or provision['previous'] is not None:
        raise IntegrityError('initial provision requires exact fresh source and initial chain')
    coverage=[_path(p) for p in provision['storage_roots']]
    required=[fresh,*map(_path,value['prior_storage_roots']),_path(value['provenance_evidence']['path']),_path(value['allocation']['path']),
        _path(value['amendment']['path']),_path(change['source_manifest']['path'])]
    required += [_path(r['path']) for r in change['decision_records']+value['historical_inputs']+[c['reference'] for c in change['contextual_documents']]]
    required += [_path(ref['path']) for history in histories for ref in history['index']['references']]
    required += [_path(path) for history in histories for path in history.get('storage_paths',[])]
    if any(not any(p.is_relative_to(root) for root in coverage) for p in required):raise IntegrityError('initial provision omitted retained historical/admin/fresh storage coverage')
    _validate_role_config(value,config,reader=reader)
    if live:
        from .runner import _registry_admits
        _registry_admits(config)
    return value


def validate_results_first_authorization(ref, *, config, live=False, report_read=None):
    if live and report_read is not None:raise IntegrityError('cold authority reader cannot grant live admission')
    validate_trajectory_config(config)
    value=_receipt(ref,KIND,report_read)
    return _validate_payload(value,config=config,live=live,reader=report_read)


def prepare_results_first_authorization(config, *, allocation, historical_inputs, amendment, prior_storage_roots):
    config,fresh=_initial(config);_allocation(allocation,config,initial=True)
    from .execution_policy import require_trajectory_producer
    from .runner import _registry_admits
    require_trajectory_producer(config);_registry_admits(config)
    _role_suite_ids(config,'calibration')
    if any(not p.is_dir() for p in _roots(prior_storage_roots)):raise IntegrityError('prior storage directories missing')
    change,histories=_amendment(amendment,config,allocation,historical_inputs,prior_storage_roots)
    from .trajectory_protocol import _verify_live_source
    _verify_live_source(_json(change['source_manifest']))
    from .resource_provision import _require_resource_provision_v2
    provision=_require_resource_provision_v2(change['initial_resource_provision'],config=config,live=True)
    coverage=[_path(p) for p in provision['storage_roots']]
    required=[fresh,*map(_path,prior_storage_roots)]+[_path(r['path']) for r in
        [allocation,amendment,change['source_manifest'],*historical_inputs,*change['decision_records'],
         *[item['reference'] for item in change['contextual_documents']]]]
    required += [_path(ref['path']) for history in histories for ref in history['index']['references']]
    required += [_path(path) for history in histories for path in history.get('storage_paths',[])]
    if any(not any(p.is_relative_to(root) for root in coverage) for p in required):
        raise IntegrityError('initial provision omitted retained historical/admin/fresh storage coverage')
    pointer=fresh/'results-first-authorization'/'authorization.json'
    if pointer.exists():
        ref=read_json(pointer);value=validate_results_first_authorization(ref,config=config,live=True)
        if any(value[k]!=v for k,v in dict(allocation=allocation,historical_inputs=historical_inputs,amendment=amendment,prior_storage_roots=prior_storage_roots).items()):
            raise IntegrityError('immutable authorization already binds different inputs')
        return ref
    directory=pointer.parent
    if directory.exists() and any(directory.iterdir()):raise IntegrityError('partial authority publication retained; no automatic adoption')
    # Named prospective evidence only; arbitrary rows/markers/samples are never
    # excused merely because a directory also contains administrative metadata.
    from .resource_provision import _small_reference
    inventory=_small_reference(provision['inventory'])
    # These are the four typed metadata/backing children, never the inventory's
    # physical aliases. The full BI chain is validated before and after this
    # preparation check; its potentially large records remain opaque here.
    allowed={Path(r['path']) for r in [allocation,amendment,change['initial_resource_provision'],
        provision['inventory'],provision['measurement'],inventory['records']]}
    for path in fresh.rglob('*'):
        if path.is_symlink():raise IntegrityError('fresh preparation artifact cannot be a symlink')
        if not path.is_file():continue
        if path in allowed:continue
        if path==Path(config['artifact_root'])/'config.json' and read_json(path)==config:continue
        if path.parent.name=='provenance' and path.suffix=='.json' and path.stem==hashlib.sha256(path.read_bytes()).hexdigest():
            from .trajectory_protocol import _verify_provenance
            _verify_provenance(dict(provenance={k:change[k] for k in
                ('source_tree_hash','generator_hash','dependencies_hash','environment_hash')},provenance_evidence=file_reference(path)))
            continue
        raise IntegrityError('fresh root contains work or unnamed preparation artifact')
    provenance,evidence=build_provenance(config)
    directory.mkdir(parents=True,exist_ok=True)
    value=dict(schema_version=1,kind=KIND,allocation=allocation,amendment=amendment,run_id=config['run_id'],replication_id=0,
        execution_scope=config['execution_scope'],fresh_root=str(fresh),stage_roots=change['stage_roots'],initial_config=config,
        provenance=provenance,provenance_evidence=file_reference(write_evidence(directory,evidence)),execution_policy=config['execution_policy'],
        historical_inputs=historical_inputs,prior_storage_roots=prior_storage_roots,initial_resource_provision=change['initial_resource_provision'],resource_update_rule=RULE)
    _validate_payload(value,config=config,live=True)
    ref=publish_receipt(directory,KIND,value)
    _atomic_write(pointer,canonical(ref),immutable=True)
    return ref


def _role(value,config):
    root=config['artifact_root']
    if config['replication']['is_replication']:
        if root!=str(Path(value['fresh_root'])/f"confirmatory-replication-{config['replication_id']}"):
            raise IntegrityError('child requires deterministic independent root')
        return 'confirmatory'
    names=[name for name,path in value['stage_roots'].items() if path==root]
    if len(names)!=1:raise IntegrityError('configuration root is outside fresh role authority')
    return names[0]


def _role_suite_ids(initial,role,*,fixed_n=None):
    if role not in ROLES:raise IntegrityError('unknown fresh role')
    if initial['execution_scope']=='fixture':
        s=initial['suite_ids'][0];p,q=initial['statistics']['pilot']['suite_range']
        if initial['suite_ids']!=[s,s+1] or not 0<=p<=s or not s+7<=q<=6000000:
            raise IntegrityError('fixture authority lacks deterministic role-suite capacity')
        return dict(calibration=[s,s+1],eta_controls=[s+1,s+2],selection=[s+1,s+2],development=[s+1,s+2],
            frontier=[s+3,s+4],pilot=[p,p+1],confirmatory=[s+5,s+6])[role]
    if role=='calibration':return [10000000]
    stage=role if role in ('frontier','pilot','confirmatory') else 'development'
    n={'development':2,'frontier':4,'pilot':14,'confirmatory':fixed_n}[stage]
    if type(n) is not int or n<=0:raise IntegrityError('role requires resolved fixed N')
    return list(range(SUITE_STARTS[stage],SUITE_STARTS[stage]+n))


def _project_role(value,role,*,selection=None,fixed_n=None,reader=None):
    """Deterministic role projection; no input history contributes settings."""
    result=copy.deepcopy(value['initial_config']);fixture=result['execution_scope']=='fixture'
    root=Path(value['stage_roots'][role]);result.update(artifact_root=str(root),protocol_path=str(root/'protocol.json'))
    result['resources']['profiling']['enabled']=role=='calibration'
    stage=role if role in ('frontier','pilot','confirmatory') else 'development';result['stage']=stage
    result['suite_ids']=_role_suite_ids(result,role,fixed_n=fixed_n)
    if role in ('development','frontier','pilot','confirmatory'):
        if selection is None:raise IntegrityError('selected role requires fresh selection2')
        from .trajectory_evidence import read_stage_receipt
        selected=read_stage_receipt(selection,'trajectory_selection_v2')[0] if reader is None else reader.stage_payload(selection,kind='trajectory_selection_v2')
        result['selection_binding']=dict(receipt_path=selection['path'],receipt_sha256=selection['sha256'],selected_rates_hash=digest(selected['selected_methods']))
        result['method_configs']=copy.deepcopy(selected['selected_methods'])
    if stage in ('pilot','confirmatory'):
        methods={m['method_id']:m for m in result['method_configs']}
        result['method_configs']=[methods[k] for k in PRIMARY_METHOD_IDS]
    if stage=='confirmatory':result['statistics']['fixed_n']=fixed_n
    return result


def _validate_role_config(value,config,*,reader=None):
    config=validate_trajectory_config(config);role=_role(value,config)
    binding=config['selection_binding'];selection=None
    if binding['receipt_path'] is not None:
        selection=dict(path=binding['receipt_path'],sha256=binding['receipt_sha256'],kind='trajectory_selection_v2')
    expected=_project_role(value,role,selection=selection,fixed_n=config['statistics']['fixed_n'],reader=reader)
    if config['replication']['is_replication']:
        # Parent scientific equality is independently required by the protocol.
        metadata=dict(is_replication=True,parent_run_id=expected['run_id'],parent_replication_id=0,parent_configuration_hash=digest(expected))
        expected.update(replication_id=config['replication_id'],replication=metadata,
            artifact_root=config['artifact_root'],protocol_path=str(Path(config['artifact_root'])/'protocol.json'))
    if config!=expected:raise IntegrityError('configuration differs from deterministic fresh role projection')
    return role


def _validate_authority_protocol(protocol,*,live=False,reader=None,operation_kind=None):
    config=protocol['config'];ref=protocol['results_first_authorization']
    authority=validate_results_first_authorization(ref,config=config,live=live,report_read=reader)
    role=_validate_role_config(authority,config,reader=reader)
    from .trajectory_protocol import _verify_stage_source
    _verify_stage_source(protocol,authority['provenance'])
    if protocol['admission'] is not None:raise IntegrityError('new authority route requires null admission')
    if protocol['resource_provision'] is None:raise IntegrityError('explicit authority role requires its own config-bound provision')
    _allocation(protocol['allocation'],config,reader=reader)
    if config['replication']['is_replication']:
        # R87: a child needs the parent's six fresh anchors, then its exact
        # protected stage, inference3 and oracle. Their owned cumulative seals
        # must be deduplicated by operation identity, not added twice. RF7B owns
        # those strict readers/joins. No six-anchor-only child is admitted here.
        from .runner import GateError
        if protocol['allocation']==authority['allocation']:raise IntegrityError('child requires its own immutable allocation')
        raise GateError('explicit authority child lifecycle closed pending RF7B parent stage/inference3/oracle joins')
    elif protocol['allocation']!=authority['allocation']:raise IntegrityError('parent role allocation differs from root authority')
    if role=='calibration' and protocol['resource_provision']!=authority['initial_resource_provision']:
        raise IntegrityError('calibration initial provision differs from authority')
    expected_purpose='calibration' if role=='calibration' else 'selection' if role in ('eta_controls','selection') else 'study'
    if protocol['purpose']!=expected_purpose:raise IntegrityError('protocol purpose differs from fresh role')
    allowed={'calibration':{'calibration'},'eta_controls':{'eta_controls'},'selection':{'selection'},
        'development':{'phase'},'frontier':{'phase'},'pilot':{'phase'},'confirmatory':{'phase','inference','oracle'}}
    if operation_kind is not None and operation_kind not in allowed[role]:raise IntegrityError('operation differs from fresh role')
    order=list(ROLES);required=order[:order.index(role)]
    if len(protocol['prior_stages'])!=len(required):raise IntegrityError('fresh role requires exact ordered predecessor prefix')
    kinds=dict(calibration='trajectory_calibration_v1',eta_controls='trajectory_eta_controls_v1',selection='trajectory_selection_v2',
        development='trajectory_stage_v1',frontier='trajectory_stage_v1',pilot='trajectory_pilot_v2')
    from .trajectory_evidence import read_stage_receipt
    for index,(name,prior_ref) in enumerate(zip(required,protocol['prior_stages'])):
        if prior_ref['kind']!=kinds[name]:raise IntegrityError('fresh predecessor kind/order changed')
        prior=read_stage_receipt(prior_ref)[0] if reader is None else reader.stage_payload(prior_ref)
        if (prior['artifact_root']!=authority['stage_roots'][name] or prior.get('accounting_status')!='exact' or prior.get('resource_passed') is not True):
            raise IntegrityError('fresh predecessor root/accounting unresolved')
        _verify_stage_source(prior,authority['provenance'])
        pref=prior['finalization']['protocol']
        from .trajectory_protocol import _validate_protocol
        parent=_validate_protocol(_json(pref,reader),report_read=reader)
        if (parent['results_first_authorization']!=ref or parent['prior_stages']!=protocol['prior_stages'][:index]):
            raise IntegrityError('fresh predecessor ancestry differs from exact prefix')
    if role in ('development','frontier','pilot','confirmatory') and protocol['selection']!=protocol['prior_stages'][2]:
        raise IntegrityError('selected role does not bind fresh selection predecessor')
    if role=='confirmatory' and protocol['pilot']!=protocol['prior_stages'][-1]:raise IntegrityError('protected role does not bind final pilot2')
    return authority


def _retain_authority_closure(closure,ref):
    """Retain exact contextual bytes and BI's typed provision obligations."""
    reader=closure._report_read
    value=_receipt(ref,KIND,reader)
    change=_json(value['amendment'],reader)
    closure.resource_provision(value['initial_resource_provision'],config=value['initial_config'])
    closure.walk(change['original_admission'])
    from .trajectory_evidence import _admission_closure
    original,documents=_admission_closure(change['original_admission'],report_read=reader)
    contexts={}
    for raw,projected in original:
        contexts[_bytes(raw,reader)]=projected
    # Later records retain explicit immutable dependencies. Only document
    # resolutions validated by the original admission apply to old references.
    admission=_receipt(change['original_admission'],'trajectory_admission_v1',reader)
    resolutions={(item['original_document_path'],item['original_sha256']):item['immutable_snapshot']
        for decision in admission['decisions'] for item in decision['record'].get('historical_document_resolution',[])}
    def project(value):
        if isinstance(value,dict):
            if {'path','sha256'}<=set(value) and (value['path'],value['sha256']) in resolutions:
                return dict(value,**resolutions[(value['path'],value['sha256'])])
            return {k:project(v) for k,v in value.items()}
        if isinstance(value,list):return [project(v) for v in value]
        return value
    def contextual(reference,projected):
        key=(reference['path'],reference['sha256'])
        if key in closure._field_contexts or key in closure._record_contexts and closure._record_contexts[key]!=projected:
            raise IntegrityError('conflicting typed authority contextual bytes')
        closure._record_contexts[key]=projected
        closure._retain(reference);closure._pending_records.pop(key,None)
        closure.walk(projected,Path(reference['path']).parent)
    for reference in change['decision_records']:
        raw=_bytes(reference,reader)
        contextual(reference,contexts.get(raw,project(_json(reference,reader))))
    for item in change['contextual_documents']:
        # A reviewed document may contain examples, links or mutable locations;
        # none becomes a machine dependency merely by being in reviewed prose.
        contextual(item['reference'],{})
    projected={k:v for k,v in change.items() if k!='contextual_documents'}
    contextual(value['amendment'],projected)
    closure.walk(value['allocation']);closure.walk(value['provenance_evidence'])
    closure.walk(value['historical_inputs']);closure.walk(change['source_manifest'])
