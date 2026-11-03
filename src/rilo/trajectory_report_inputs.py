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
    'calibration': {'trajectory_calibration_v1'}, 'selection': {'trajectory_selection_v1','trajectory_selection_v2'},
    'development': {'trajectory_stage_v1'}, 'pilot': {'trajectory_pilot_v1','trajectory_pilot_v2'},
    'confirmatory': {'trajectory_stage_v1'}, 'frontier': {'trajectory_stage_v1'},
    'replication': {'trajectory_stage_v1'}, 'inference': {'trajectory_inference_v1','trajectory_inference_v2'},
    'oracle': {'trajectory_oracle_v1'}, 'eta_controls': {'trajectory_eta_controls_v1'}}
NAMESPACES = {'trajectory_evidence','trajectory_tasks','trajectory_terminals',
              'trajectory_curves','trajectory_summary_indexes','suites','provenance',
              'admission_decisions','replications'}
INPUT_FIELDS = {'schema_version','kind','stages','protected_protocol','qualification_snapshot',
                'controls','controls_reason','references','canonical_roots','finalizations'}
FIELD_REPORT_SIGNATURE = {'artifact_roots','references','outputs','figures_source_sha256',
                          'reporting_elapsed_ns','reporting_cost_boundary'}


def _absolute_reference(ref,root=None,*,report_read=None):
    path=Path(ref['path'])
    if not path.is_absolute():
        if root is None or '..' in path.parts:raise IntegrityError('unanchored relative evidence')
        path=(Path(root).resolve() if report_read is None else report_read.location(root))/path
    return dict(path=str(path.absolute()),sha256=ref['sha256'])


def _evidence_value(path,root=None,*,report_read=None,ref=None):
    if path.suffix not in ('.json','.jsonl') and not path.name.endswith('.json.previous'):return None,root
    namespace_root=path.parent.parent if path.parent.name in NAMESPACES else Path(root) if root is not None else path.parent
    if path.suffix=='.jsonl':
        import json
        value=[json.loads(line) for line in (path.read_text() if report_read is None else report_read.bytes(ref).decode()).splitlines()]
    else:value=read_json(path) if report_read is None else report_read.json(ref)
    if isinstance(value,dict) and value.get('kind')=='trajectory_terminal_row':namespace_root=path.parent
    return value,namespace_root


def validate_stages(stages):
    return _validate_stages(stages)


def _validate_stages(stages,*,report_read=None):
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
            from .trajectory_evidence import _verify_producer_attempt
            if ref.get('kind')=='trajectory_operation_accounting_v1':
                owned=read_operation_accounting(ref) if report_read is None else report_read.operation(ref)
                if not (any(p in entry['protocols'] for p in owned['protocols']) or
                        any(r in entry['receipts'] for r in owned['receipts'])):
                    raise IntegrityError('operation snapshot lacks explicit owning protocol')
                continue
            if ref.get('kind')=='trajectory_unfinished_stage_v1':
                from .trajectory_unfinished import read_unfinished_stage
                unfinished=read_unfinished_stage(ref) if report_read is None else report_read.unfinished(ref).payload_copy()
                if unfinished['stage']!=stage or unfinished['protocol'] not in entry['protocols']:
                    raise IntegrityError('unfinished stage requires matching stage and explicit protocol')
                if entry['status']!='incomplete':raise IntegrityError('unfinished stage cannot certify completion')
                continue
            attempt=(_read(verify_file(ref),'trajectory_producer_attempt_v1') if report_read is None else report_read.envelope(ref,'trajectory_producer_attempt_v1'))
            if attempt['receipt_kind'] not in STAGE_KINDS[stage]:raise IntegrityError('attempt kind differs from stage')
            _verify_producer_attempt(ref,attempt['configuration_hash'],attempt['receipt_kind'],attempt['pointer'],report_read=report_read)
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
            value=read_stage_receipt(ref)[0] if report_read is None else report_read.stage_payload(ref)
            config=value.get('config',value.get('search_config'))
            if config and stage in ('development','pilot','confirmatory','frontier','replication'):
                expected='confirmatory' if stage=='replication' else stage
                if config['stage']!=expected or config['replication']['is_replication']!=(stage=='replication'):
                    raise IntegrityError('stage configuration/replication identity mismatch')
        for ref in entry['protocols']:
            from .trajectory_protocol import validate_protocol
            validate_protocol(read_json(verify_file(ref))) if report_read is None else report_read.protocol(ref)


