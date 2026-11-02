"""Explicit, immutable report inputs and reference-only historical closure.

The builder is the only snapshot boundary. Readers never discover newer links,
producer completions or unreferenced files. Relative arrays are artifact-root
relative, including when the containing envelope lives in a nested namespace.
"""
import copy
from pathlib import Path

from .artifacts import IntegrityError, _atomic_write
from .configuration import fields, read_json
from .provenance import canonical, digest, file_hash
from .trajectory_evidence import (FINALIZED_KINDS, file_reference, verify_file,
    read_stage_receipt, finalization_references, finalized_suites)

INPUT_KIND = 'trajectory_report_input_v1'
REPORT_STAGES = ('calibration','selection','development','pilot','confirmatory',
                 'frontier','replication','inference','oracle','eta_controls')
STAGE_KINDS = {
    'calibration': {'trajectory_calibration_v1'}, 'selection': {'trajectory_selection_v1'},
    'development': {'trajectory_stage_v1'}, 'pilot': {'trajectory_pilot_v1'},
    'confirmatory': {'trajectory_stage_v1'}, 'frontier': {'trajectory_stage_v1'},
    'replication': {'trajectory_stage_v1'}, 'inference': {'trajectory_inference_v1'},
    'oracle': {'trajectory_oracle_v1'}, 'eta_controls': {'trajectory_eta_controls_v1'}}
NAMESPACES = {'trajectory_evidence','trajectory_tasks','trajectory_terminals',
              'trajectory_curves','trajectory_summary_indexes','suites','provenance',
              'admission_decisions','replications'}
INPUT_FIELDS = {'schema_version','kind','stages','protected_protocol','qualification_snapshot',
                'controls','controls_reason','references','canonical_roots','finalizations'}
FIELD_REPORT_SIGNATURE = {'artifact_roots','references','outputs','figures_source_sha256',
                          'reporting_elapsed_ns','reporting_cost_boundary'}


def _absolute_reference(ref,root=None):
    path=Path(ref['path'])
    if not path.is_absolute():
        if root is None or '..' in path.parts:raise IntegrityError('unanchored relative evidence')
        path=Path(root).resolve()/path
    return dict(path=str(path.absolute()),sha256=ref['sha256'])


def _evidence_value(path,root=None):
    if path.suffix not in ('.json','.jsonl') and not path.name.endswith('.json.previous'):return None,root
    namespace_root=path.parent.parent if path.parent.name in NAMESPACES else Path(root) if root is not None else path.parent
    if path.suffix=='.jsonl':
        import json
        value=[json.loads(line) for line in path.read_text().splitlines()]
    else:value=read_json(path)
    if isinstance(value,dict) and value.get('kind')=='trajectory_terminal_row':namespace_root=path.parent
    return value,namespace_root


def validate_stages(stages):
    from .trajectory_unfinished import read_operation_accounting
    fields(stages, set(REPORT_STAGES), 'report stages')
    for stage, entry in stages.items():
        fields(entry, {'status','reason','receipts','protocols','attempts'}, 'report stage')
        if entry['status'] not in ('completed','failed','incomplete','not_run'):
            raise ValueError('unknown report stage status')
        if not isinstance(entry['receipts'],list) or not isinstance(entry['protocols'],list):
            raise ValueError('explicit stage references required')
        if not isinstance(entry['attempts'],list):raise ValueError('explicit attempt references required')
        for ref in entry['attempts']:
            from .artifacts import _read
            from .trajectory_evidence import verify_producer_attempt
            if ref.get('kind')=='trajectory_operation_accounting_v1':
                owned=read_operation_accounting(ref)
                if not (any(p in entry['protocols'] for p in owned['protocols']) or
                        any(r in entry['receipts'] for r in owned['receipts'])):
                    raise IntegrityError('operation snapshot lacks explicit owning protocol')
                continue
            if ref.get('kind')=='trajectory_unfinished_stage_v1':
                from .trajectory_unfinished import read_unfinished_stage
                unfinished=read_unfinished_stage(ref)
                if unfinished['stage']!=stage or unfinished['protocol'] not in entry['protocols']:
                    raise IntegrityError('unfinished stage requires matching stage and explicit protocol')
                if entry['status']!='incomplete':raise IntegrityError('unfinished stage cannot certify completion')
                continue
            attempt=_read(verify_file(ref),'trajectory_producer_attempt_v1')
            if attempt['receipt_kind'] not in STAGE_KINDS[stage]:raise IntegrityError('attempt kind differs from stage')
            verify_producer_attempt(ref,attempt['configuration_hash'],attempt['receipt_kind'],attempt['pointer'])
        if entry['status'] == 'not_run' and (entry['receipts'] or entry['protocols'] or entry['attempts']):
            raise ValueError('not-run stage cannot carry executed evidence')
        if entry['status'] == 'completed':
            if entry['reason'] is not None or not entry['receipts']:
                raise ValueError('completed stage requires receipts and null reason')
        elif not isinstance(entry['reason'],str) or not entry['reason'].strip():
            raise ValueError('conditional stage requires a not-run/failure reason')
        if entry['status'] == 'failed' and not entry['receipts']:
            raise ValueError('failed stage requires retained failure evidence')
        for ref in entry['receipts']:
            if ref.get('kind') not in STAGE_KINDS[stage]:
                raise ValueError('receipt kind differs from report stage')
            value,_=read_stage_receipt(ref)
            config=value.get('config',value.get('search_config'))
            if config and stage in ('development','pilot','confirmatory','frontier','replication'):
                expected='confirmatory' if stage=='replication' else stage
                if config['stage']!=expected or config['replication']['is_replication']!=(stage=='replication'):
                    raise IntegrityError('stage configuration/replication identity mismatch')
        for ref in entry['protocols']:
            from .trajectory_protocol import validate_protocol
            validate_protocol(read_json(verify_file(ref)))


