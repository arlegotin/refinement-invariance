"""Private, operation-owned admission and resource accounting.

Only controllers consume these objects. Learner engines receive neither an owner
nor a callback. Independent public operations always perform cold admission.
"""
import json
from pathlib import Path
from time import perf_counter_ns

from .artifacts import IntegrityError, _atomic_write
from .provenance import canonical, digest
from .trajectory_config import validate_trajectory_config
from .runner import GateError


class TrajectoryResourceStop(GateError):
    """An operational boundary stop, never a numerical failed observation."""


class _StageExecution:
    def __init__(self, config, *, purpose, operation_kind, store=None):
        self.config=validate_trajectory_config(config)
        from .execution_policy import require_trajectory_producer
        require_trajectory_producer(self.config)
        _cheap_store_identity(self.config,store)
        from .trajectory_analysis import bootstrap_budget
        self.results_first=self.config['schema_version']==2
        if self.results_first:self.started=perf_counter_ns()
        if not self.results_first:bootstrap_budget(self.config)
        elif self.config['stage']=='confirmatory':
            raise GateError('results-first protected execution closed pending RF7 integration')
        if self.results_first:
            from .trajectory_protocol import validate_protocol
            if self.config['execution_scope']=='production':
                from .execution_policy import require_execution_supported
                require_execution_supported(self.config)
            path=Path(self.config['protocol_path'])
            if not path.is_file():raise ValueError('results-first execution closed without provisioned protocol; pending integration')
            prepared=validate_protocol(json.loads(path.read_text()),live=True)
            if prepared['results_first_authorization'] is not None:
                from .trajectory_results_first import _validate_authority_protocol
                _validate_authority_protocol(prepared,operation_kind=operation_kind)
                raise GateError('explicit authority lifecycle closed pending RF7B integration')
            if prepared['config']!=self.config or prepared['purpose']!=purpose:raise IntegrityError('execution differs from authorization')
        if purpose not in ('study','selection','calibration'):
            raise ValueError('unknown execution purpose')
        if self.config['resources']['profiling']['enabled']!=(purpose=='calibration'):
            raise ValueError('profiling is calibration only')
        if purpose=='selection' and self.config['stage']!='development':
            raise ValueError('selection is development only')
        self.purpose=purpose;self.operation_kind=operation_kind;self.store=store
        self.root=Path(self.config['artifact_root']).resolve();self.closed=False
        self.configuration_hash=digest(self.config)
        if not self.results_first:self.started=perf_counter_ns()
        self.protocol_path=Path(self.config['protocol_path']);self.protocol_bytes=None
        if self.protocol_path.is_file():
            self.protocol_bytes=self.protocol_path.read_bytes()
            protocol=json.loads(self.protocol_bytes)
            # Static v2 permission rejection precedes marker, discovery and RNG.
            if protocol.get('kind')=='trajectory_protocol_v2':
                from .trajectory_recovery import check_recovery_purpose
                check_recovery_purpose(self.config,purpose)
                allowed={'calibration':{'calibration'},'eta-controls':{'eta_controls'},
                    'selection':{'selection','phase'},'development':{'phase','suite','twins'},'frontier':{'phase','suite','twins'}}
                if operation_kind not in allowed.get(self.root.name,set()):
                    raise IntegrityError('operation kind differs from recovery stage permission')
        self.root.mkdir(parents=True,exist_ok=True)
        self.journal=self.root/('execution-'+operation_kind+'.jsonl')
        self.had_operation_journal=any(self.root.glob('execution-*.jsonl'))
        self.local_prior_ns=0;self.last_duration={};self.boundary_starts={}
        # Only independent public owners journal time; child suites never do.
        for path in self.root.glob('execution-*.jsonl'):
            if self.results_first:
                account=_journal_accounting(path.read_bytes(),self.configuration_hash)
                if not account['accounting_complete']:raise GateError('unfinished operation has unknown work; no automatic resume')
                self.local_prior_ns+=account['known_elapsed_ns']
                continue
            events=[json.loads(line) for line in path.read_text().splitlines()]
            outstanding=False
            for event in events:
                if event['configuration_hash']!=self.configuration_hash:
                    raise IntegrityError('operation configuration changed')
                if event['kind']=='start':
                    if outstanding and (self.results_first or self.config['execution_scope']=='production' or operation_kind in ('selection','calibration','eta_controls')):raise GateError('unfinished operation has unknown work')
                    outstanding=True
                elif event['kind']=='end' and outstanding:
                    outstanding=False;self.local_prior_ns+=event['elapsed_ns']
                else:raise IntegrityError('invalid operation journal')
            if outstanding and (self.results_first or self.config['execution_scope']=='production' or operation_kind in ('selection','calibration','eta_controls')):
                raise GateError('unfinished operation has unknown work; no automatic resume')
        self._append(dict(kind='start',configuration_hash=self.configuration_hash))
        # Historical plain starts remain plain; readers explicitly archive them.
        if operation_kind=='phase':
            marker=self.root/'stage-start.json'
            if marker.exists() and not (self.root/'run-result.json').exists() and self.config['execution_scope']=='production':
                raise GateError('unfinished legacy stage has unknown work')
            if not marker.exists():_atomic_write(marker,canonical(dict(configuration_hash=self.configuration_hash)),immutable=True)
        self.attempt=None
        recovery_eta=(operation_kind=='eta_controls' and self.protocol_bytes is not None and
                      json.loads(self.protocol_bytes).get('kind')=='trajectory_protocol_v2')
        if operation_kind=='calibration' or recovery_eta:
            from .trajectory_evidence import begin_producer_attempt
            pointer=self.root/('eta-controls.json' if recovery_eta else 'calibration.json')
            if not pointer.exists():
                self.attempt=begin_producer_attempt(self.config,pointer,'trajectory_'+operation_kind+'_v1')
        if self.protocol_bytes is not None and self.config['execution_scope']=='fixture':
            from .trajectory_protocol import validate_protocol
            protocol=validate_protocol(json.loads(self.protocol_bytes),live=True)
            if protocol['config']!=self.config:raise IntegrityError('execution differs from authorization')
        from .trajectories import admit_execution
        self.config,self.provenance,self.evidence,self.admission=admit_execution(self.config,store,purpose=purpose)
        self.prior={k:self.admission.get(k,0) for k in
            ('prior_scientific_elapsed_ns','prior_retained_artifact_bytes','prior_peak_rss_bytes')}
        self.prior['accounting_complete']=True
        # Old sealed suites predate operation journals; only use these when no
        # operation has closed in this root, avoiding overlapping cost sums.
        if not self.had_operation_journal and not self.results_first:
            from .trajectories import load_completed_admission
            from .artifacts import _read,SuiteKey
            for path in self.root.glob('completed-admission-*.json'):
                if path.name.endswith('.overrun.json'):continue
                key=SuiteKey.from_json(_read(path,'trajectory_completed_admission')['suite_key'])
                saved=load_completed_admission(self.root,key,self.provenance)
                self.local_prior_ns+=saved['finalized_elapsed_ns']+10**9
        if not self.results_first:self.runtime_limit_ns=self.admission.get('runtime_limit_ns',int(self.config['resources']['runtime_budget_seconds']*1e9))
        from .runner import _memory_admission
        self.observed_peak=0
        if self.results_first:
            from .resource_provision import _require_resource_provision_v2
            self.provision=_require_resource_provision_v2(self.admission['resource_provision'],config=self.config,live=True)
            self.memory=self.provision['memory']['allowance_bytes']
        else:self.memory=_memory_admission(self.config,self.evidence['discovery'])['allowance_bytes']
        self.check_boundary('admission')

    def _append(self,event):
        import os
        with self.journal.open('ab') as stream:
            stream.write(canonical(event)+b'\n');stream.flush();os.fsync(stream.fileno())

    @property
    def elapsed_ns(self):return perf_counter_ns()-self.started

    @property
    def cumulative_ns(self):return self.prior['prior_scientific_elapsed_ns']+self.local_prior_ns+self.elapsed_ns

    @property
    def remaining_ns(self):
        if self.results_first:raise ValueError('results-first has no remaining time allowance')
        return self.runtime_limit_ns-self.cumulative_ns-10**9

    def fresh(self,config=None,store=None):
        if self.closed:raise IntegrityError('execution owner is closed')
        if digest(self.config)!=self.configuration_hash or config is not None and config!=self.config:
            raise IntegrityError('owned configuration changed')
        if store is not None:
            if self.store is None:self.store=store
            if store is not self.store or store.root.resolve()!=self.root or store.provenance!=self.provenance or store.row_schema!='trajectory_v1':
                raise IntegrityError('execution store/root/provenance changed')
        if Path(self.config['artifact_root']).resolve()!=self.root:
            raise IntegrityError('execution root changed')
        if self.protocol_bytes is not None and self.protocol_path.read_bytes()!=self.protocol_bytes:
            raise IntegrityError('execution protocol bytes changed')
        from .trajectory_protocol import _verify_live_source
        _verify_live_source(self.evidence['source_manifest'])
        if self.config['execution_scope']=='production':
            from .runner import _registry_admits
            _registry_admits(self.config)

    def observe_peak(self,peak):
        if type(peak) is not int or peak<0:raise IntegrityError('unknown child memory accounting')
        self.observed_peak=max(self.observed_peak,peak)

    def check_boundary(self,kind):
        if self.closed:raise IntegrityError('execution owner is closed')
        from .runner import _whole_peak,_storage_bytes
        peak=max(_whole_peak(),self.prior['prior_peak_rss_bytes'],self.observed_peak)
        if self.results_first:
            if peak>self.memory:raise TrajectoryResourceStop('memory allowance exhausted before '+kind)
            if kind not in ('work_start','work_end','control'):
                self.fresh(self.config,self.store)
                from .resource_provision import observe_resources, InventoryResourceError
                try:observation=observe_resources(self.provision)
                except InventoryResourceError as error:raise TrajectoryResourceStop(str(error)) from error
                if not observation['memory_satisfied'] or not observation['storage_satisfied']:
                    raise TrajectoryResourceStop('measured memory/storage shortage before '+kind)
                from .trajectory_profiles import check_terminal_capacity
                check_terminal_capacity(self.provision,observation,self.root)
            return
        forecast=self.last_duration.get(kind,0)*1.5
        if self.remaining_ns<=forecast:raise TrajectoryResourceStop('runtime allowance exhausted before '+kind)
        if peak>self.memory:raise TrajectoryResourceStop('memory allowance exhausted before '+kind)
        if kind not in ('work_start','work_end','control'):
            storage=(_storage_bytes(Path(self.admission['storage_root']))+self.admission['frozen_storage_bytes']
                if 'storage_root' in self.admission else _storage_bytes(self.root)+self.prior['prior_retained_artifact_bytes'])
            if storage+65536>self.config['resources']['storage_budget_bytes']:
                raise TrajectoryResourceStop('shared retained storage exhausted before '+kind)
        if kind.endswith('_end'):
            start=self.boundary_starts.pop(kind[:-4]+'_start',None)
            if start is not None:self.last_duration[kind[:-4]+'_start']=perf_counter_ns()-start
        else:self.boundary_starts[kind]=perf_counter_ns()

    def publication(self):
        self.fresh(self.config,self.store);self.check_boundary('publication')
        if self.protocol_bytes is not None:
            from .trajectory_protocol import validate_protocol
            validate_protocol(json.loads(self.protocol_bytes),live=True)
        self.check_boundary('publication')

    def suite(self,suite_id,store):
        self.fresh(self.config,store)
        from .trajectory_planning import _pilot_membership
        _pilot_membership(self.config,suite_id)
        if self.config['execution_scope']=='production':
            from .trajectory_protocol import _admit_pilot_expansion
            _admit_pilot_expansion(self.config,self.provenance,suite_id)
        self.check_boundary('suite_start')
        return _SuiteExecution(self,suite_id,store)

    def __enter__(self):return self
    def __exit__(self,kind,error,trace):
        try:
            if kind is None:
                self.check_boundary('operation_end')
                self._append(dict(kind='end',configuration_hash=self.configuration_hash,elapsed_ns=self.elapsed_ns))
        finally:self.closed=True