class EvidenceClosure:
    """Follow explicit file references only; never glob or adopt mutable state."""
    def __init__(self,*,_report_read=None):
        if _report_read is not None:
            from .trajectory_report_read import _ReportReadScope
            if type(_report_read) is not _ReportReadScope:raise TypeError("invalid report read owner")
            _report_read._check()
        self._report_read=_report_read
        self.references={}
        self._bootstrap_roots={}
        from .trajectory_report_read import _ReportReadScope
        self._resource_read=_report_read if _report_read is not None else _ReportReadScope().__enter__()
        self._resource_inventories={};self._resource_provisions={}
        self.roots=set()
        self._pending_records={}
        self._record_contexts={}
        self._pending_field={}
        self._field_contexts={}

    def resource_inventory(self,ref):
        self._resource_read.resource_inventory(ref)
        key=(ref['path'],ref['sha256'])
        self._resource_inventories[key]=self._resource_read._resource_inventories[key]
        self._retain(ref)

    def resource_provision(self,ref,*,config):
        from .provenance import digest
        value=self._resource_read.resource_provision(ref,config=config)
        if value['kind']!='resource_provision_v2':self.file(ref);return
        key=(ref['path'],ref['sha256'],digest(config))
        self._resource_provisions[key]=self._resource_read._resource_provisions[key]
        self._retain(ref);self.resource_inventory(value['inventory'])

    def _prebind_resources(self,value,root=None):
        """Plan exact typed roots before a flat child can reach generic I/O.

        Recognition does not grant authority: candidate bytes are hash-checked,
        and complete typed validation must succeed before any mapping is kept.
        Ordinary/unowned files still take the unchanged generic traversal.
        """
        from .resource_provision import _small_reference,InventoryResourceError
        if isinstance(value,dict):
            if {'path','sha256'}<=set(value):
                ref=_absolute_reference(value,root,report_read=self._report_read)
                # Published typed declarations are JSON metadata. This is only
                # candidate scheduling, never a stream trust/validation bypass.
                if Path(ref['path']).suffix!='.json':return
                try:declaration=_small_reference(ref)
                except (ValueError,OSError,TypeError):return
                if not isinstance(declaration,dict):return
                if declaration.get('kind')=='resource_inventory_v2':
                    self._resource_read.resource_inventory(ref)
                elif declaration.get('kind')=='trajectory_results_first_authorization_v1':
                    # A complete tentative typed owner installs contextual byte
                    # semantics before a flat reference list visits documents.
                    # Reuse BI's atomic closure adoption; no path-only aliases.
                    candidate=EvidenceClosure()
                    candidate.file(dict(ref,kind=declaration['kind']))
                    self._adopt_view(candidate._validated_view())
                elif declaration.get('kind')=='trajectory_protocol_v3':
                    self._prebind_resources(declaration,root)
                return
            if value.get('kind')=='trajectory_protocol_v3' and value.get('resource_provision') is not None:
                from .trajectory_protocol import validate_protocol
                # Do not install ownership for a merely protocol-shaped object.
                validate_protocol(value)
                self._resource_read.resource_provision(value['resource_provision'],config=value['config'])
            for child in value.values():self._prebind_resources(child,root)
        elif isinstance(value,list):
            for child in value:self._prebind_resources(child,root)

    def _retain(self,ref,root=None):
        plain=_absolute_reference(ref,root,report_read=self._report_read)
        path=verify_file(plain) if self._report_read is None else Path(plain["path"])
        if self._report_read is not None:self._report_read.bytes(plain)
        if path.is_symlink():
            raise IntegrityError('symlink in evidence path')
        previous=self.references.get(str(path))
        if previous is not None:
            if previous!=plain:raise IntegrityError('conflicting evidence hashes')
            return path,True
        self.references[str(path)]=plain
        return path,False

    def file(self,ref,root=None):
        plain=_absolute_reference(ref,root,report_read=self._report_read)
        owner=self._resource_read._resource_reference(plain)
        if owner:
            import json
            kind,key,_=owner;bound=dict(path=key[0],sha256=key[1])
            if kind=='inventory':self.resource_inventory(bound)
            else:self.resource_provision(bound,config=json.loads(self._resource_read._resource_provisions[key][0]))
            return
        # An explicitly bound typed root need not have a generic JSON suffix.
        key=(plain['path'],plain['sha256'])
        if key in self._resource_read._resource_inventories:
            self.resource_inventory(plain);return
        for bound,entry in self._resource_read._resource_provisions.items():
            if bound[:2]==key:
                import json
                self.resource_provision(plain,config=json.loads(entry[0]));return
        path,seen=self._retain(ref,root)
        if seen:return
        value,namespace_root=_evidence_value(path,root,report_read=self._report_read,ref=_absolute_reference(ref,root,report_read=self._report_read))
        if isinstance(value,dict) and value.get('kind')=='resource_inventory_v2':
            self.resource_inventory(plain);return
        if isinstance(value,dict) and value.get('kind')=='resource_provision_v2':
            import json
            owners=[entry for key,entry in self._resource_read._resource_provisions.items() if key[:2]==(plain['path'],plain['sha256'])]
            if not owners:raise IntegrityError('resource provision lacks validated config owner')
            self.resource_provision(plain,config=json.loads(owners[0][0]));return
        if isinstance(value,dict) and value.get('kind')=='bootstrap_samples_v1':
            typed=dict(path=str(path),sha256=ref['sha256'],kind='bootstrap_samples_v1')
            from .bootstrap_samples import read_bootstrap_samples
            samples=(read_bootstrap_samples(typed,memory_bytes=67108864) if self._report_read is None else
                     self._report_read.bootstrap_samples(typed))
            self._bootstrap_roots[(typed['path'],typed['sha256'])]=typed
            self.roots.add(str(samples.root))
            return
        if isinstance(value,dict) and (FIELD_REPORT_SIGNATURE<=set(value) or value.get('kind')=='field_report_manifest_v2'):
            from .reporting import _retained_report_closure
            from dataclasses import replace
            try:
                contextual,roots,view=_retained_report_closure(path,value,report_read=self._report_read)
                view=replace(view,references=tuple(dict.fromkeys((*view.references,
                    *((member['path'],member['sha256']) for member,_ in contextual)))),
                    roots=tuple(sorted(roots)),
                    field_contexts=tuple(((member['path'],member['sha256']),context) for member,context in contextual))
                self._adopt_view(view)
            except BaseException:
                # This manifest was first retained by this attempt. A rejected
                # owner must be validated again if the caller retries it.
                self.references.pop(str(path),None)
                raise
            return
        if isinstance(value,dict) and value.get('kind') in ('trajectory_selection_v2','trajectory_pilot_v2','trajectory_pilot_check_v2','trajectory_pilot_extension_v1','trajectory_replication_links_v1','trajectory_qualification_snapshot_v2'):
            from .trajectory_evidence import _read_receipt
            _read_receipt(dict(path=str(path),sha256=ref['sha256'],kind=value['kind']),report_read=self._report_read)
        if isinstance(value,dict) and value.get('kind')=='trajectory_oracle_operation_v2':
            from .trajectory_oracle_operations import read_oracle_operation
            read_oracle_operation(dict(path=str(path),sha256=ref['sha256'],kind=value['kind']),report_read=self._report_read)
        if isinstance(value,dict) and {'payload','kind','sha256'}<=set(value):
            if value['sha256']!=digest(value['payload']):raise IntegrityError('evidence envelope hash mismatch')
        if isinstance(value,dict) and value.get('kind') in ('trajectory_completed_admission_v2','trajectory_completed_finalization_v2'):
            from .trajectories import load_completed_admission
            payload=value['payload']
            prefix='completed-admission-' if value['kind']=='trajectory_completed_admission_v2' else 'completed-finalization-'
            if path.name!=prefix+digest(payload['suite_key'])+'.json':
                raise IntegrityError('new completed receipt closure must own its canonical file')
            completed=load_completed_admission(path.parent,payload['suite_key'],payload['provenance'])
            validated=(completed['finalization'] if value['kind']=='trajectory_completed_finalization_v2' else
                {k:v for k,v in completed.items() if k not in ('finalization','finalized_elapsed_ns')})
            if payload!=validated:raise IntegrityError('traversed completed receipt differs from validated canonical payload')
            self.resource_provision(completed['resource_provision'],config=completed['config'])
            self._retain(ref,root)  # Recheck these exact traversed bytes after typed validation.
            if self._report_read is not None:self._report_read.mark_nonreusable('completed results-first suite cold validation')
            if completed['config']['stage']=='pilot' and completed['config']['schema_version']==2:
                # The containing typed check validates its immutable extension
                # authority before walking these physical completed-suite bytes.
                from .trajectory_evidence import _finalized_suites
                snapshot=_finalized_suites(completed['config'],payload['provenance'],[payload['suite_key']['suite_id']])
            else:snapshot=finalized_suites(completed['config'],payload['provenance'],suite_ids=[payload['suite_key']['suite_id']])
            self.walk(snapshot['suites'][0]['evidence'])
        if isinstance(value,dict) and value.get('kind')=='trajectory_stage_finalization_v2':
            raw=value['payload']['raw']
            stage=read_stage_receipt(raw)[0] if self._report_read is None else self._report_read.stage_payload(raw)
            if path!=Path(raw['path']).parent.parent/stage['finalization_pointer'] or value['payload']!=stage['finalization']:
                raise IntegrityError('new stage seal closure must own its exact canonical file/payload')
            self._retain(ref,root)
        if isinstance(value,dict) and value.get('kind')=='trajectory_results_first_authorization_v1':
            from .trajectory_results_first import _retain_authority_closure
            _retain_authority_closure(self,dict(path=str(path),sha256=ref['sha256'],kind=value['kind']))
            return
        if isinstance(value,dict) and value.get('kind')=='trajectory_admission_v1':
            from .trajectory_evidence import _admission_closure
            contextual,documents=_admission_closure(dict(path=str(path),sha256=ref['sha256'],kind='trajectory_admission_v1'),report_read=self._report_read)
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
        # New planning graphs validate in a tentative closure. Only a complete
        # graph may install resource registrations or seen references here.
        planning_kinds={'trajectory_results_first_authorization_v1','trajectory_selection_v2','trajectory_pilot_v2','trajectory_pilot_check_v2',
                        'trajectory_pilot_extension_v1','trajectory_replication_links_v1','trajectory_qualification_snapshot_v2'}
        typed=isinstance(value,dict) and {'path','sha256','kind'}<=set(value) and value['kind'] in planning_kinds
        snapshot=isinstance(value,dict) and value.get('kind')=='trajectory_qualification_snapshot_v2' and 'parent_protocol' in value
        if typed:
            plain=_absolute_reference(value,root,report_read=self._report_read)
            value=dict(value,path=plain['path'])
            if plain['path'] in self.references:
                # Preserve the ordinary same-reference cycle guard, while a
                # plain-first reference must still acquire typed semantics and
                # its finalized seal/journal obligations in the caller's read
                # context, using the same resolved path as the seen lookup.
                self._retain(value,root)
                from .trajectory_evidence import read_receipt,_finalization_references
                if self._report_read is None:read_receipt(value)
                else:self._report_read.receipt_payload(value)
                if value['kind'] in FINALIZED_KINDS:
                    for ref in _finalization_references([value],report_read=self._report_read):self.file(ref,root)
                return
        if typed or snapshot:
            candidate=EvidenceClosure()
            if typed:
                candidate.file(value,root)
                if value['kind'] in FINALIZED_KINDS:
                    for ref in finalization_references([value]):candidate.file(ref)
                    candidate.roots.add(str(Path(value['path']).parent.parent.resolve()))
            else:
                from .trajectory_protocol import _qualification_protocol,_validate_qualification_v2
                _validate_qualification_v2(_qualification_protocol(value['parent_protocol']),value)
                for child in value.values():candidate.walk(child,root)
            self._adopt_view(candidate._validated_view())
            return
        self._prebind_resources(value,root)
        if isinstance(value,dict):
            if {'path','sha256'}<=set(value):
                if self._report_read is not None and value.get('kind')=='trajectory_unfinished_stage_v1':
                    result=self._report_read.unfinished(value)
                    self._retain(value,root);self._merge_unfinished(result)
                    return
                self.file(value,root)
                if value.get('kind')=='trajectory_unfinished_stage_v1':
                    from .trajectory_unfinished import read_unfinished_stage
                    self.roots.add(read_unfinished_stage(value)['artifact_root'])
                if value.get('kind') in FINALIZED_KINDS:
                    from .trajectory_evidence import _finalization_references
                    finalizations=_finalization_references([value],report_read=self._report_read)
                    # The validated receipt namespace owns this storage root;
                    # arbitrary payload artifact_root fields do not define it.
                    self.roots.add(str(Path(value['path']).parent.parent.resolve()))
                    for ref in finalizations:self.file(ref)
                return
            if value.get('kind') in ('trajectory_protocol_v1','trajectory_protocol_v2','trajectory_protocol_v3'):
                from .trajectory_protocol import validate_protocol
                validate_protocol(value) if self._report_read is None else self._report_read.protocol(value)
            config=value.get('config',value.get('search_config'))
            if isinstance(config,dict) and config.get('kind') in ('trajectory_config_v1','trajectory_config_v2'):
                self.roots.add(str(Path(config['artifact_root']).resolve() if self._report_read is None else self._report_read.location(config['artifact_root'])))
            for child in value.values():self.walk(child,root)
        elif isinstance(value,list):
            for child in value:self.walk(child,root)

    def _deferred_order(self):
        """Tentatively order parents before children, without granting authority.

        An owner's declared edges put it before its contextual members even
        when ordinary deferred wrappers lead to that owner. Only result()'s
        authoritative walk can make a planned descendant pending or install a
        context; citations suppressed by a verified owner never become work.

        Planning uses cold reads: a contextual citation may disappear from the
        authoritative closure, so neither its bytes nor its path resolutions
        may enter an operation's dependency ledger or active proof frames.
        Actual adoption below still performs the full owned validation.
        """
        pending={**self._pending_records,**self._pending_field};seen=set();order=[]
        planned_resources=EvidenceClosure()
        def visit(ref,root):
            try:
                plain=_absolute_reference(ref,root)
            except (TypeError,ValueError):return
            if not isinstance(plain['sha256'],str):return
            key=(plain['path'],plain['sha256'])
            if key in seen:return
            seen.add(key)
            if plain['path'] in self.references and key not in pending:return
            try:
                if planned_resources._resource_read._resource_reference(plain):return
                path=verify_file(plain)
                value,namespace_root=pending[key] if key in pending else _evidence_value(path,root)
            except (OSError,ValueError):
                # A prospective edge may be contextual. If it remains a real
                # dependency, normal traversal below must verify it and fail.
                order.append(key);return
            scan(value,namespace_root)
            if isinstance(value,dict) and (FIELD_REPORT_SIGNATURE<=set(value) or value.get('kind')=='field_report_manifest_v2') and isinstance(value['outputs'],dict):
                for relative,sha in value['outputs'].items():
                    visit(dict(path=str(path.parent/relative),sha256=sha),None)
            order.append(key)
        def scan(value,root):
            try:planned_resources._prebind_resources(value,root)
            except (ValueError,OSError):pass  # Planning has no authority.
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
                ref=dict(path=key[0],sha256=key[1])
                verify_file(ref) if self._report_read is None else self._report_read.bytes(ref)
                self.walk(value,root)
        from .bootstrap_samples import read_bootstrap_samples
        for ref in self._bootstrap_roots.values():read_bootstrap_samples(ref,memory_bytes=67108864)
        import json
        for key,(config,memory,expected) in tuple(self._resource_provisions.items()):
            self._resource_read.resource_provision(dict(path=key[0],sha256=key[1]),config=json.loads(config),memory_bytes=memory)
            if self._resource_read._resource_provisions[key][2]!=expected:raise IntegrityError('resource provision identity changed')
        for key,(memory,expected,_) in tuple(self._resource_inventories.items()):
            self._resource_read.resource_inventory(dict(path=key[0],sha256=key[1]),memory_bytes=memory)
            if self._resource_read._resource_inventories[key][1]!=expected:raise IntegrityError('resource inventory identity changed')
        return [self.references[k] for k in sorted(self.references)]


    def _validated_view(self):
        from .trajectory_report_read import _ClosureView
        refs=self.result()
        return _ClosureView(tuple((r['path'],r['sha256']) for r in refs),tuple(sorted(self.roots)),
            tuple((key,canonical(value)) for key,value in sorted(self._record_contexts.items())),
            tuple(sorted(self._field_contexts.items())),tuple(sorted(self._bootstrap_roots)),
            tuple(sorted(self._resource_inventories.items())),tuple(sorted(self._resource_provisions.items())))

    def _merge_unfinished(self,result):
        view=result.closure_view()
        if result.proof is not None:self._report_read.recheck(result.proof)
        self._adopt_view(view)

    def _adopt_view(self,view):
        """Adopt a validated FIELD/nested view, including its contextual checks."""
        import json
        # Save only entries touched by this view. In particular, never expand
        # provision children or copy the enclosing generic dependency graph.
        missing=object()
        paths={path for path,_ in view.references}
        paths.update(key[0] for key,_ in (*view.resource_inventories,*view.resource_provisions))
        records={key for key,_ in view.record_contexts};fields={key for key,_ in view.field_contexts}
        touched=[(self.references,paths),(self._record_contexts,records),(self._pending_records,records),
            (self._field_contexts,fields),(self._pending_field,fields),
            (self._bootstrap_roots,view.bootstrap_roots),
            (self._resource_inventories,[key for key,_ in view.resource_inventories]),
            (self._resource_provisions,[key for key,_ in view.resource_provisions])]
        if self._report_read is not None:
            touched.append((self._report_read._bootstrap_roots,view.bootstrap_roots))
        prior=[(mapping,{key:mapping.get(key,missing) for key in keys}) for mapping,keys in touched]
        new_roots=set(view.roots)-self.roots
        with self._resource_read._resource_registration():
            try:
                self._merge_resources(view)
                for key,raw in view.record_contexts:
                    projected=json.loads(raw)
                    if key in self._field_contexts or key in self._record_contexts and self._record_contexts[key]!=projected:
                        raise IntegrityError('conflicting typed admission record resolutions')
                    self._record_contexts[key]=projected;self._pending_records.pop(key,None)
                for key,context in view.field_contexts:
                    if key in self._record_contexts or key in self._field_contexts and self._field_contexts[key]!=context:
                        raise IntegrityError('conflicting typed FIELD report contexts')
                    self._field_contexts[key]=context;self._pending_field.pop(key,None)
                for path,sha in view.references:self._retain(dict(path=path,sha256=sha))
                for path,sha in view.bootstrap_roots:
                    ref=dict(path=path,sha256=sha,kind='bootstrap_samples_v1')
                    self._bootstrap_roots[(path,sha)]=ref
                    self._report_read.bootstrap_samples(ref)
                self.roots.update(view.roots)
            except BaseException:
                for mapping,entries in prior:
                    for key,value in entries.items():
                        if value is missing:mapping.pop(key,None)
                        else:mapping[key]=value
                self.roots.difference_update(new_roots)
                raise

    def _merge_resources(self,view):
        """Adopt successful tentative FIELD/nested roots with exact identity replay."""
        import json
        inventories=dict(self._resource_inventories);provisions=dict(self._resource_provisions)
        roots={key[0] for key,_ in (*view.resource_inventories,*view.resource_provisions)}
        prior_refs={path:self.references.get(path) for path in roots}
        with self._resource_read._resource_registration():
            try:
                for key,(config,memory,expected) in view.resource_provisions:
                    config=json.loads(config)
                    if digest(config)!=key[2]:raise IntegrityError('merged resource config identity changed')
                    ref=dict(path=key[0],sha256=key[1])
                    value=self._resource_read._resource_provision(ref,config=config,memory_bytes=memory,expected=expected)
                    inventory=value['inventory']
                    if (inventory['path'],inventory['sha256']) not in dict(view.resource_inventories):
                        raise IntegrityError('merged resource chain omits current descriptor')
                    self.resource_provision(ref,config=config)
                for key,(memory,expected,_) in view.resource_inventories:
                    ref=dict(path=key[0],sha256=key[1])
                    self._resource_read._resource_inventory(ref,memory_bytes=memory,expected=expected)
                    self.resource_inventory(ref)
            except BaseException:
                self._resource_inventories=inventories;self._resource_provisions=provisions
                for path,ref in prior_refs.items():
                    if ref is None:self.references.pop(path,None)
                    else:self.references[path]=ref
                raise


