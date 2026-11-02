"""Self-contained regression fixtures for owned execution and frozen interruption."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rilo.artifacts import SuiteStore
from rilo.provenance import build_provenance
from rilo.trajectories import execute_trajectory_suite
from rilo.trajectory_report_inputs import REPORT_STAGES, build_trajectory_report_input
from rilo.trajectory_reporting import assemble_trajectory_report
from tests.test_trajectories import settings


class ExecutionRecoveryTests(unittest.TestCase):
    def test_suite_admission_archive_cost_is_constant_in_rows(self):
        # Each cold admission emulates deserializing the actual 188 retained trials.
        # Running real tiny rows pins the public/private orchestration boundary.
        from rilo.trajectories import admit_execution
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);prov,_=build_provenance(c);loads=[]
            archive=[json.dumps({'setting':i,'products':[i,0]}) for i in range(188)]
            def cold(*args,**kwargs):
                loads.extend(json.loads(raw) for raw in archive)
                return admit_execution(*args,**kwargs)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                with patch('rilo.trajectories.admit_execution',side_effect=cold):
                    execute_trajectory_suite(c,21,store)
            self.assertLessEqual(len(loads),3*188,'deep archive validation multiplied by rows')

    def test_incomplete_without_affirmative_accounting_is_not_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            stages={s:dict(status='not_run',reason='not authorized',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
            stages['development']['status']='incomplete'
            stages['development']['reason']='interrupted; no exact boundary accounting'
            root=Path(tmp)/'input'
            build_trajectory_report_input(root/'report-input.json',stages=stages,controls_reason='not run')
            tables,_,_=assemble_trajectory_report([root])
            self.assertFalse(tables['resources']['accounting_complete'])

    def test_resource_boundary_prevents_data_and_partial_suite(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);prov,_=build_provenance(c)
            # Existing public budget accepts a huge process peak until after rows.
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                with patch('rilo.runner._whole_peak',return_value=2**50), patch('rilo.trajectories.generate_regression_case') as draw:
                    try:execute_trajectory_suite(c,21,store)
                    except Exception:pass
                    self.assertEqual(draw.call_count,0,'resource gate ran after task preparation')

    def test_frozen_four_partial_rows_journals_and_pure_report(self):
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol
        from rilo.trajectory_evidence import file_reference
        from rilo.provenance import canonical,digest
        from rilo.artifacts import SuiteKey,IntegrityError
        from rilo.trajectories import run_twins,_row_path
        from tests.test_trajectories import case,request
        import rilo.trajectory_unfinished as unfinished
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(Path(tmp)/'raw');p=prepare_trajectory_protocol(c)
            authorize_trajectory_protocol(p,c['protocol_path']);pref=file_reference(c['protocol_path'])
            root=Path(c['artifact_root']);data=case(c);refs=[]
            with SuiteStore(root,p['provenance'],row_schema='trajectory_v1') as store:
                for method in c['method_configs'][:4]:
                    row=run_twins(data.task,request(c,data,method['method_id']),store)
                    from rilo.artifacts import RowKey
                    key=RowKey(**{k:row[k] for k in ('run_id','replication_id','phase','suite_id','case_id','method_id','mass_id')})
                    refs.append(file_reference(_row_path(store,key)))
            marker=root/'stage-start.json';marker.write_bytes(canonical(dict(configuration_hash=digest(c))))
            key=SuiteKey(11,0,'trajectories',21);journal=root/('suite-cost-'+digest(key.to_json())+'.jsonl')
            journal.write_bytes(b'{"kind":"start"}\n');original=journal.read_bytes()
            args=dict(protocol=pref,reason='interrupted operation',stage_start=file_reference(marker),suite_journals=[file_reference(journal)],terminal_rows=refs)
            with self.assertRaisesRegex(IntegrityError,'journal'):
                unfinished.snapshot_unfinished_stage(Path(tmp)/'omit.json',**dict(args,suite_journals=[]))
            ref=unfinished.snapshot_unfinished_stage(Path(tmp)/'snapshot'/'unfinished.json',**args)
            value=unfinished.read_unfinished_stage(ref)
            self.assertEqual(len(value['terminal_rows']),4);self.assertEqual(value['completed_suite_ids'],[])
            self.assertEqual(value['known_elapsed_ns'],0);self.assertFalse(value['accounting_complete'])
            self.assertEqual(journal.read_bytes(),original)
            stages={s:dict(status='not_run',reason='not authorized',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
            stages['development']=dict(status='incomplete',reason='stopped',receipts=[],protocols=[pref],attempts=[ref])
            destination=Path(tmp)/'input';build_trajectory_report_input(destination/'report-input.json',stages=stages,controls_reason='not run')
            before=assemble_trajectory_report([destination])[0]
            journal.write_bytes(original+b'{"kind":"finalization_start"}\n{"kind":"end","elapsed_ns":20,"finalization_elapsed_ns":2}\n')
            with patch('rilo.provenance.discover',side_effect=AssertionError('historical discovery')),patch('rilo.trajectories.generate_regression_case',side_effect=AssertionError('historical RNG')):
                after=assemble_trajectory_report([destination])[0]
            self.assertEqual(before,after);self.assertEqual(after['runs'],[])
            self.assertEqual(after['resources']['unfinished_stages'][0]['partial_row_count'],4)
            self.assertFalse(after['resources']['resource_ceiling_certified'])
            archive=Path(value['suite_journals'][0]['archive']['path']);archive.write_bytes(b'corrupt')
            with self.assertRaises(IntegrityError):unfinished.read_unfinished_stage(ref)

    def test_controlled_training_matches_pure_engine_and_stops_before_work(self):
        import numpy as np
        from tests.test_trajectories import case
        from rilo.trajectories import run_training_pair,_run_training_pair_in_execution,rewrite_provider
        from rilo.trajectory_execution_scope import _open_stage_execution,TrajectoryResourceStop
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);batch=data.task.batch_view()
            rewrites=tuple(rewrite_provider(c,data.descriptor)(i) for i in range(3))
            with _open_stage_execution(c,purpose='selection',operation_kind='selection') as owner:
                for method in c['method_configs']:
                    if method['family']=='direct':continue
                    args=(batch,method,c['numerics'],8,[1,3,5],rewrites)
                    pure=run_training_pair(*args);controlled=_run_training_pair_in_execution(*args,execution=owner)
                    self.assertEqual(pure['score'],controlled['score']);self.assertEqual(pure['training_auc'],controlled['training_auc'])
                    for arm in ('rewritten','unrewritten'):
                        np.testing.assert_array_equal(pure['products'][arm],controlled['products'][arm])
                        self.assertEqual(pure['progress'][arm]['gradient_evaluations'],controlled['progress'][arm]['gradient_evaluations'])
                original=owner.check_boundary;seen=[]
                def boundary(kind):
                    seen.append(kind)
                    if kind=='work_start':raise TrajectoryResourceStop('fixture transaction budget')
                    return original(kind)
                with patch.object(owner,'check_boundary',side_effect=boundary):
                    with self.assertRaises(TrajectoryResourceStop):_run_training_pair_in_execution(*args,execution=owner)
                self.assertEqual(seen[-1],'work_start')

    def test_private_owner_rejects_configuration_protocol_store_and_closed_reuse(self):
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol
        from rilo.artifacts import IntegrityError
        from rilo.trajectories import _run_twins_in_execution
        from tests.test_trajectories import case,request
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);p=prepare_trajectory_protocol(c);authorize_trajectory_protocol(p,c['protocol_path'])
            data=case(c)
            with SuiteStore(Path(c['artifact_root']),p['provenance'],row_schema='trajectory_v1') as store:
                with _open_stage_execution(c,purpose='study',operation_kind='suite',store=store) as owner:
                    execution=owner.suite(21,store);r=request(c,data,'gd_raw')
                    changed=copy.deepcopy(r);changed['run_config']['method_configs'][0]['rate']=.2
                    with self.assertRaises(IntegrityError):_run_twins_in_execution(data.task,changed,store,execution)
                    raw=Path(c['protocol_path']).read_bytes();Path(c['protocol_path']).write_bytes(raw+b' ')
                    with self.assertRaises(IntegrityError):_run_twins_in_execution(data.task,r,store,execution)
                    Path(c['protocol_path']).write_bytes(raw)
                    with self.assertRaises(IntegrityError):execution.fresh(c,object())
                with self.assertRaises(IntegrityError):_run_twins_in_execution(data.task,r,store,execution)


class ArchiveAndBudgetTests(unittest.TestCase):
    def test_real_188_setting_closure_is_read_twice_per_suite_and_cold_on_cache(self):
        from rilo.trajectory_evidence import publish_receipt,finalize_stage_receipt,read_receipt
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol
        from rilo.trajectory_tuning import materialize_selected_config
        from rilo.provenance import digest
        from rilo.artifacts import IntegrityError
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp:
            search=settings(Path(tmp)/'search');prov,_=build_provenance(search);trials=[]
            for i in range(188):
                summary=dict(exponent=i/2,score=float(i))
                ref=publish_receipt(search['artifact_root'],'trajectory_trial_v1',dict(summary=summary),{'product':np.eye(2)})
                trials.append(dict(summary,receipt=ref))
            value=dict(schema_version=1,provenance=prov,search_config=search,selected_methods=search['method_configs'],
                selected_rates_hash=digest(search['method_configs']),profiles=[dict(trials=trials[i::18]) for i in range(18)],primary_eligible=False,
                artifact_root=str(Path(search['artifact_root']).resolve()),elapsed_ns=0,peak_rss_bytes=0,
                accounting_status='exact',resource_passed=True,evidence=[])
            pointer=Path(search['artifact_root'])/'selection.json'
            finalize_stage_receipt(search['artifact_root'],'trajectory_selection_v1',value,pointer,config=search)
            c=materialize_selected_config(search,json.loads(pointer.read_text()),artifact_root=Path(tmp)/'selected',protocol_path=Path(tmp)/'selected-protocol.json')
            p=prepare_trajectory_protocol(c);authorize_trajectory_protocol(p,c['protocol_path']);calls=[]
            def counted(ref,*args,**kwargs):
                if ref.get('kind')=='trajectory_trial_v1':calls.append(ref['sha256'])
                return read_receipt(ref,*args,**kwargs)
            with SuiteStore(Path(c['artifact_root']),p['provenance'],row_schema='trajectory_v1') as store:
                with patch('rilo.trajectory_protocol.read_receipt',side_effect=counted):
                    execute_trajectory_suite(c,21,store)
                    self.assertEqual(len(calls),2*188)
                    execute_trajectory_suite(c,21,store)
                    self.assertEqual(len(calls),3*188)
                path=Path(trials[0]['receipt']['path']);path.write_bytes(path.read_bytes()+b' ')
                with patch('rilo.provenance.discover',side_effect=AssertionError('discovery after corrupt archive')),patch('rilo.trajectories.generate_regression_case',side_effect=AssertionError('draw')):
                    with self.assertRaises(IntegrityError):execute_trajectory_suite(c,22,store)

    def test_storage_and_fake_clock_stop_before_rows_without_committing_suite(self):
        from rilo.trajectory_execution_scope import _open_stage_execution,TrajectoryResourceStop
        from rilo.trajectories import _execute_trajectory_suite_in_execution
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                owner=_open_stage_execution(c,purpose='study',operation_kind='suite',store=store)
                with patch('rilo.runner._storage_bytes',return_value=c['resources']['storage_budget_bytes']):
                    with self.assertRaises(TrajectoryResourceStop):_execute_trajectory_suite_in_execution(c,21,store,owner)
                owner.runtime_limit_ns=owner.cumulative_ns+1
                with patch('rilo.trajectories.generate_regression_case',side_effect=AssertionError('draw after deadline')):
                    with self.assertRaises(TrajectoryResourceStop):_execute_trajectory_suite_in_execution(c,21,store,owner)
                self.assertEqual(store.recover()['completed_suites'],0)


class TransactionStopTests(unittest.TestCase):
    def test_stop_after_transaction_retains_checkpoint_without_terminal_or_suite(self):
        from rilo import trajectory_execution_scope as scope
        from rilo.trajectories import run_twins
        from tests.test_trajectories import case,request
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c);clock=[0];events=[]
            original=scope._StageExecution.check_boundary
            def boundary(owner,kind):
                if kind=='work_end':
                    events.append(kind)
                    if len(events)==2:clock[0]=owner.runtime_limit_ns
                return original(owner,kind)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                with patch.object(scope,'perf_counter_ns',side_effect=lambda:clock[0]),patch.object(scope._StageExecution,'check_boundary',boundary):
                    with self.assertRaises(scope.TrajectoryResourceStop):run_twins(data.task,request(c,data,'gd_raw'),store)
                self.assertEqual(len(events),2)
                self.assertEqual(list(store.root.glob('terminal-row-*.json')),[])
                self.assertTrue(list(store.root.glob('twin-*.json')))
                self.assertEqual(store.recover()['completed_suites'],0)

    def test_unfinished_operation_prefix_cannot_certify_exact_prior_cost(self):
        from rilo.trajectory_evidence import finalize_stage_receipt,resource_totals
        from rilo.provenance import canonical,digest
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);prov,_=build_provenance(c);root=Path(c['artifact_root']);pointer=root/'run-result.json'
            value=dict(provenance=prov,config=c,artifact_root=str(root),elapsed_ns=20,peak_rss_bytes=0,accounting_status='exact',resource_passed=True)
            finalize_stage_receipt(root,'trajectory_stage_v1',value,pointer,config=c)
            journal=root/'execution-phase.jsonl';journal.write_bytes(canonical(dict(kind='start',configuration_hash=digest(c)))+b'\n')
            totals=resource_totals([json.loads(pointer.read_text())]);self.assertFalse(totals['accounting_complete'])
            self.assertGreaterEqual(totals['prior_scientific_elapsed_ns'],20)
