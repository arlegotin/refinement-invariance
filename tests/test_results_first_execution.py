"""Operational results-first fixtures with genuine source/provision bindings."""
import copy
import json
from contextlib import contextmanager
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from rilo.artifacts import IntegrityError, SuiteStore, SuiteKey, _envelope
from rilo.provenance import canonical, digest, build_provenance
from rilo.runner import GateError
from tests.test_execution_policy import results_first_fixture
from tests.test_resource_provision import discovery, forecast


@contextmanager
def operational_fixture(tmp, *, calibration=False, purpose='study'):
    from rilo.resource_provision import prepare_resource_provision
    from rilo.trajectory_protocol import prepare_trajectory_protocol, authorize_trajectory_protocol
    config=results_first_fixture(Path(tmp).resolve());config['stratum_ids']=[0,16] if calibration else [0]
    config['resources']['profiling']['enabled']=calibration
    root=Path(config['artifact_root']);root.mkdir(parents=True)
    # Only physical measurements are synthetic. All identity and dependency
    # validation, publication, numerical work and receipt reads remain real.
    with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=10**10)), \
         patch('rilo.resource_provision._peak_rss',return_value=1000):
        ref=prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],
            planned_bytes=forecast(root),output=root/'provision.json')
        protocol=prepare_trajectory_protocol(config,purpose='calibration' if calibration else purpose,resource_provision=ref)
        authorize_trajectory_protocol(protocol,config['protocol_path'])
        yield config,protocol