class EvidenceClosure:
    """Follow explicit file references only; never glob or adopt mutable state."""
    def __init__(self):
        self.references={}
        self.roots=set()
        self._pending_records={}
        self._record_contexts={}
        self._pending_field={}
        self._field_contexts={}

    def _retain(self,ref,root=None):
        plain=_absolute_reference(ref,root)
        path=verify_file(plain)
        if path.is_symlink():
            raise IntegrityError('symlink in evidence path')
        previous=self.references.get(str(path))
        if previous is not None:
            if previous!=plain:raise IntegrityError('conflicting evidence hashes')
            return path,True
        self.references[str(path)]=plain
        return path,False

    def file(self,ref,root=None):
        path,seen=self._retain(ref,root)
        if seen:return
        value,namespace_root=_evidence_value(path,root)
        if isinstance(value,dict) and FIELD_REPORT_SIGNATURE<=set(value):
            from .reporting import _retained_report_closure
            contextual,roots=_retained_report_closure(path,value)
            for member,context in contextual:
                key=(member['path'],member['sha256'])
                if (key in self._record_contexts or
                        key in self._field_contexts and self._field_contexts[key]!=context):
                    raise IntegrityError('conflicting typed FIELD report contexts')
                self._field_contexts[key]=context;self._retain(member)
                self._pending_field.pop(key,None)
            self.roots.update(roots)
            return
        if isinstance(value,dict) and {'payload','kind','sha256'}<=set(value):
            if value['sha256']!=digest(value['payload']):raise IntegrityError('evidence envelope hash mismatch')
        if isinstance(value,dict) and value.get('kind')=='trajectory_admission_v1':
            from .trajectory_evidence import _admission_closure
            contextual,documents=_admission_closure(dict(path=str(path),sha256=ref['sha256'],kind='trajectory_admission_v1'))
            # Flat frozen reference lists may visit these exact bytes before the
            # admission that explains them. Bind by path AND hash, never by ID.
            for record,projected in contextual:
                key=(record['path'],record['sha256'])
                if key in self._field_contexts or key in self._record_contexts and self._record_contexts[key]!=projected:
                    raise IntegrityError('conflicting typed admission record resolutions')
                self._record_contexts[key]=projected
                self._retain(record);self._pending_records.pop(key,None)
            for record,projected in contextual:self.walk(projected,Path(record['path']).parent)
            self.walk(documents,namespace_root)
            return
        if isinstance(value,dict) and isinstance(value.get('decision_id'),str) and value['decision_id'].startswith('TRAJ-'):
            # Recognition only defers traversal. Without verified typed context,
            # result() MUST traverse this ordinary JSON and all its dependencies.
            self._pending_records[(str(path),ref['sha256'])]=(value,namespace_root)
            return
        # Flat frozen lists can visit FIELD members before the manifest that
        # owns their interpretation. Recognition only defers: unowned files
        # still undergo ordinary traversal when result() finalizes the closure.
        field_candidate=(path.suffix=='.jsonl' or isinstance(value,dict) and (
            set(value)=={'schema_version','references'} or 'source_limitations' in value or
            value.get('kind') in ('manifest','suite','checkpoint') and
            value.get('payload',{}).get('row_schema') is None))
        if field_candidate:
            self._pending_field[(str(path),ref['sha256'])]=(value,namespace_root)
            return
        self.walk(value,namespace_root)

    def walk(self,value,root=None):
        if isinstance(value,dict):
            if {'path','sha256'}<=set(value):
                self.file(value,root)
                if value.get('kind')=='trajectory_unfinished_stage_v1':
                    from .trajectory_unfinished import read_unfinished_stage
                    self.roots.add(read_unfinished_stage(value)['artifact_root'])
                if value.get('kind') in FINALIZED_KINDS:
                    finalizations=finalization_references([value])
                    # The validated receipt namespace owns this storage root;
                    # arbitrary payload artifact_root fields do not define it.
                    self.roots.add(str(Path(value['path']).parent.parent.resolve()))
                    for ref in finalizations:self.file(ref)
                return
            if value.get('kind') in ('trajectory_protocol_v1','trajectory_protocol_v2'):
                from .trajectory_protocol import validate_protocol
                validate_protocol(value)
            config=value.get('config',value.get('search_config'))
            if isinstance(config,dict) and config.get('kind')=='trajectory_config_v1':
                self.roots.add(str(Path(config['artifact_root']).resolve()))
            for child in value.values():self.walk(child,root)
        elif isinstance(value,list):
            for child in value:self.walk(child,root)

    def _deferred_order(self):
        """Tentatively order parents before children, without granting authority.

        An owner's declared edges put it before its contextual members even
        when ordinary deferred wrappers lead to that owner. Only result()'s
        authoritative walk can make a planned descendant pending or install a
        context; citations suppressed by a verified owner never become work.
        """
        pending={**self._pending_records,**self._pending_field};seen=set();order=[]
        def visit(ref,root):
            try:plain=_absolute_reference(ref,root)
            except (TypeError,ValueError):return
            if not isinstance(plain['sha256'],str):return
            key=(plain['path'],plain['sha256'])
            if key in seen:return
            seen.add(key)
            if plain['path'] in self.references and key not in pending:return
            try:
                path=verify_file(plain)
                value,namespace_root=pending[key] if key in pending else _evidence_value(path,root)
            except (OSError,ValueError):
                # A prospective edge may be contextual. If it remains a real
                # dependency, normal traversal below must verify it and fail.
                order.append(key);return
            scan(value,namespace_root)
            if isinstance(value,dict) and FIELD_REPORT_SIGNATURE<=set(value) and isinstance(value['outputs'],dict):
                for relative,sha in value['outputs'].items():
                    visit(dict(path=str(path.parent/relative),sha256=sha),None)
            order.append(key)
        def scan(value,root):
            if isinstance(value,dict):
                if {'path','sha256'}<=set(value):visit(value,root)
                else:
                    for child in value.values():scan(child,root)
            elif isinstance(value,list):
                for child in value:scan(child,root)
        for key,(_,root) in pending.items():visit(dict(path=key[0],sha256=key[1]),root)
        return reversed(order)

    def result(self):
        while self._pending_records or self._pending_field:
            for key in self._deferred_order():
                pending=self._pending_records if key in self._pending_records else self._pending_field
                if key not in pending:continue
                value,root=pending.pop(key)
                verify_file(dict(path=key[0],sha256=key[1]))
                self.walk(value,root)
        return [self.references[k] for k in sorted(self.references)]