def stage_snapshot(value):
    """Only the receipt's finalized subset; later suites cannot fill old absences."""
    config=value['config']
    planned=value['planned_suite_ids'];missing=value['missing_suite_ids']
    present=[sid for sid in planned if sid not in missing]
    snapshot=finalized_suites(config,value['provenance'],suite_ids=present,pilot_extensions=value.get('extensions'))
    if snapshot['missing_suite_ids']:raise IntegrityError('retained completed suite disappeared')
    snapshot.update(planned_suite_ids=planned,missing_suite_ids=missing)
    return snapshot


def collect_closure(index):
    return _collect_closure(index)


def _collect_closure(index,*,report_read=None):
    _validate_stages(index['stages'],report_read=report_read)
    closure=EvidenceClosure(_report_read=report_read)
    for entry in index['stages'].values():
        closure.walk(entry)
        for ref in entry['receipts']:
            value=read_stage_receipt(ref)[0] if report_read is None else report_read.stage_payload(ref)
            if ref['kind'] in ('trajectory_stage_v1','trajectory_pilot_v1','trajectory_pilot_v2'):
                if report_read is not None:report_read.mark_nonreusable('opaque completed stage snapshot')
                for suite in stage_snapshot(value)['suites']:
                    closure.walk(suite['evidence'])
                    closure.walk(suite['rows'],Path(value['config']['artifact_root']))
    closure.walk(index['protected_protocol'])
    closure.walk(index['qualification_snapshot'])
    closure.walk(index['controls'])
    closure.walk(index['finalizations'])
    closure.walk(index.get('operation_references',[]))
    return closure.result(),sorted(closure.roots)