class ResultsFirstExecutionTests(unittest.TestCase):
    def test_long_work_and_terminal_publication_are_observations(self):
        from rilo.trajectory_execution_scope import _open_stage_execution, _operation_accounting
        from rilo.trajectory_evidence import finalize_stage_receipt, read_stage_receipt, file_reference
        from rilo.trajectory_report_inputs import EvidenceClosure
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root'])
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                owner.started-=15000*10**9
                for kind in ('work_start','work_end','control','row','publication'):
                    owner.check_boundary(kind)
                value=dict(schema_version=1,kind='trajectory_stage_v1',config=config,provenance=owner.provenance,
                    elapsed_ns=1,accounting_status='exact',resource_passed=True,peak_rss_bytes=0)
                import rilo.trajectory_evidence as evidence
                original=evidence._atomic_write
                def late_write(path,raw,**kwargs):
                    result=original(path,raw,**kwargs)
                    if Path(path).name=='run-result-admission.json':owner.started-=2000*10**9
                    return result
                with patch('rilo.trajectory_evidence._atomic_write',side_effect=late_write):
                    result=finalize_stage_receipt(root,'trajectory_stage_v1',value,root/'run-result.json',config=config,execution=owner)
            self.assertTrue(result['resource_passed'])
            seal=result['finalization']
            self.assertEqual(seal['schema_version'],2)
            self.assertNotIn('terminal_reserve_ns',seal)
            self.assertEqual(seal['terminal_exclusion'],'terminal_seal_preparation_and_write')
            self.assertEqual(result['elapsed_ns'],seal['segments']['prior_operations_ns']+seal['segments']['current_operation_ns'])
            self.assertGreater(result['elapsed_ns'],15000*10**9)
            self.assertFalse(list(root.glob('*.overrun*')))
            self.assertGreater(_operation_accounting(root)['known_elapsed_ns'],result['elapsed_ns'])
            ref=json.loads((root/'run-result.json').read_text())
            closure=EvidenceClosure();closure.walk(ref)
            self.assertIn(file_reference(root/'provision.inventory.json'),closure.result())
            copied=root/'copied-stage-seal.json';value=copy.deepcopy(seal);value['resource_passed']=False
            copied.write_bytes(_envelope('trajectory_stage_finalization_v2',value))
            with self.assertRaises(IntegrityError):
                copied_closure=EvidenceClosure();copied_closure.walk(file_reference(copied));copied_closure.result()
            with patch('rilo.provenance.discover',side_effect=AssertionError('historical discovery')),patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=10**9)):
                self.assertEqual(read_stage_receipt(ref)[0],result)
                from rilo.trajectory_report_read import _ReportReadScope
                with _ReportReadScope() as reader:
                    self.assertEqual(reader.stage_payload(ref),result)
                    owned=EvidenceClosure(_report_read=reader);owned.walk(ref)
                    self.assertEqual(owned.result(),closure.result())

    def test_memory_storage_and_unknown_tail_still_block(self):
        from rilo.trajectory_execution_scope import _open_stage_execution, TrajectoryResourceStop
        for failure in ('memory','storage','unknown','protocol','source'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
                root=Path(config['artifact_root'])
                if failure=='unknown':
                    (root/'execution-suite.jsonl').write_bytes(canonical(dict(kind='start',configuration_hash=digest(config)))+b'\n')
                    with self.assertRaises(GateError):_open_stage_execution(config,purpose='study',operation_kind='suite')
                    continue
                with _open_stage_execution(config,purpose='study',operation_kind='suite') as owner:
                    if failure=='memory':
                        owner.observe_peak(10**15)
                        with self.assertRaises(TrajectoryResourceStop):owner.check_boundary('work_start')
                        owner.observed_peak=0
                    elif failure=='storage':
                        with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=0)):
                            with self.assertRaises(TrajectoryResourceStop):owner.check_boundary('publication')
                    elif failure=='protocol':
                        path=Path(config['protocol_path']);raw=path.read_bytes();path.write_bytes(raw+b' ')
                        with self.assertRaises(IntegrityError):owner.check_boundary('row')
                        path.write_bytes(raw)
                    else:
                        owner.evidence['source_manifest']['src/rilo/trajectories.py']='0'*64
                        with self.assertRaises(IntegrityError):owner.check_boundary('row')
                        owner.evidence['source_manifest']['src/rilo/trajectories.py']=protocol_source(protocol)['src/rilo/trajectories.py']

    def test_suite_completion_and_cold_reader_reject_missing_or_promoted_seal(self):
        from rilo.trajectories import execute_trajectory_suite,load_completed_admission
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root']);sid=config['suite_ids'][0]
            import rilo.trajectories as trajectories
            from time import perf_counter_ns
            offset=[0];original=trajectories._run_twins_in_execution
            def slow_pair(*args,**kwargs):
                result=original(*args,**kwargs);offset[0]+=20000*10**9;return result
            def clock():return perf_counter_ns()+offset[0]
            with SuiteStore(root,protocol['provenance'],row_schema='trajectory_v1') as store,patch('rilo.trajectories._run_twins_in_execution',side_effect=slow_pair),patch('rilo.trajectories.perf_counter_ns',side_effect=clock),patch('rilo.trajectory_execution_scope.perf_counter_ns',side_effect=clock):
                receipt=execute_trajectory_suite(config,sid,store)
                self.assertEqual(receipt['completed_rows'],18)
                self.assertGreater(receipt['finalized_elapsed_ns'],360000*10**9)
                self.assertEqual(execute_trajectory_suite(config,sid,store),receipt)
            self.assertEqual(receipt['schema_version'],2)
            self.assertEqual(receipt['status'],'passed');self.assertNotIn('elapsed_ns',receipt['receipt_allowance'])
            key=SuiteKey(config['run_id'],0,'trajectories',sid)
            saved=load_completed_admission(root,key,protocol['provenance'])
            self.assertEqual(saved,receipt)
            from rilo.trajectory_evidence import file_reference
            from rilo.trajectory_report_inputs import EvidenceClosure
            token=digest(key.to_json())
            admission_ref=file_reference(root/('completed-admission-'+token+'.json'))
            seal_ref=file_reference(root/('completed-finalization-'+token+'.json'))
            journal_ref=file_reference(root/('suite-cost-'+token+'.jsonl'))
            direct_closure=EvidenceClosure();direct_closure.walk(admission_ref)
            self.assertIn(seal_ref,direct_closure.result());self.assertIn(journal_ref,direct_closure.result())
            from rilo.trajectory_report_read import _ReportReadScope
            with _ReportReadScope() as reader:
                owned_closure=EvidenceClosure(_report_read=reader);owned_closure.walk(seal_ref)
                self.assertIn(admission_ref,owned_closure.result());self.assertIn(journal_ref,owned_closure.result())
            for name,kind in [('completed-admission-','trajectory_completed_admission_v2'),('completed-finalization-','trajectory_completed_finalization_v2')]:
                value=json.loads((root/(name+token+'.json')).read_text())['payload']
                value['schema_version']=1
                copied=root/(name+'copied.json');copied.write_bytes(_envelope(kind,value))
                with self.assertRaises(IntegrityError):
                    closure=EvidenceClosure();closure.walk(file_reference(copied));closure.result()
                with _ReportReadScope() as reader,self.assertRaises(IntegrityError):
                    closure=EvidenceClosure(_report_read=reader);closure.walk(file_reference(copied));closure.result()
            seal=root/('completed-finalization-'+digest(key.to_json())+'.json');raw=seal.read_bytes();seal.unlink()
            with self.assertRaises(IntegrityError):load_completed_admission(root,key,protocol['provenance'])
            seal.write_bytes(raw);wrapper=json.loads(raw);wrapper['kind']='trajectory_completed_finalization'
            seal.write_bytes(canonical(wrapper))
            with self.assertRaises((ValueError,IntegrityError)):load_completed_admission(root,key,protocol['provenance'])

    def test_calibration_interruption_is_owned_and_cannot_retry(self):
        from rilo.trajectory_evidence import collect_trajectory_calibration
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp,calibration=True) as (config,protocol):
            root=Path(config['artifact_root'])
            with patch('rilo.trajectory_profiles._fresh_child',side_effect=RuntimeError('interrupted real admitted child boundary')):
                with self.assertRaises(RuntimeError):collect_trajectory_calibration(config)
            self.assertTrue((root/'calibration-attempt.json').exists())
            self.assertFalse((root/'calibration.json').exists())
            with patch('rilo.trajectory_profiles._fresh_child',side_effect=AssertionError('recollection')):
                with self.assertRaisesRegex(GateError,'unknown|unfinished'):collect_trajectory_calibration(config)

    def test_calibration_child_has_memory_limit_but_no_elapsed_slice(self):
        from rilo.trajectory_evidence import collect_trajectory_calibration, read_stage_receipt
        from rilo.trajectory_profiles import _worker
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp,calibration=True) as (config,protocol):
            clock=[0]
            def child(request,timeout):
                self.assertIsNone(timeout);self.assertNotIn('runtime_ns',request['resource_slice'])
                result=_worker(request);result['outer_elapsed_ns']=20000*10**9;clock[0]+=20000*10**9
                return result
            with patch('rilo.trajectory_profiles._fresh_child',side_effect=child),patch('rilo.trajectory_execution_scope.perf_counter_ns',side_effect=lambda:clock[0]),patch('rilo.trajectory_profiles.perf_counter_ns',side_effect=lambda:clock[0]):
                ref=collect_trajectory_calibration(config)
            result,_=read_stage_receipt(ref)
            self.assertEqual(len(result['profiles']),38)
            self.assertTrue(result['resource_passed'])
            self.assertEqual(result['suite_id'],21)
            self.assertEqual(result['elapsed_ns'],760000*10**9)
            with patch('rilo.trajectory_profiles._fresh_child',side_effect=AssertionError('cached recollection')):
                self.assertEqual(collect_trajectory_calibration(config),ref)
            from rilo.trajectory_evidence import retain_trajectory_calibration
            unbracketed=copy.deepcopy(result);unbracketed.pop('attempt')
            with self.assertRaisesRegex((ValueError,IntegrityError),'attempt'):
                retain_trajectory_calibration(config,unbracketed)
            with self.assertRaisesRegex(ValueError,'admitted operation owner'):
                retain_trajectory_calibration(config,result)


    def test_live_capacity_never_rehashes_retained_payloads(self):
        from rilo.resource_provision import observe_resources,validate_resource_provision
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root']);payload=root/'large-retained';payload.write_bytes(b'x'*100)
            provision=validate_resource_provision(protocol['resource_provision'],config=config)
            original=Path.open
            def guarded(path,*args,**kwargs):
                if path==payload:raise AssertionError('capacity boundary read retained payload')
                return original(path,*args,**kwargs)
            with patch.object(Path,'open',guarded):
                self.assertTrue(observe_resources(provision)['storage_satisfied'])

    def test_fixture_calibration_cannot_promote_identity_or_relax_legacy(self):
        from rilo.trajectory_config import validate_trajectory_config
        from tests.test_trajectory_config import fixture_config
        c=results_first_fixture('/tmp/calibration-shape');c['resources']['profiling']['enabled']=True
        self.assertEqual(validate_trajectory_config(c),c)
        for changed in (dict(c,execution_scope='production'),dict(c,stage='frontier')):
            with self.assertRaises(ValueError):validate_trajectory_config(changed)
        legacy=fixture_config('/tmp/legacy-calibration-shape');legacy['resources']['profiling']['enabled']=True
        with self.assertRaises(ValueError):validate_trajectory_config(legacy)

    def test_cold_admission_time_is_in_parent_observation(self):
        import rilo.trajectory_protocol as protocols
        from rilo.trajectory_execution_scope import _open_stage_execution
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            clock=[0];original=protocols.validate_protocol
            def costly(*args,**kwargs):
                result=original(*args,**kwargs);clock[0]+=20000*10**9
                return result
            with patch('rilo.trajectory_protocol.validate_protocol',side_effect=costly),patch('rilo.trajectory_execution_scope.perf_counter_ns',side_effect=lambda:clock[0]):
                with _open_stage_execution(config,purpose='study',operation_kind='suite') as owner:
                    self.assertEqual(owner.elapsed_ns,clock[0])

    def test_rehashed_suite_journal_with_unknown_event_cannot_complete(self):
        from rilo.trajectories import execute_trajectory_suite,load_completed_admission
        from rilo.provenance import file_hash
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root']);sid=config['suite_ids'][0]
            with SuiteStore(root,protocol['provenance'],row_schema='trajectory_v1') as store:
                execute_trajectory_suite(config,sid,store)
            key=SuiteKey(config['run_id'],0,'trajectories',sid);token=digest(key.to_json())
            journal=root/('suite-cost-'+token+'.jsonl');lines=journal.read_bytes().splitlines()
            lines.insert(1,canonical(dict(kind='unobserved_work',elapsed_ns=10**15)))
            journal.write_bytes(b'\n'.join(lines)+b'\n')
            seal=root/('completed-finalization-'+token+'.json');value=json.loads(seal.read_text())['payload']
            value['journal_sha256']=file_hash(journal);seal.write_bytes(_envelope('trajectory_completed_finalization_v2',value))
            with self.assertRaises(IntegrityError):load_completed_admission(root,key,protocol['provenance'])

    def test_null_provision_and_mismatched_stage_authority_remain_closed(self):
        from rilo.trajectory_protocol import validate_protocol,prepare_trajectory_protocol,freeze_trajectory_protocol,run_trajectory_phase,_hash_protocol,validate_reservation
        from rilo.trajectory_analysis import bootstrap_budget
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            budget=bootstrap_budget(config)
            self.assertEqual(budget,dict(completion_policy='endpoint_mc_precision_v1',batch_resamples=20,
                min_batches=4,max_memory_bytes=67108864))
            # RF6 enables selection under its exact selection authorization.
            # This ordinary development protocol cannot authorize that search
            # or become a protected seal.
            with self.assertRaisesRegex(ValueError,'confirmation'):
                freeze_trajectory_protocol(protocol,config['protocol_path'])
            with self.assertRaisesRegex(ValueError,'authorization'):
                run_trajectory_phase(config)
            self.assertFalse(list(Path(config['artifact_root']).glob('execution-*.jsonl')))
            empty=copy.deepcopy(protocol);empty['resource_provision']=None;empty['seal_hash']=_hash_protocol(empty)
            self.assertEqual(validate_protocol(empty),empty)
            with self.assertRaises(ValueError):validate_protocol(empty,live=True)
            for key,value in [('prior_stages',[{'path':'absent','sha256':'0'*64,'kind':'trajectory_stage_v1'}]),('reservation',{})]:
                bad=copy.deepcopy(empty);bad[key]=value;bad['seal_hash']=_hash_protocol(bad)
                with self.assertRaises(ValueError):validate_protocol(bad)
            with self.assertRaises(ValueError):validate_reservation({'schema_version':2,'kind':'trajectory_reservation_v2'},config,{})

    def test_same_parent_stage_anchors_are_counted_once_and_eta_is_operational(self):
        from rilo.trajectory_execution_scope import _open_stage_execution,_operation_accounting
        from rilo.trajectory_oracle import _collect_eta_in_execution
        from rilo.trajectory_evidence import finalize_stage_receipt,resource_totals
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp,purpose='selection') as (config,protocol):
            root=Path(config['artifact_root'])
            with _open_stage_execution(config,purpose='selection',operation_kind='eta_controls') as owner:
                owner.started-=20000*10**9
                _collect_eta_in_execution(config,root/'eta-controls.json',owner)
                value=dict(schema_version=1,kind='trajectory_stage_v1',config=config,provenance=owner.provenance,
                    artifact_root=str(root),elapsed_ns=1,accounting_status='exact',resource_passed=True,peak_rss_bytes=0)
                finalize_stage_receipt(root,'trajectory_stage_v1',value,root/'run-result.json',config=config,execution=owner)
            refs=[json.loads((root/name).read_text()) for name in ('eta-controls.json','run-result.json')]
            self.assertEqual(resource_totals(refs)['prior_scientific_elapsed_ns'],_operation_accounting(root)['known_elapsed_ns'])

    def test_malformed_parent_journal_rejects_before_discovery(self):
        from rilo.trajectory_execution_scope import _open_stage_execution
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root'])
            events=[dict(kind='start',configuration_hash=digest(config)),dict(kind='end',configuration_hash=digest(config),elapsed_ns=-1)]
            (root/'execution-suite.jsonl').write_bytes(b'\n'.join(canonical(e) for e in events)+b'\n')
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery after malformed journal')):
                with self.assertRaises((ValueError,IntegrityError)):_open_stage_execution(config,purpose='study',operation_kind='suite')

    def test_completed_failure_count_is_derived_from_retained_rows(self):
        from rilo.trajectories import execute_trajectory_suite,load_completed_admission
        from rilo.provenance import file_hash
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root']);sid=config['suite_ids'][0]
            with SuiteStore(root,protocol['provenance'],row_schema='trajectory_v1') as store:
                execute_trajectory_suite(config,sid,store)
            key=SuiteKey(config['run_id'],0,'trajectories',sid);token=digest(key.to_json())
            admission=root/('completed-admission-'+token+'.json');value=json.loads(admission.read_text())['payload']
            value['failed_rows']=(value['failed_rows']+1)%value['planned_rows']
            admission.write_bytes(_envelope('trajectory_completed_admission_v2',value))
            seal=root/('completed-finalization-'+token+'.json');value=json.loads(seal.read_text())['payload']
            value['receipt_sha256']=file_hash(admission);seal.write_bytes(_envelope('trajectory_completed_finalization_v2',value))
            with self.assertRaises(IntegrityError):load_completed_admission(root,key,protocol['provenance'])

    def test_gradient_and_control_boundaries_remain_memory_only(self):
        from rilo.trajectory_execution_scope import _open_stage_execution,TrajectoryResourceStop
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            with _open_stage_execution(config,purpose='study',operation_kind='suite') as owner:
                with patch('rilo.trajectory_protocol._verify_live_source',side_effect=AssertionError('expensive source traversal')),patch('rilo.resource_provision.observe_resources',side_effect=AssertionError('expensive capacity traversal')):
                    for kind in ('work_start','work_end','control'):
                        owner.check_boundary(kind)
                        owner.observe_peak(10**15)
                        with self.assertRaises(TrajectoryResourceStop):owner.check_boundary(kind)
                        owner.observed_peak=0
                    with self.assertRaisesRegex(AssertionError,'source traversal'):owner.check_boundary('row')

    def test_new_stage_cannot_wrap_capped_payload_or_promote_fixture_claim(self):
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_evidence import finalize_stage_receipt
        from tests.test_trajectory_config import fixture_config
        for failure in ('capped_config','claim'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
                root=Path(config['artifact_root'])
                with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                    payload_config=config
                    if failure=='capped_config':
                        payload_config=fixture_config(tmp);payload_config['artifact_root']=str(root)
                    value=dict(schema_version=1,kind='trajectory_stage_v1',config=payload_config,provenance=owner.provenance,
                        elapsed_ns=1,accounting_status='exact',resource_passed=True,peak_rss_bytes=0,claim_eligible=failure=='claim')
                    with self.assertRaises(IntegrityError):
                        finalize_stage_receipt(root,'trajectory_stage_v1',value,root/'run-result.json',config=config,execution=owner)


def protocol_source(protocol):
    return json.loads(Path(protocol['provenance_evidence']['path']).read_text())['source_manifest']


class ResultsFirstReviewFixTests(unittest.TestCase):
    @staticmethod
    def stage_value(config,owner):
        return dict(schema_version=1,kind='trajectory_stage_v1',config=config,provenance=owner.provenance,
            artifact_root=str(owner.root),elapsed_ns=0,accounting_status='exact',resource_passed=True,
            peak_rss_bytes=0,claim_eligible=False)

    @staticmethod
    def retained_bytes(root):
        return sum(p.stat().st_size for p in root.rglob('*') if p.is_file())

    @staticmethod
    def long_history(root,config):
        pair=canonical(dict(kind='start',configuration_hash=digest(config)))+b'\n'
        pair+=canonical(dict(kind='end',configuration_hash=digest(config),elapsed_ns=1))+b'\n'
        (root/'execution-suite.jsonl').write_bytes(pair*400)

    def test_long_closed_history_is_measured_before_bounded_terminal_writes(self):
        import rilo.trajectory_evidence as evidence
        from rilo.trajectory_execution_scope import _open_stage_execution
        from time import perf_counter_ns
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root']);self.long_history(root,config)
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                offset=[0];boundary={};writes=[];original_write=evidence._atomic_write;original_check=owner.check_boundary
                journal=root/'run-result-finalization.jsonl'
                def occupied():return self.retained_bytes(root)
                def free(_):
                    if not boundary:return SimpleNamespace(free=10**10)
                    # Exactly 64KiB plus 32 bytes of measured free growth remains.
                    return SimpleNamespace(free=3*10**9+65536+32-(occupied()-boundary['occupied']))
                def check(kind):
                    if kind=='finalization':
                        boundary.update(occupied=occupied(),journal_bytes=journal.stat().st_size)
                    return original_check(kind)
                def write(path,raw,**kwargs):
                    result=original_write(path,raw,**kwargs)
                    if boundary:writes.append((str(path),len(raw)))
                    if Path(path).name.startswith('execution-') and len(raw)>65536:offset[0]+=20000*10**9
                    return result
                with patch.object(owner,'check_boundary',side_effect=check),patch.object(evidence,'_atomic_write',side_effect=write), \
                     patch('rilo.trajectory_execution_scope.perf_counter_ns',side_effect=lambda:perf_counter_ns()+offset[0]), \
                     patch('rilo.resource_provision.shutil.disk_usage',side_effect=free):
                    result=evidence.finalize_stage_receipt(root,'trajectory_stage_v1',self.stage_value(config,owner),
                        root/'run-result.json',config=config,execution=owner)
                    terminal_bytes=sum(size for _,size in writes)+journal.stat().st_size-boundary['journal_bytes']
                    self.assertLessEqual(terminal_bytes,65536)
                    self.assertTrue(result['resource_passed'])
                    self.assertGreaterEqual(result['elapsed_ns'],20000*10**9)
                    self.assertEqual(result['finalization']['retained_bytes'],boundary['occupied'])
                    self.assertGreater(boundary['occupied'],89200)
                    self.assertFalse(any(Path(path).name.startswith('execution-') for path,_ in writes))

    def test_snapshot_growth_shortage_cannot_publish_a_passing_seal(self):
        import rilo.trajectory_evidence as evidence
        from rilo.trajectory_execution_scope import _open_stage_execution
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root']);self.long_history(root,config)
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                bulk=[False];original=evidence._atomic_write
                def write(path,raw,**kwargs):
                    result=original(path,raw,**kwargs)
                    if Path(path).name.startswith('execution-') and len(raw)>65536:bulk[0]=True
                    return result
                def free(_):return SimpleNamespace(free=3*10**9+65535 if bulk[0] else 10**10)
                with patch.object(evidence,'_atomic_write',side_effect=write),patch('rilo.resource_provision.shutil.disk_usage',side_effect=free):
                    with self.assertRaises((GateError,ValueError)):
                        evidence.finalize_stage_receipt(root,'trajectory_stage_v1',self.stage_value(config,owner),
                            root/'run-result.json',config=config,execution=owner)
                    self.assertFalse((root/'run-result-admission.json').exists())

    @staticmethod
    def rebind_graph(ref,seal,destination,*,payload_updates=None):
        """Rehash the entire local graph while retaining its original authority."""
        from rilo.trajectory_evidence import read_receipt,publish_receipt,file_reference
        payload,arrays=read_receipt(ref);payload.update(payload_updates or {})
        destination.mkdir(parents=True,exist_ok=True)
        rebound=publish_receipt(destination,ref['kind'],payload,arrays)
        seal=copy.deepcopy(seal);seal['raw']=rebound
        def copy_snapshot(item):
            path=destination/'trajectory_evidence'/Path(item['path']).name
            path.write_bytes(Path(item['path']).read_bytes())
            return file_reference(path)
        if 'operation_journals' in seal:
            seal['operation_journals']=[copy_snapshot(item) for item in seal['operation_journals']]
        else:
            index=json.loads(Path(seal['operation_journal_index']['path']).read_text())
            for entry in index['journals']:entry['snapshot']=copy_snapshot(entry['snapshot'])
            path=destination/'trajectory_evidence'/('operation-journals-'+digest(index)+'.json')
            path.write_bytes(canonical(index));seal['operation_journal_index']=file_reference(path)
        events=[json.loads(line) for line in Path(seal['journal']['path']).read_text().splitlines()]
        events[-1]['raw']=rebound
        journal=destination/Path(seal['journal']['path']).name
        journal.write_bytes(b'\n'.join(canonical(event) for event in events)+b'\n')
        seal['journal']=file_reference(journal)
        (destination/payload['finalization_pointer']).write_bytes(_envelope('trajectory_stage_finalization_v2',seal))
        return rebound

    def test_relocated_whole_stage_graph_cannot_borrow_original_provision(self):
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_evidence import finalize_stage_receipt,read_stage_receipt
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_report_read import _ReportReadScope
        for mutation in ('relocated_graph','foreign_top_level_root'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
                root=Path(config['artifact_root']);foreign=Path(tmp).resolve()/'unprovisioned'
                with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                    result=finalize_stage_receipt(root,'trajectory_stage_v1',self.stage_value(config,owner),
                        root/'run-result.json',config=config,execution=owner)
                ref=json.loads((root/'run-result.json').read_text())
                forged=self.rebind_graph(ref,result['finalization'],foreign if mutation=='relocated_graph' else root,
                    payload_updates={'artifact_root':str(foreign)} if mutation=='foreign_top_level_root' else None)
                with self.subTest(reader='direct'),self.assertRaises(IntegrityError):read_stage_receipt(forged)
                with self.subTest(reader='cold_closure'),self.assertRaises(IntegrityError):
                    closure=EvidenceClosure();closure.walk(forged);closure.result()
                with _ReportReadScope() as reader:
                    with self.subTest(reader='owned_read'),self.assertRaises(IntegrityError):reader.stage_payload(forged)
                with _ReportReadScope() as reader:
                    with self.subTest(reader='owned_closure'),self.assertRaises(IntegrityError):
                        closure=EvidenceClosure(_report_read=reader);closure.walk(forged);closure.result()

    def test_cold_stage_reader_checks_combined_terminal_bytes(self):
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_evidence import finalize_stage_receipt,read_stage_receipt,file_reference
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_report_read import _ReportReadScope
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root'])
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                result=finalize_stage_receipt(root,'trajectory_stage_v1',self.stage_value(config,owner),
                    root/'run-result.json',config=config,execution=owner)
            ref=json.loads((root/'run-result.json').read_text());seal=copy.deepcopy(result['finalization'])
            journal=Path(seal['journal']['path']);lines=journal.read_bytes().splitlines(keepends=True)
            lines[-1]=b' '*65536+lines[-1];journal.write_bytes(b''.join(lines));seal['journal']=file_reference(journal)
            (root/'run-result-admission.json').write_bytes(_envelope('trajectory_stage_finalization_v2',seal))
            with self.assertRaises(IntegrityError):read_stage_receipt(ref)
            with _ReportReadScope() as reader,self.assertRaises(IntegrityError):
                closure=EvidenceClosure(_report_read=reader);closure.walk(ref);closure.result()

    def test_terminal_combined_bound_is_checked_before_either_write(self):
        import rilo.trajectory_evidence as evidence
        from rilo.trajectory_execution_scope import _open_stage_execution
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root'])
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                original=evidence._envelope
                def padded(kind,payload):
                    raw=original(kind,payload)
                    return raw+b' '*(65536-len(raw)) if kind=='trajectory_stage_finalization_v2' else raw
                with patch.object(evidence,'_envelope',side_effect=padded):
                    with self.assertRaises(IntegrityError):
                        evidence.finalize_stage_receipt(root,'trajectory_stage_v1',self.stage_value(config,owner),
                            root/'run-result.json',config=config,execution=owner)
                self.assertEqual(len((root/'run-result-finalization.jsonl').read_bytes().splitlines()),1)
                self.assertFalse((root/'run-result-admission.json').exists())

    def test_exact_open_prefix_and_index_are_retained_by_cold_and_owned_closure(self):
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_evidence import finalize_stage_receipt,file_reference
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_report_read import _ReportReadScope
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            root=Path(config['artifact_root']);self.long_history(root,config)
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                result=finalize_stage_receipt(root,'trajectory_stage_v1',self.stage_value(config,owner),
                    root/'run-result.json',config=config,execution=owner)
                index_ref=result['finalization']['operation_journal_index'];index=json.loads(Path(index_ref['path']).read_text())
                current=next(e for e in index['journals'] if e['origin']==str(owner.journal))
                self.assertEqual(Path(current['snapshot']['path']).read_bytes(),owner.journal.read_bytes())
                self.assertEqual(json.loads(owner.journal.read_bytes().splitlines()[-1])['kind'],'start')
            ref=json.loads((root/'run-result.json').read_text())
            closure=EvidenceClosure();closure.walk(ref);cold=closure.result()
            self.assertIn(index_ref,cold)
            for entry in index['journals']:self.assertIn(entry['snapshot'],cold)
            self.assertNotIn(file_reference(owner.journal),cold)
            with _ReportReadScope() as reader:
                closure=EvidenceClosure(_report_read=reader);closure.walk(ref)
                self.assertEqual(closure.result(),cold)

    def test_rehashed_prefix_index_cannot_hide_unknown_or_foreign_operation_tails(self):
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_evidence import finalize_stage_receipt,read_stage_receipt,file_reference
        from rilo.trajectory_report_read import _ReportReadScope
        for mutation in ('earlier_open','closed_current','foreign_config','open_prior','duplicate_origin','missing_current','foreign_origin'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
                root=Path(config['artifact_root']);self.long_history(root,config)
                with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                    result=finalize_stage_receipt(root,'trajectory_stage_v1',self.stage_value(config,owner),
                        root/'run-result.json',config=config,execution=owner)
                ref=json.loads((root/'run-result.json').read_text());seal=copy.deepcopy(result['finalization'])
                index=json.loads(Path(seal['operation_journal_index']['path']).read_text())
                entry=next(e for e in index['journals'] if e['origin']==index['current_journal'])
                raw=Path(entry['snapshot']['path']).read_bytes()
                if mutation=='earlier_open':raw=raw+raw
                elif mutation=='closed_current':raw+=canonical(dict(kind='end',configuration_hash=digest(config),elapsed_ns=0))+b'\n'
                elif mutation=='foreign_config':raw=canonical(dict(kind='start',configuration_hash='0'*64))+b'\n'
                elif mutation=='open_prior':
                    entry=next(e for e in index['journals'] if e['origin']!=index['current_journal'])
                    raw=Path(entry['snapshot']['path']).read_bytes()+canonical(dict(kind='start',configuration_hash=digest(config)))+b'\n'
                elif mutation=='duplicate_origin':index['journals'].append(copy.deepcopy(entry))
                elif mutation=='missing_current':index['journals'].remove(entry)
                elif mutation=='foreign_origin':entry['origin']=str(Path(tmp)/'outside'/'execution-phase.jsonl')
                snapshot=root/'trajectory_evidence'/('execution-'+digest(raw.decode())+'.jsonl')
                snapshot.write_bytes(raw);entry['snapshot']=file_reference(snapshot)
                path=root/'trajectory_evidence'/('operation-journals-'+digest(index)+'.json')
                path.write_bytes(canonical(index));seal['operation_journal_index']=file_reference(path)
                (root/'run-result-admission.json').write_bytes(_envelope('trajectory_stage_finalization_v2',seal))
                with self.assertRaises(IntegrityError):read_stage_receipt(ref)
                with _ReportReadScope() as reader,self.assertRaises(IntegrityError):reader.stage_payload(ref)