def stage_snapshot(value):
    """Only the receipt's finalized subset; later suites cannot fill old absences."""
    config=value['config']
    planned=value['planned_suite_ids'];missing=value['missing_suite_ids']
    present=[sid for sid in planned if sid not in missing]
    snapshot=finalized_suites(config,value['provenance'],suite_ids=present)
    if snapshot['missing_suite_ids']:raise IntegrityError('retained completed suite disappeared')
    snapshot.update(planned_suite_ids=planned,missing_suite_ids=missing)
    return snapshot


def collect_closure(index):
    validate_stages(index['stages'])
    closure=EvidenceClosure()
    for entry in index['stages'].values():
        closure.walk(entry)
        for ref in entry['receipts']:
            value,_=read_stage_receipt(ref)
            if ref['kind'] in ('trajectory_stage_v1','trajectory_pilot_v1'):
                for suite in stage_snapshot(value)['suites']:
                    closure.walk(suite['evidence'])
                    closure.walk(suite['rows'],Path(value['config']['artifact_root']))
    closure.walk(index['protected_protocol'])
    closure.walk(index['qualification_snapshot'])
    closure.walk(index['controls'])
    closure.walk(index['finalizations'])
    return closure.result(),sorted(closure.roots)


def _validate_index(index):
    fields(index,INPUT_FIELDS,'trajectory report input')
    if index['schema_version']!=1 or index['kind']!=INPUT_KIND:
        raise ValueError('unknown trajectory report input kind/version')
    if not isinstance(index['controls'],list):raise ValueError('controls require explicit references')
    if index['controls']!=index['stages']['eta_controls']['receipts']:
        raise IntegrityError('controls and eta stage references differ')
    if index['controls']:
        if index['controls_reason'] is not None:raise ValueError('retained controls require null absence reason')
    elif not isinstance(index['controls_reason'],str) or not index['controls_reason'].strip():
        raise ValueError('missing controls need an explicit reason')
    for ref in index['controls']:
        receipt,_=read_stage_receipt(ref,'trajectory_eta_controls_v1')
        if receipt['fixture_hash']!=digest(receipt['fixture']):raise IntegrityError('eta fixture changed')
    if index['protected_protocol'] is None:
        if index['qualification_snapshot'] is not None:raise ValueError('qualification requires protected protocol')
    elif index['qualification_snapshot'] is not None:
        from .trajectory_protocol import load_trajectory_inference
        protocol=read_json(verify_file(index['protected_protocol']))
        load_trajectory_inference(protocol,qualification_snapshot=index['qualification_snapshot'])
    validate_stages(index['stages'])
    all_refs=[r for e in index['stages'].values() for r in e['receipts']]
    if len({r['path'] for r in all_refs})!=len(all_refs):
        raise IntegrityError('duplicate stage receipt would duplicate observations or costs')
    inferences=index['stages']['inference']['receipts']
    if inferences and (index['protected_protocol'] is None or index['qualification_snapshot'] is None):
        raise IntegrityError('completed inference requires an explicit protected qualification snapshot')
    for ref in inferences:
        inferred,_=read_stage_receipt(ref,'trajectory_inference_v1')
        stage='replication' if inferred['config']['replication']['is_replication'] else 'confirmatory'
        executions=[read_stage_receipt(r)[0] for r in index['stages'][stage]['receipts']]
        if not any(v['config']==inferred['config'] and v['provenance']==inferred['provenance'] for v in executions):
            raise IntegrityError('completed inference lacks matching execution-stage cost evidence')
    protocol_refs=[r for e in index['stages'].values() for r in e['protocols']]
    if index['protected_protocol'] is not None:protocol_refs.append(index['protected_protocol'])
    protocols=[read_json(verify_file(r)) for r in protocol_refs]
    for protocol in protocols:
        for ref in protocol['prior_stages']+[protocol['selection'],protocol['pilot']]:
            if ref is not None and ref not in all_refs:
                raise IntegrityError('referenced prior stage is hidden from stage statuses')
    qualification=index['qualification_snapshot']
    if qualification is not None:
        retained=[qualification['parent_inference'],qualification['parent_oracle']]+[
            child[k] for child in qualification['children'] for k in ('inference','oracle')]
        for ref in retained:
            if ref is not None and ref not in all_refs:
                raise IntegrityError('completed qualification stage is hidden from stage statuses')
        if qualification['children'] and index['stages']['replication']['status']=='not_run':
            raise IntegrityError('linked replication stage cannot be labeled not_run')
    for ref in all_refs:
        value,_=read_stage_receipt(ref)
        config=value.get('config',value.get('search_config'))
        if config is not None and not any(p['config']==config and p['provenance']==value['provenance'] for p in protocols):
            raise IntegrityError('stage lacks explicit matching protocol/provenance evidence')
    from .trajectory_unfinished import read_operation_accounting
    for entry in index['stages'].values():
        owned=[read_operation_accounting(r) for r in entry['attempts'] if r.get('kind')=='trajectory_operation_accounting_v1']
        for snapshot in owned:
            if any(r not in all_refs for r in snapshot['receipts']) or any(p not in protocol_refs for p in snapshot['protocols']):
                raise IntegrityError('operation snapshot hides undeclared result/protocol ownership')
        for ref in entry['receipts']:
            value,_=read_stage_receipt(ref)
            if 'execution_owner' in value and not any(ref in v['receipts'] for v in owned):
                raise IntegrityError('outer operation accounting omitted from report')
    if index['qualification_snapshot'] is not None:
        parent=index['qualification_snapshot']['parent_inference']
        if parent not in index['stages']['inference']['receipts']:
            raise IntegrityError('protected inference stage is hidden')
        protocol=read_json(verify_file(index['protected_protocol']))
        executed=[read_stage_receipt(r)[0] for r in index['stages']['confirmatory']['receipts']]
        if not any(v['config']==protocol['config'] for v in executed):
            raise IntegrityError('protected execution stage is hidden')
    if index['finalizations']!=sorted(finalization_references(all_refs),key=lambda r:r['path']):
        raise IntegrityError('report stage finalization closure changed')
    canonical(index)