def _validate_index(index,*,report_read=None):
    version=(index.get('schema_version'),index.get('kind'))
    if type(index.get('schema_version')) is not int or version not in ((1,INPUT_KIND),(2,'trajectory_report_input_v2')):
        raise ValueError('unknown trajectory report input kind/version')
    fields(index,INPUT_FIELDS|({'operation_references'} if version[0]==2 else set()),'trajectory report input')
    if version[0]==2 and type(index['operation_references']) is not list:raise ValueError('explicit operation reference list required')
    if not isinstance(index['controls'],list):raise ValueError('controls require explicit references')
    if index['controls']!=index['stages']['eta_controls']['receipts']:
        raise IntegrityError('controls and eta stage references differ')
    if index['controls']:
        if index['controls_reason'] is not None:raise ValueError('retained controls require null absence reason')
    elif not isinstance(index['controls_reason'],str) or not index['controls_reason'].strip():
        raise ValueError('missing controls need an explicit reason')
    for ref in index['controls']:
        receipt=(read_stage_receipt(ref,'trajectory_eta_controls_v1')[0] if report_read is None else report_read.stage_payload(ref,kind='trajectory_eta_controls_v1'))
        if receipt['fixture_hash']!=digest(receipt['fixture']):raise IntegrityError('eta fixture changed')
    if index['protected_protocol'] is None:
        if index['qualification_snapshot'] is not None:raise ValueError('qualification requires protected protocol')
    elif index['qualification_snapshot'] is not None:
        if report_read is not None:report_read.mark_nonreusable('opaque protected qualification')
        from .trajectory_protocol import load_trajectory_inference
        protocol=(read_json(verify_file(index['protected_protocol'])) if report_read is None else report_read.json(index['protected_protocol'],retain=True))
        load_trajectory_inference(protocol,qualification_snapshot=index['qualification_snapshot'])
    _validate_stages(index['stages'],report_read=report_read)
    all_refs=[r for e in index['stages'].values() for r in e['receipts']]
    if len({r['path'] for r in all_refs})!=len(all_refs):
        raise IntegrityError('duplicate stage receipt would duplicate observations or costs')
    inferences=index['stages']['inference']['receipts']
    if inferences and (index['protected_protocol'] is None or index['qualification_snapshot'] is None):
        raise IntegrityError('completed inference requires an explicit protected qualification snapshot')
    for ref in inferences:
        inferred=(read_stage_receipt(ref,ref['kind'])[0] if report_read is None else report_read.stage_payload(ref,kind=ref['kind']))
        stage='replication' if inferred['config']['replication']['is_replication'] else 'confirmatory'
        executions=[(read_stage_receipt(r)[0] if report_read is None else report_read.stage_payload(r)) for r in index['stages'][stage]['receipts']]
        if not any(v['config']==inferred['config'] and v['provenance']==inferred['provenance'] for v in executions):
            raise IntegrityError('completed inference lacks matching execution-stage cost evidence')
    protocol_refs=[r for e in index['stages'].values() for r in e['protocols']]
    if index['protected_protocol'] is not None:protocol_refs.append(index['protected_protocol'])
    protocols=[(read_json(verify_file(r)) if report_read is None else report_read.json(r,retain=True)) for r in protocol_refs]
    if version[0]==1 and any(p['kind']=='trajectory_protocol_v3' for p in protocols):
        raise ValueError('new protocols require trajectory report input v2')
    if version[0]==2:
        from .trajectory_oracle_operations import read_oracle_operation
        seen_operations=set()
        for ref in index['operation_references']:
            value=(read_oracle_operation(ref) if report_read is None else report_read.oracle_operation(ref))
            identity=(ref['path'],ref['sha256'])
            if identity in seen_operations:raise IntegrityError('duplicate oracle operation reference')
            seen_operations.add(identity)
            if value['oracle'] not in index['stages']['oracle']['receipts'] or value['protocol'] not in protocol_refs:
                raise IntegrityError('oracle operation hides undeclared scientific receipt or protocol')
    for protocol in protocols:
        for ref in protocol['prior_stages']+[protocol['selection'],protocol['pilot']]:
            if ref is not None and ref not in all_refs:
                raise IntegrityError('referenced prior stage is hidden from stage statuses')
    qualification=index['qualification_snapshot']
    if qualification is not None:
        if qualification.get('kind')=='trajectory_qualification_snapshot_v2':
            operations=[qualification['parent_oracle_operation']]+[child['oracle_operation'] for child in qualification['children']]
            if any(ref is not None and ref not in index.get('operation_references',[]) for ref in operations):
                raise IntegrityError('qualification operation omitted from report input')
        retained=[qualification['parent_inference'],qualification['parent_oracle']]+[
            child[k] for child in qualification['children'] for k in ('inference','oracle')]
        for ref in retained:
            if ref is not None and ref not in all_refs:
                raise IntegrityError('completed qualification stage is hidden from stage statuses')
        if qualification['children'] and index['stages']['replication']['status']=='not_run':
            raise IntegrityError('linked replication stage cannot be labeled not_run')
    for ref in all_refs:
        value=(read_stage_receipt(ref)[0] if report_read is None else report_read.stage_payload(ref))
        config=value.get('config',value.get('search_config'))
        if config is not None and not any(p['config']==config and p['provenance']==value['provenance'] for p in protocols):
            raise IntegrityError('stage lacks explicit matching protocol/provenance evidence')
    from .trajectory_unfinished import read_operation_accounting
    for entry in index['stages'].values():
        owned=[(read_operation_accounting(r) if report_read is None else report_read.operation(r)) for r in entry['attempts'] if r.get('kind')=='trajectory_operation_accounting_v1']
        for snapshot in owned:
            if any(r not in all_refs for r in snapshot['receipts']) or any(p not in protocol_refs for p in snapshot['protocols']):
                raise IntegrityError('operation snapshot hides undeclared result/protocol ownership')
        for ref in entry['receipts']:
            value=(read_stage_receipt(ref)[0] if report_read is None else report_read.stage_payload(ref))
            if 'execution_owner' in value and not any(ref in v['receipts'] for v in owned):
                raise IntegrityError('outer operation accounting omitted from report')
    if index['qualification_snapshot'] is not None:
        parent=index['qualification_snapshot']['parent_inference']
        if parent not in index['stages']['inference']['receipts']:
            raise IntegrityError('protected inference stage is hidden')
        protocol=(read_json(verify_file(index['protected_protocol'])) if report_read is None else report_read.json(index['protected_protocol'],retain=True))
        executed=[(read_stage_receipt(r)[0] if report_read is None else report_read.stage_payload(r)) for r in index['stages']['confirmatory']['receipts']]
        if not any(v['config']==protocol['config'] for v in executed):
            raise IntegrityError('protected execution stage is hidden')
    from .trajectory_evidence import _finalization_references
    if index['finalizations']!=sorted(_finalization_references(all_refs,report_read=report_read),key=lambda r:r['path']):
        raise IntegrityError('report stage finalization closure changed')
    canonical(index)