class _SuiteExecution:
    def __init__(self,parent,suite_id,store):
        self.parent=parent;self.suite_id=suite_id;self.store=store;self.closed=False
    def fresh(self,config,store):
        if self.closed or store is not self.store:raise IntegrityError('closed or foreign suite owner')
        self.parent.fresh(config,store)
    def check_boundary(self,kind):self.parent.check_boundary(kind)


def _cheap_store_identity(config,store):
    """Reject caller identities without discovery, source reads or durable work."""
    if store is None:return
    from .artifacts import SuiteStore
    if (not isinstance(store,SuiteStore) or store.row_schema!='trajectory_v1' or
            store.root.resolve()!=Path(config['artifact_root']).resolve() or
            store.provenance.get('configuration_hash')!=digest(config)):
        raise IntegrityError('store configuration/schema/root differs from request')


def _open_stage_execution(config, *, purpose, operation_kind, store=None):
    return _StageExecution(config,purpose=purpose,operation_kind=operation_kind,store=store)


def _journal_accounting(raw,configuration_hash=None):
    """Pure independent-owner journal arithmetic, shared by live and frozen reads."""
    from .configuration import fields
    elapsed=0;unknown=False;outstanding=False;configuration=configuration_hash;started=False
    for line in raw.decode('utf-8').splitlines():
        event=json.loads(line)
        fields(event,{'kind','configuration_hash'}|({'elapsed_ns'} if event.get('kind')=='end' else set()),'execution journal event')
        if configuration is not None and event['configuration_hash']!=configuration:
            raise IntegrityError('operation journal configuration changed')
        configuration=event['configuration_hash']
        if event['kind']=='start':
            if outstanding:unknown=True
            outstanding=True;started=True
        elif event['kind']=='end' and outstanding:
            if type(event['elapsed_ns']) is not int or event['elapsed_ns']<0:raise IntegrityError('invalid execution duration')
            elapsed+=event['elapsed_ns'];outstanding=False
        else:raise IntegrityError('unpaired operation accounting event')
    return dict(known_elapsed_ns=elapsed,accounting_complete=started and not (unknown or outstanding))


def _operation_accounting(root):
    """Cold accounting of independent owners; never sum their nested child clocks."""
    values=[_journal_accounting(path.read_bytes()) for path in Path(root).glob('execution-*.jsonl')]
    return dict(known_elapsed_ns=sum(v['known_elapsed_ns'] for v in values),
                accounting_complete=all(v['accounting_complete'] for v in values))