def build_trajectory_report_input(output,*,stages,protected_protocol=None,controls=None,controls_reason=None):
    """Publish once, returning {path,sha256}. Supply all ten explicit stage entries.

    Each entry is {status,reason,receipts,protocols,attempts}; attempts defaults to [].
    Status is completed, failed,
    incomplete or not_run. Raw receipt refs include kind; protocol refs are plain
    path/hash refs. Completed inference triggers ONE full qualification snapshot.
    Future completions require a new input directory and a new report.
    """
    output=Path(output)
    if output.exists() or output.is_symlink():raise IntegrityError('report input is immutable; use a new index/root')
    stages=copy.deepcopy(stages)
    for entry in stages.values():entry.setdefault('attempts',[])
    explicit=[r for e in stages.values() for r in e['receipts']]
    if len({r['path'] for r in explicit})!=len(explicit):raise IntegrityError('duplicate stage receipt')
    from .trajectory_unfinished import _capture_operation_accounting
    _capture_operation_accounting(output,stages)
    snapshot=None
    if protected_protocol is not None and stages['inference']['receipts']:
        from .trajectory_protocol import load_trajectory_inference
        protocol=read_json(verify_file(protected_protocol))
        snapshot=load_trajectory_inference(protocol)['replication_snapshot']
        if snapshot['parent_inference'] not in stages['inference']['receipts']:
            raise IntegrityError('explicit inference does not match protected snapshot')
    refs=[r for entry in stages.values() for r in entry['receipts']]
    index=dict(schema_version=1,kind=INPUT_KIND,stages=copy.deepcopy(stages),
        protected_protocol=copy.deepcopy(protected_protocol),qualification_snapshot=snapshot,
        controls=copy.deepcopy(controls or []),controls_reason=controls_reason,
        references=[],canonical_roots=[],finalizations=sorted(finalization_references(refs),key=lambda r:r['path']))
    _validate_index(index)
    # Capture-time bounded omission check only. Frozen readers never look here.
    for entry in stages.values():
        for ref in entry['protocols']:
            protocol=read_json(verify_file(ref));config=protocol['config'];root=Path(config['artifact_root'])
            if entry['status']=='incomplete' and (root/'stage-start.json').exists():
                from .trajectory_unfinished import read_unfinished_stage
                frozen=[read_unfinished_stage(r) for r in entry['attempts'] if r.get('kind')=='trajectory_unfinished_stage_v1']
                if not any(v['protocol']==ref for v in frozen):
                    raise IntegrityError('unfinished stage marker omitted from report accounting')
    index['references'],index['canonical_roots']=collect_closure(index)
    # Publishing an index must not overwrite any scientific tree or inode.
    protect_output(output.parent,index['references'],index['canonical_roots'],[output.name])
    output.parent.mkdir(parents=True,exist_ok=True)
    _atomic_write(output,canonical(index),immutable=True)
    return file_reference(output)