def build_trajectory_report_input(output,*,stages,protected_protocol=None,controls=None,controls_reason=None,operation_references=None):
    """Publish once, returning {path,sha256}. Supply all ten explicit stage entries.

    Each entry is {status,reason,receipts,protocols,attempts}; attempts defaults to [].
    Status is completed, failed,
    incomplete or not_run. Raw receipt refs include kind; protocol refs are plain
    path/hash refs. Completed inference triggers ONE full qualification snapshot.
    Future completions require a new input directory and a new report.
    """
    if operation_references is not None and type(operation_references) is not list:
        raise ValueError('explicit operation reference list required')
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
    protocols=[r for e in stages.values() for r in e['protocols']]+([protected_protocol] if protected_protocol is not None else [])
    if operation_references is not None or any(read_json(verify_file(r)).get('kind')=='trajectory_protocol_v3' for r in protocols):
        index.update(schema_version=2,kind='trajectory_report_input_v2',operation_references=copy.deepcopy(operation_references or []))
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
    from .trajectory_report_read import _ReportReadScope
    with _ReportReadScope() as report_read:
        result=_load_trajectory_report_inputs(roots,report_read=report_read)
        report_read.barrier(result[1])
        return result


def _load_trajectory_report_inputs(roots,*,report_read=None):
    if report_read is not None:
        from .trajectory_report_read import _ReportReadScope
        if type(report_read) is not _ReportReadScope:raise TypeError('invalid report read owner')
        report_read._check()
    if len(roots)!=1:raise ValueError('one complete trajectory report index required; link all stages in it')
    path=Path(roots[0])/'report-input.json'
    index=read_json(path) if report_read is None else report_read.read_input(path)
    bindings=EvidenceClosure(_report_read=report_read)
    bindings._prebind_resources(index)
    # Check frozen hashes before historical loaders read any transitive data.
    for ref in index.get('references',[]):
        if not bindings._resource_read._resource_reference(ref):
            verify_file(ref) if report_read is None else report_read.bytes(ref)
    _validate_index(index,report_read=report_read)
    refs,canonical_roots=_collect_closure(index,report_read=report_read)
    if refs!=index['references'] or canonical_roots!=index['canonical_roots']:
        raise IntegrityError('immutable report input closure changed')
    return index,sorted(refs+[(file_reference(path) if report_read is None else report_read.pin(path))],key=lambda r:r['path']),canonical_roots


def protect_output(output,references,roots,relative_paths):
    output=Path(output)
    paths=[output]+[output/name for name in relative_paths]
    retained={Path(r['path']).resolve() for r in references}
    inodes={(p.stat().st_dev,p.stat().st_ino) for p in retained}
    # Child chunks are intentionally absent from flat maps. Stream their
    # inodes against the small output set before any output mutation.
    output_inodes={(p.stat().st_dev,p.stat().st_ino) for p in paths if p.exists()}
    _protect_resource_output(references,output_inodes)
    from .bootstrap_samples import sample_roots_in_references,iter_bootstrap_files
    for ref in sample_roots_in_references(references):
        for child in iter_bootstrap_files(ref):
            stat=child.stat()
            if (stat.st_dev,stat.st_ino) in output_inodes:
                raise IntegrityError('report output aliases bootstrap evidence')
    for path in paths:
        if any(p.is_symlink() for p in (path,*path.parents) if p==output or p.is_relative_to(output)):
            raise IntegrityError('report output contains a symlink')
        resolved=path.resolve()
        if any(resolved.is_relative_to(Path(root)) for root in roots):
            raise ValueError('report output must be outside canonical evidence roots')
        if resolved in retained or path.exists() and (path.stat().st_dev,path.stat().st_ino) in inodes:
            raise IntegrityError('report output aliases consumed evidence')


def _protect_resource_output(references,output_inodes):
    """Protection only: exact typed children, no closure/admission authority."""
    from .resource_provision import _resource_declaration,_read_inventory_evidence,_read_provision_evidence,InventoryResourceError
    for ref in references:
        try:
            value=_resource_declaration(ref)
            if value is None:continue
            if value.get('kind')=='resource_inventory_v2':_read_inventory_evidence(ref,output_inodes=output_inodes)
            elif value.get('kind')=='resource_provision_v2':_read_provision_evidence(ref,config=None,output_inodes=output_inodes)
        except InventoryResourceError:raise
        except ValueError as error:raise IntegrityError(str(error)) from error