def load_trajectory_report_inputs(roots):
    if len(roots)!=1:raise ValueError('one complete trajectory report index required; link all stages in it')
    path=Path(roots[0])/'report-input.json'
    index=read_json(path)
    # Check frozen hashes before historical loaders read any transitive data.
    for ref in index.get('references',[]):verify_file(ref)
    _validate_index(index)
    refs,canonical_roots=collect_closure(index)
    if refs!=index['references'] or canonical_roots!=index['canonical_roots']:
        raise IntegrityError('immutable report input closure changed')
    return index,sorted(refs+[file_reference(path)],key=lambda r:r['path']),canonical_roots


def protect_output(output,references,roots,relative_paths):
    output=Path(output)
    paths=[output]+[output/name for name in relative_paths]
    retained={Path(r['path']).resolve() for r in references}
    inodes={(p.stat().st_dev,p.stat().st_ino) for p in retained}
    for path in paths:
        if any(p.is_symlink() for p in (path,*path.parents) if p==output or p.is_relative_to(output)):
            raise IntegrityError('report output contains a symlink')
        resolved=path.resolve()
        if any(resolved.is_relative_to(Path(root)) for root in roots):
            raise ValueError('report output must be outside canonical evidence roots')
        if resolved in retained or path.exists() and (path.stat().st_dev,path.stat().st_ino) in inodes:
            raise IntegrityError('report output aliases consumed evidence')
