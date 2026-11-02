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
                for method in [m for m in c['method_configs'] if m['method_id'] in ('least_squares_qr','dense_gd','trace_exponential','symmetric_normalized')]:
                    row=run_twins(data.task,request(c,data,method['method_id']),store)
                    from rilo.artifacts import RowKey
                    key=RowKey(**{k:row[k] for k in ('run_id','replication_id','phase','suite_id','case_id','method_id','mass_id')})
                    refs.append(file_reference(_row_path(store,key)))
            marker=root/'stage-start.json';marker.write_bytes(canonical(dict(configuration_hash=digest(c))))
            key=SuiteKey(11,0,'trajectories',21);journal=root/('suite-cost-'+digest(key.to_json())+'.jsonl')
            journal.write_bytes(b'{"kind":"start"}\n');original=journal.read_bytes()
            observation=Path(tmp)/'operator-observation.json'
            observation.write_bytes(canonical(dict(kind='operator_stop_observation_v1',run_id=c['run_id'],replication_id=c['replication_id'],
                accounting_status='lower_bound_unknown_unfinished_work',scientific_receipt=False,controller_directed=True,
                completed_suites=0,run_result_exists=False,planned_suites=2,planned_rows_per_suite=18,
                known_finalized_prior_scientific_elapsed_ns=123456,known_prior_retained_artifact_bytes=12,
                session_id=123,pid=456,pid_absent_after_exit=True,signal='SIGINT',exit_code=130,
                signal_time_utc='2026-01-01T00:00:00Z',reason='temporary fixture interruption',archived_logs={'development.log':'0'*64},
                stage_start=dict(file_reference(marker),mtime_utc='2026-01-01T00:00:00Z'),
                suite_journals=[dict(file_reference(journal),text=journal.read_text())],
                terminal_rows=[dict(r,case_id='tr-s000-d0',mtime_utc='2026-01-01T00:00:00Z') for r in refs])))
            observed_bytes=observation.read_bytes()
            args=dict(protocol=pref,reason='interrupted operation',stage_start=file_reference(marker),suite_journals=[file_reference(journal)],terminal_rows=refs,observation=file_reference(observation))
            with self.assertRaisesRegex(IntegrityError,'journal'):
                unfinished.snapshot_unfinished_stage(Path(tmp)/'omit.json',**dict(args,suite_journals=[]))
            import os
            alias=Path(tmp)/'alias'/'unfinished_archives';alias.mkdir(parents=True)
            os.link(observation,alias/(args['observation']['sha256']+'.bin'))
            with self.assertRaisesRegex(IntegrityError,'aliases'):
                unfinished.snapshot_unfinished_stage(alias.parent/'unfinished.json',**args)
            invalid=Path(tmp)/'invalid-observation.json';bad=json.loads(observed_bytes);bad['scientific_receipt']=True
            invalid.write_bytes(canonical(bad))
            with self.assertRaisesRegex(IntegrityError,'non-scientific'):
                unfinished.snapshot_unfinished_stage(Path(tmp)/'invalid-snapshot.json',**dict(args,observation=file_reference(invalid)))
            ref=unfinished.snapshot_unfinished_stage(Path(tmp)/'snapshot'/'unfinished.json',**args)
            value=unfinished.read_unfinished_stage(ref)
            self.assertEqual(len(value['terminal_rows']),4);self.assertEqual(value['completed_suite_ids'],[])
            self.assertEqual(value['known_elapsed_ns'],0);self.assertFalse(value['accounting_complete'])
            self.assertEqual(journal.read_bytes(),original)
            self.assertEqual(observation.read_bytes(),observed_bytes)
            self.assertEqual(Path(value['observation']['archive']['path']).suffix,'.bin')
            self.assertEqual(Path(value['observation']['archive']['path']).read_bytes(),observed_bytes)
            self.assertFalse(value['observation']['scientific_receipt'])
            self.assertFalse(value['observation']['observation_eligible'])
            self.assertTrue({str(marker),str(journal),str(observation)}.isdisjoint({r['path'] for r in value['closure']}))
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
            from rilo.trajectory_execution_scope import _operation_accounting
            self.assertEqual(after['resources']['scientific_elapsed_ns'],_operation_accounting(root)['known_elapsed_ns'])  # Four real owner calls, never operator timing hints.
            opaque=Path(value['observation']['archive']['path']);opaque.write_bytes(observed_bytes+b' ')
            with self.assertRaises(IntegrityError):unfinished.read_unfinished_stage(ref)
            opaque.write_bytes(observed_bytes)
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


def recovery_fixture(tmp):
    """Temporary administrative lineage, historical interruption and real audit."""
    from rilo.artifacts import allocate_ids
    from rilo.provenance import canonical,digest
    from rilo.configuration import read_json
    from rilo.trajectory_config import default_config
    from rilo.trajectory_evidence import file_reference,admission_snapshot,allocation_snapshot,ADMISSION_ENCODINGS
    from rilo.trajectory_protocol import prepare_trajectory_protocol,_hash_protocol
    from rilo.trajectory_unfinished import snapshot_unfinished_stage
    from rilo.trajectory_reporting import build_trajectory_report,audit_trajectory_report
    from rilo.trajectory_recovery import prepare_execution_recovery,RUNTIME_NS,STORAGE_BYTES
    import hashlib
    tmp=Path(tmp);admin=tmp/'admin';admin.mkdir();document=admin/'design.txt';document.write_text('fixed prospective fixture')
    records=[];snapshots=[]
    for i in range(3):
        record=dict(schema_version=1,decision_id=f'TRAJ-{i+1:03d}',trajectories_executed=False)
        if i:
            record.update(prior_decision_id=f'TRAJ-{i:03d}',prior_record_sha256=hashlib.sha256(records[-1].encode()).hexdigest() if i==1 else digest(json.loads(records[-1])))
        raw=canonical(record).decode();records.append(raw);path=admin/f'record-{i}.json';path.write_text(raw)
        snapshots.append(dict(decision_id=record['decision_id'],canonical_record_sha256=digest(record),immutable_snapshot=file_reference(path)))
    records.append(canonical(dict(schema_version=1,decision_id='TRAJ-004',actual_study_trajectories_executed=False,
        prior_decision_id='TRAJ-003',prior_record_sha256=digest(json.loads(records[-1])),prior_link_encoding='canonical',
        historical_prior_link_encodings={'TRAJ-002':'raw','TRAJ-003':'canonical'},future_prior_link_encoding='canonical',
        prior_link_encoding_definitions=ADMISSION_ENCODINGS,decision_record_snapshots=snapshots,
        current_prospective_documents=[dict(immutable_snapshot=file_reference(document))])).decode())
    original=admission_snapshot(records,admin)
    old=settings(tmp/'old');p=prepare_trajectory_protocol(old)
    evidence=read_json(Path(p['provenance_evidence']['path']));evidence['source_manifest']={'historical_fixture.py':'0'*64}
    p['provenance']['source_tree_hash']=digest(evidence['source_manifest']);source=admin/'old-source.json';source.write_bytes(canonical(evidence));p['provenance_evidence']=file_reference(source)
    p['seal_hash']=_hash_protocol(p);protocol=Path(old['protocol_path']);protocol.parent.mkdir(parents=True,exist_ok=True);protocol.write_bytes(canonical(p))
    marker=Path(old['artifact_root'])/'stage-start.json';marker.write_bytes(canonical(dict(configuration_hash=digest(old))))
    (Path(old['artifact_root'])/'checkpoint-orphan.bin').write_bytes(b'unreferenced physical space')
    unfinished=snapshot_unfinished_stage(tmp/'old-input'/'unfinished.json',protocol=file_reference(protocol),reason='external stop',stage_start=file_reference(marker),suite_journals=[],terminal_rows=[])
    stages={s:dict(status='not_run',reason='not authorized',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
    stages['development']=dict(status='incomplete',reason='stopped',receipts=[],protocols=[file_reference(protocol)],attempts=[unfinished])
    previous=build_trajectory_report_input(tmp/'old-input'/'report-input.json',stages=stages,controls_reason='not run')
    from rilo.execution_policy import policy_for_config
    legacy_operation=policy_for_config(old)
    build_trajectory_report([tmp/'old-input'],tmp/'old-report',operation_policy=legacy_operation);audit=audit_trajectory_report(tmp/'old-report',operation_policy=legacy_operation);audit_path=admin/'audit.json';audit_path.write_bytes(canonical(audit))
    config=default_config(tmp/'new','development', policy='legacy_capped');config.update(run_id=0,replication_id=0,suite_ids=[10000000],artifact_root=str(tmp/'corrected'/'calibration'))
    config['protocol_path']=str(tmp/'corrected'/'calibration-protocol.json');config['resources']['profiling']['enabled']=True
    for m in config['method_configs']:
        if 'rate' in m:m['rate']=.01
    allocate_ids(Path(config['registry_path']),new_run=True);allocation=allocation_snapshot(config,admin)
    prov,newsource=build_provenance(config);manifest=admin/'repaired-manifest.json';manifest.write_bytes(canonical(newsource['source_manifest']))
    actual=[dict(schema_version=1,decision_id='TRAJ-005',run_id=11,replication_id=0,primary_eligible=False,protected_results_inspected=False),
            dict(schema_version=1,decision_id='TRAJ-006',run_id=11,replication_id=0,accounting_status='lower_bound_unknown_unfinished_work',protected_results_inspected=False)]
    amendment=admin/'amendment.json';amendment.write_bytes(canonical(dict(schema_version=1,kind='trajectory_execution_recovery_amendment_v1',decision_id='TRAJ-007',
        prior_decision_id='TRAJ-006',prior_record_sha256=digest(actual[-1]),prior_link_encoding='canonical',previous_attempt_executed=True,
        corrected_execution_started=False,corrected_attempts=1,additional_runtime_ns=RUNTIME_NS,shared_storage_budget_bytes=STORAGE_BYTES,
        descriptive_only=True,original_admission=original,previous_report_input=previous,previous_report_audit=file_reference(audit_path),
        repaired_source_tree_hash=prov['source_tree_hash'],repaired_source_manifest=file_reference(manifest))))
    ref=prepare_execution_recovery(config,original_admission=original,previous_report_input=previous,
        actual_decision_records=[canonical(v).decode() for v in actual],allocation=allocation,
        prior_storage_roots=[str(tmp/name) for name in ('old','old-input','old-report','admin')],amendment=file_reference(amendment))
    return config,ref


class RecoveryAuthorizationTests(unittest.TestCase):
    def test_typed_authorization_v2_cap_lineage_and_closed_protected_routes(self):
        from rilo.trajectory_recovery import read_execution_recovery,RUNTIME_NS
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol,preflight_execution,admit_execution,freeze_trajectory_protocol,analyze_trajectories,replicate_trajectories
        from rilo.runner import GateError
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            c,ref=recovery_fixture(tmp);value=read_execution_recovery(ref)
            p=prepare_trajectory_protocol(c,purpose='calibration',allocation=value['allocation'],admission=value['original_admission'],execution_recovery=ref)
            self.assertEqual(p['kind'],'trajectory_protocol_v2');authorize_trajectory_protocol(p,c['protocol_path'])
            preflight_execution(c,purpose='calibration');receipt=admit_execution(c,p['provenance'],purpose='calibration')
            self.assertEqual(receipt['runtime_limit_ns'],RUNTIME_NS)
            self.assertEqual(c['resources']['runtime_budget_seconds'],14400)
            self.assertFalse(value['aggregate_original_ceiling_certified'])
            for operation in (lambda:freeze_trajectory_protocol(p,c['protocol_path']),lambda:analyze_trajectories(p),lambda:replicate_trajectories(p)):
                with self.assertRaises((GateError,IntegrityError)):operation()

    def test_every_public_v2_producer_charges_admission_and_starts_before_it(self):
        from rilo.trajectory_recovery import read_execution_recovery,RUNTIME_NS
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol
        from rilo.trajectory_profiles import collect_trajectory_profiles
        from rilo.trajectory_evidence import collect_trajectory_calibration
        from rilo.trajectory_tuning import select_trajectory_rates
        from rilo.trajectory_oracle import collect_eta_controls
        from rilo.trajectory_execution_scope import TrajectoryResourceStop
        from rilo.trajectories import admit_execution
        for name in ('safe','raw','selection','eta','suite','twins'):
            with self.subTest(producer=name),tempfile.TemporaryDirectory() as tmp:
                c,ref=recovery_fixture(tmp);value=read_execution_recovery(ref)
                purpose='calibration';operation='calibration'
                if name in ('selection','eta'):
                    purpose='selection';operation='selection' if name=='selection' else 'eta_controls'
                    c['resources']['profiling']['enabled']=False;c['suite_ids']=[6000000,6000001]
                    c['artifact_root']=value['stage_roots']['selection' if name=='selection' else 'eta-controls']
                    c['protocol_path']=str(Path(value['corrected_root'])/(name+'-protocol.json'))
                if name in ('suite','twins'):
                    purpose='study';operation=name
                    c['resources']['profiling']['enabled']=False;c['suite_ids']=[6000000,6000001]
                    c['artifact_root']=value['stage_roots']['development'];c['protocol_path']=str(Path(value['corrected_root'])/'development-protocol.json')
                priors=synthetic_recovery_prefix(c,value,('calibration',) if name=='eta' else ('calibration','eta-controls') if name=='selection' else ('calibration','eta-controls','selection') if name in ('suite','twins') else ())
                if name in ('suite','twins'):
                    from rilo.provenance import digest
                    c['selection_binding']=dict(receipt_path=priors[-1]['path'],receipt_sha256=priors[-1]['sha256'],selected_rates_hash=digest(c['method_configs']))
                p=prepare_trajectory_protocol(c,purpose=purpose,allocation=value['allocation'],admission=value['original_admission'],execution_recovery=ref,prior_stages=priors)
                authorize_trajectory_protocol(p,c['protocol_path']);clock=[0];started=[]
                if name=='twins':
                    from rilo.trajectory_tasks import generate_regression_case
                    data=generate_regression_case(c,dict(run_id=c['run_id'],replication_id=0,stage='development',suite_id=6000000,stratum_id=0,data_repetition_id=0))
                def expensive(*args,**kwargs):
                    marker=Path(c['artifact_root'])/('execution-'+operation+'.jsonl')
                    self.assertTrue(marker.exists());started.append(marker.read_text())
                    result=admit_execution(*args,**kwargs);clock[0]=RUNTIME_NS
                    return result
                with SuiteStore(Path(c['artifact_root']),p['provenance'],row_schema='trajectory_v1') as store:
                    with patch('rilo.trajectory_execution_scope.perf_counter_ns',side_effect=lambda:clock[0]),patch('rilo.trajectories.admit_execution',side_effect=expensive),patch('rilo.trajectory_tasks.generate_regression_case',side_effect=AssertionError('data after cap')),patch('rilo.trajectories.generate_regression_case',side_effect=AssertionError('data after cap')),patch('rilo.trajectory_profiles._fresh_child',side_effect=AssertionError('child after cap')),patch('rilo.trajectory_steps.finite_controls',side_effect=AssertionError('control after cap')):
                        with self.assertRaises(TrajectoryResourceStop):
                            if name=='safe':collect_trajectory_calibration(c)
                            elif name=='raw':collect_trajectory_profiles(c)
                            elif name=='selection':select_trajectory_rates(c,store)
                            elif name=='eta':collect_eta_controls(c,Path(c['artifact_root'])/'eta-controls.json')
                            elif name=='suite':execute_trajectory_suite(c,6000000,store)
                            else:
                                from rilo.trajectories import run_twins
                                from rilo.artifacts import SuiteKey
                                run_twins(data.task,dict(schema_version=1,run_config=c,suite_key=SuiteKey(c['run_id'],0,'trajectories',6000000).to_json(),case_descriptor=data.descriptor,method_id='gd_raw'),store)
                self.assertEqual(len(started),1)

    def test_recovery_rejects_changed_cap_audit_and_inventory_arithmetic(self):
        from rilo.trajectory_recovery import read_execution_recovery
        from rilo.trajectory_evidence import read_receipt,publish_receipt
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            c,ref=recovery_fixture(tmp);value,_=read_receipt(ref)
            for field,replacement in [('additional_runtime_ns',14400*10**9),('prior_retained_artifact_bytes',0),('aggregate_original_ceiling_certified',True),('run_id',11),('provenance',dict(value['provenance'],generator_hash='f'*64))]:
                changed=copy.deepcopy(value);changed[field]=replacement
                bad=publish_receipt(Path(tmp)/field,'trajectory_execution_recovery_v1',changed)
                with self.assertRaises(IntegrityError):read_execution_recovery(bad)
            amendment=Path(value['amendment']['path']);amendment.write_bytes(amendment.read_bytes()+b' ')
            with self.assertRaises(IntegrityError):read_execution_recovery(ref)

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

class RecoveryPrefixTests(unittest.TestCase):
    def test_selection_cannot_omit_fresh_calibration_and_eta_prefix(self):
        from rilo.trajectory_recovery import read_execution_recovery
        from rilo.trajectory_protocol import prepare_trajectory_protocol
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            c,ref=recovery_fixture(tmp);value=read_execution_recovery(ref)
            c['resources']['profiling']['enabled']=False;c['suite_ids']=[6000000,6000001]
            c['artifact_root']=value['stage_roots']['selection'];c['protocol_path']=str(Path(value['corrected_root'])/'selection-protocol.json')
            with self.assertRaisesRegex(IntegrityError,'prior|prefix'):
                prepare_trajectory_protocol(c,purpose='selection',allocation=value['allocation'],admission=value['original_admission'],execution_recovery=ref)


def synthetic_recovery_prefix(config,authorization,names):
    """Administrative finalized-cost fixtures, no scientific data or observations."""
    from rilo.trajectory_evidence import finalize_stage_receipt,begin_producer_attempt
    from rilo.provenance import build_provenance
    refs=[]
    for name in names:
        c=copy.deepcopy(config);c['artifact_root']=authorization['stage_roots'][name]
        c['resources']['profiling']['enabled']=name=='calibration'
        c['suite_ids']=[10000000] if name=='calibration' else [6000000,6000001]
        c['protocol_path']=str(Path(authorization['corrected_root'])/(name+'-fixture-protocol.json'))
        kind={'calibration':'trajectory_calibration_v1','eta-controls':'trajectory_eta_controls_v1','selection':'trajectory_selection_v1'}[name]
        pointer=Path(c['artifact_root'])/(name+'.json')
        prov,_=build_provenance(c)
        attempt=begin_producer_attempt(c,pointer,kind) if name!='selection' else None
        value=dict(schema_version=1,config=c,provenance=prov,artifact_root=c['artifact_root'],elapsed_ns=0,
            peak_rss_bytes=0,accounting_status='exact',resource_passed=True,attempt=attempt,evidence=[])
        if name=='selection':
            from rilo.provenance import digest
            value.pop('attempt');value.update(search_config=c,selected_methods=c['method_configs'],
                selected_rates_hash=digest(c['method_configs']),profiles=[],primary_eligible=False)
        finalize_stage_receipt(c['artifact_root'],kind,value,pointer,config=c)
        refs.append(json.loads(pointer.read_text()))
    return refs

class RecoverySingleAttemptTests(unittest.TestCase):
    def test_same_amendment_cannot_authorize_second_corrected_run(self):
        from rilo.trajectory_recovery import read_execution_recovery,prepare_execution_recovery
        from rilo.trajectory_evidence import allocation_snapshot
        from rilo.artifacts import allocate_ids,IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            c,ref=recovery_fixture(tmp);value=read_execution_recovery(ref)
            c['run_id'],_=allocate_ids(Path(c['registry_path']),new_run=True)
            c['artifact_root']=str(Path(tmp)/'second-corrected'/'calibration')
            allocation=allocation_snapshot(c,Path(tmp)/'second-admin')
            with self.assertRaisesRegex(IntegrityError,'already|attempt|bound'):
                prepare_execution_recovery(c,original_admission=value['original_admission'],previous_report_input=value['previous_report_input'],
                    actual_decision_records=[Path(r['path']).read_text() for r in value['actual_decision_records']],allocation=allocation,
                    prior_storage_roots=value['prior_storage_roots'],amendment=value['amendment'])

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

class RecoveryInventoryPurityTests(unittest.TestCase):
    def test_later_orphan_space_changes_do_not_change_history_but_block_cold_producer(self):
        from rilo.trajectory_recovery import read_execution_recovery
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol
        from rilo.trajectory_evidence import file_reference,collect_trajectory_calibration
        from rilo.provenance import canonical
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            c,ref=recovery_fixture(tmp);recovery=read_execution_recovery(ref)
            p=prepare_trajectory_protocol(c,purpose='calibration',allocation=recovery['allocation'],admission=recovery['original_admission'],execution_recovery=ref)
            authorize_trajectory_protocol(p,c['protocol_path'])
            stages={s:dict(status='not_run',reason='not authorized',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
            stages['calibration']=dict(status='incomplete',reason='authorized only',receipts=[],protocols=[file_reference(c['protocol_path'])],attempts=[])
            target=Path(tmp)/'corrected-input';build_trajectory_report_input(target/'report-input.json',stages=stages,controls_reason='not run')
            before=canonical(assemble_trajectory_report([target])[0])
            orphan=Path(tmp)/'old'/'runs'/'trajectories'/'development'/'checkpoint-orphan.bin'
            orphan.write_bytes(b'changed unreferenced physical space size')
            orphan.with_name('later-orphan.bin').write_bytes(b'new unreferenced membership')
            with patch.object(Path,'rglob',side_effect=AssertionError('historical inventory glob')),patch('rilo.provenance.discover',side_effect=AssertionError('historical discovery')):
                self.assertEqual(canonical(assemble_trajectory_report([target])[0]),before)
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery after changed storage')),patch('rilo.trajectory_tasks.generate_regression_case',side_effect=AssertionError('RNG')):
                with self.assertRaisesRegex(IntegrityError,'storage'):
                    collect_trajectory_calibration(c)

    def test_exact_standalone_storage_file_does_not_freeze_its_broad_parent(self):
        from rilo.trajectory_recovery import read_execution_recovery,prepare_execution_recovery
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol,preflight_execution
        with tempfile.TemporaryDirectory() as tmp:
            c,ref=recovery_fixture(tmp);value=read_execution_recovery(ref)
            previous=json.loads(Path(value['previous_report_input']['path']).read_text())
            old_config=Path(tmp)/'standalone-old-config.json';old_config.write_text('{"fixture":"old config"}')
            fresh=prepare_execution_recovery(c,original_admission=value['original_admission'],previous_report_input=value['previous_report_input'],
                actual_decision_records=[Path(r['path']).read_text() for r in value['actual_decision_records']],allocation=value['allocation'],
                prior_storage_roots=previous['canonical_roots']+[str(old_config)],amendment=value['amendment'])
            bound=read_execution_recovery(fresh)
            self.assertIn(str(old_config.resolve()),bound['standalone_storage_files'])
            self.assertNotIn(str(Path(tmp)),bound['prior_storage_roots'])
            p=prepare_trajectory_protocol(c,purpose='calibration',allocation=value['allocation'],admission=value['original_admission'],execution_recovery=fresh)
            authorize_trajectory_protocol(p,c['protocol_path'])
            old_config.with_name('unrelated-later-file.json').write_text('{}')
            preflight_execution(c,purpose='calibration')

class ReviewBoundaryRegressions(unittest.TestCase):
    def test_post_seal_owner_stop_is_frozen_unknown_without_live_journal_reads(self):
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol,run_trajectory_phase
        from rilo.trajectory_execution_scope import _StageExecution,TrajectoryResourceStop,_operation_accounting
        from rilo.trajectory_evidence import file_reference,resource_totals
        from rilo.provenance import canonical
        for error_type in (TrajectoryResourceStop,KeyboardInterrupt):
            with self.subTest(error=error_type),tempfile.TemporaryDirectory() as tmp:
                c=settings(Path(tmp)/'raw');p=prepare_trajectory_protocol(c,purpose='selection')
                authorize_trajectory_protocol(p,c['protocol_path']);original=_StageExecution.check_boundary
                def stop(owner,kind):
                    if kind=='operation_end':raise error_type('after scientific seal')
                    return original(owner,kind)
                with patch.object(_StageExecution,'check_boundary',stop):
                    with self.assertRaises(error_type):run_trajectory_phase(c,protocol=p)
                ref=json.loads((Path(c['artifact_root'])/'selection.json').read_text())
                self.assertFalse(resource_totals([ref])['accounting_complete'])
                import os
                from rilo.artifacts import IntegrityError
                live_journal=Path(c['artifact_root'])/'execution-phase.jsonl'
                alias=Path(tmp)/'aliased-input'/'operation_archives';alias.mkdir(parents=True)
                os.link(live_journal,alias/(file_reference(live_journal)['sha256']+'.jsonl'))
                stages={s:dict(status='not_run',reason='not run',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
                stages['selection']=dict(status='completed',reason=None,receipts=[ref],protocols=[file_reference(c['protocol_path'])],attempts=[])
                with self.assertRaisesRegex(IntegrityError,'aliases'):
                    build_trajectory_report_input(alias.parent/'report-input.json',stages=stages,controls_reason='not run')
                target=Path(tmp)/'report-input';build_trajectory_report_input(target/'report-input.json',stages=stages,controls_reason='not run')
                before=assemble_trajectory_report([target])[0]
                self.assertFalse(before['resources']['accounting_complete'])
                self.assertFalse(before['resources']['resource_ceiling_certified'])
                from rilo.artifacts import IntegrityError
                from rilo.trajectory_report_inputs import load_trajectory_report_inputs
                from rilo.trajectory_unfinished import read_operation_accounting
                index=json.loads((target/'report-input.json').read_text())
                operation=index['stages']['selection']['attempts'][0]
                snapshot=read_operation_accounting(operation)
                self.assertEqual(snapshot['receipts'],[ref]);self.assertFalse(snapshot['accounting_complete'])
                archive=Path(snapshot['journals'][0]['archive']['path']);raw=archive.read_bytes();archive.write_bytes(raw+b' ')
                with self.assertRaises(IntegrityError):read_operation_accounting(operation)
                archive.write_bytes(raw)
                saved=live_journal.with_name('hidden-operation.jsonl');live_journal.rename(saved)
                missing_target=Path(tmp)/'missing-owner-input'
                build_trajectory_report_input(missing_target/'report-input.json',stages=stages,controls_reason='not run')
                missing_table=assemble_trajectory_report([missing_target])[0]
                self.assertFalse(missing_table['resources']['accounting_complete'])
                self.assertEqual(missing_table['resources']['operation_accounting'][0]['missing_journals'],[str(live_journal.resolve())])
                saved.rename(live_journal)
                self.assertEqual(assemble_trajectory_report([missing_target])[0],missing_table)
                self.assertFalse(any(r['path']==snapshot['journals'][0]['origin_location'] for r in index['references']))
                forged=Path(tmp)/'omitted-input';forged.mkdir();index['stages']['selection']['attempts']=[]
                (forged/'report-input.json').write_bytes(canonical(index))
                with self.assertRaisesRegex(IntegrityError,'outer operation'):load_trajectory_report_inputs([forged])
                journal=Path(c['artifact_root'])/'execution-phase.jsonl'
                journal.write_bytes(journal.read_bytes()+canonical(dict(kind='end',configuration_hash=p['provenance']['configuration_hash'],elapsed_ns=1))+b'\n')
                self.assertTrue(_operation_accounting(c['artifact_root'])['accounting_complete'])
                with patch.object(Path,'glob',side_effect=AssertionError('historical journal glob')),patch.object(Path,'rglob',side_effect=AssertionError('historical journal rglob')):
                    self.assertEqual(assemble_trajectory_report([target])[0],before)

    def test_completed_cached_owner_time_is_added_once_and_frozen(self):
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol,run_trajectory_phase
        from rilo.trajectory_execution_scope import _StageExecution,_operation_accounting,TrajectoryResourceStop
        from rilo.trajectory_tuning import select_trajectory_rates
        from rilo.trajectory_evidence import file_reference,read_stage_receipt
        from rilo.provenance import canonical
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(Path(tmp)/'raw');p=prepare_trajectory_protocol(c,purpose='selection')
            authorize_trajectory_protocol(p,c['protocol_path']);run_trajectory_phase(c,protocol=p)
            ref=json.loads((Path(c['artifact_root'])/'selection.json').read_text());receipt,_=read_stage_receipt(ref)
            clock=[0];original=_StageExecution.check_boundary
            def delayed(owner,kind):
                if kind=='operation_end':clock[0]+=5*10**9
                return original(owner,kind)
            with SuiteStore(Path(c['artifact_root']),p['provenance'],row_schema='trajectory_v1') as store:
                with patch('rilo.trajectory_execution_scope.perf_counter_ns',side_effect=lambda:clock[0]),patch.object(_StageExecution,'check_boundary',delayed),patch('rilo.trajectory_tasks.generate_regression_case',side_effect=AssertionError('cached redraw')):
                    select_trajectory_rates(c,store)
            known=_operation_accounting(c['artifact_root'])['known_elapsed_ns'];self.assertGreater(known,receipt['elapsed_ns'])
            stages={s:dict(status='not_run',reason='not run',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
            stages['selection']=dict(status='completed',reason=None,receipts=[ref],protocols=[file_reference(c['protocol_path'])],attempts=[])
            target=Path(tmp)/'report-input';build_trajectory_report_input(target/'report-input.json',stages=stages,controls_reason='not run')
            before=assemble_trajectory_report([target])[0]
            self.assertTrue(before['resources']['accounting_complete'])
            self.assertEqual(before['resources']['scientific_elapsed_ns'],known)
            def interrupted(owner,kind):
                if kind=='operation_end':raise TrajectoryResourceStop('cached tail interrupted')
                return original(owner,kind)
            with SuiteStore(Path(c['artifact_root']),p['provenance'],row_schema='trajectory_v1') as store:
                with patch.object(_StageExecution,'check_boundary',interrupted):
                    with self.assertRaises(TrajectoryResourceStop):select_trajectory_rates(c,store)
            with patch.object(Path,'glob',side_effect=AssertionError('historical glob')):
                self.assertEqual(assemble_trajectory_report([target])[0],before)
            later=Path(tmp)/'later-input';build_trajectory_report_input(later/'report-input.json',stages=stages,controls_reason='not run')
            self.assertFalse(assemble_trajectory_report([later])[0]['resources']['accounting_complete'])

    def test_invalid_production_requests_do_not_start_or_poison_admission(self):
        from rilo.trajectory_recovery import read_execution_recovery
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol
        from rilo.trajectory_tasks import generate_regression_case
        from rilo.trajectories import run_twins
        from rilo.artifacts import SuiteKey,IntegrityError
        from rilo.provenance import digest
        from rilo.runner import GateError
        for operation in ('suite','twins'):
            with self.subTest(operation=operation),tempfile.TemporaryDirectory() as tmp:
                c,ref=recovery_fixture(tmp);value=read_execution_recovery(ref)
                c['resources']['profiling']['enabled']=False;c['suite_ids']=[6000000,6000001]
                c['artifact_root']=value['stage_roots']['development'];c['protocol_path']=str(Path(value['corrected_root'])/'development-protocol.json')
                priors=synthetic_recovery_prefix(c,value,('calibration','eta-controls','selection'))
                c['selection_binding']=dict(receipt_path=priors[-1]['path'],receipt_sha256=priors[-1]['sha256'],selected_rates_hash=digest(c['method_configs']))
                p=prepare_trajectory_protocol(c,purpose='study',allocation=value['allocation'],admission=value['original_admission'],execution_recovery=ref,prior_stages=priors)
                authorize_trajectory_protocol(p,c['protocol_path'])
                data=generate_regression_case(c,dict(run_id=c['run_id'],replication_id=0,stage='development',suite_id=6000000,stratum_id=0,data_repetition_id=0))
                req=dict(schema_version=1,run_config=c,suite_key=SuiteKey(c['run_id'],0,'trajectories',6000000).to_json(),case_descriptor=data.descriptor,method_id='gd_raw')
                invalid=[]
                for field,value in (('schema_version',2),('method_id','not_planned'),('method_id',[])):
                    changed=copy.deepcopy(req);changed[field]=value;invalid.append(changed)
                for field,value in (('run_id',999),('case_id','wrong'),('schema_version',2),('redraw_counts',{}),('orientations',{})):
                    changed=copy.deepcopy(req);changed['case_descriptor'][field]=value;invalid.append(changed)
                changed=copy.deepcopy(req);changed['suite_key']['run_id']=999;invalid.append(changed)
                root=Path(c['artifact_root'])
                with SuiteStore(root,p['provenance'],row_schema='trajectory_v1') as store,SuiteStore(Path(tmp)/'wrong-store',p['provenance'],row_schema='trajectory_v1') as wrong:
                    with patch('rilo.provenance.discover',side_effect=AssertionError('invalid discovery')),patch('rilo.trajectory_tasks.trajectory_rng',side_effect=AssertionError('invalid RNG')):
                        with self.assertRaises((ValueError,IntegrityError)):execute_trajectory_suite(c,9999999,store)
                        for bad in invalid:
                            with self.assertRaises((ValueError,IntegrityError)):run_twins(data.task,bad,store)
                        with self.assertRaises((ValueError,IntegrityError)):run_twins(object(),req,store)
                        with self.assertRaises((ValueError,IntegrityError)):execute_trajectory_suite(c,6000000,wrong)
                        with self.assertRaises((ValueError,IntegrityError)):
                            if operation=='suite':execute_trajectory_suite(c,6000000,None)
                            else:run_twins(data.task,req,None)
                    self.assertEqual(list(root.glob('execution-*.jsonl')),[])
                    class Admitted(Exception):pass
                    def admitted(*args,**kwargs):
                        self.assertTrue((root/('execution-'+operation+'.jsonl')).exists())
                        raise Admitted('valid request reached expensive admission')
                    with patch('rilo.trajectories.admit_execution',side_effect=admitted):
                        with self.assertRaises(Admitted):
                            if operation=='suite':execute_trajectory_suite(c,6000000,store)
                            else:run_twins(data.task,req,store)
                    with self.assertRaises(GateError):
                        if operation=='suite':execute_trajectory_suite(c,6000000,store)
                        else:run_twins(data.task,req,store)


def retained_field_report_fixture(root,*,citation=None):
    """Frozen FIELD graph: contextual citations, schema-owned arrays and outputs."""
    import numpy as np
    from rilo.artifacts import _envelope,_publish_arrays,_checkpoint_directory,SuiteKey,_suite_name
    from rilo.provenance import canonical,digest
    from rilo.trajectory_evidence import file_reference
    from tests.test_runner import tiny_config
    root=root.resolve();root.mkdir();bundle=root/'bundle';bundle.mkdir();report=root/'published';report.mkdir()
    c=tiny_config(root);run=Path(c['artifact_root']);run.mkdir()
    upstream=root/'upstream';upstream.mkdir()
    refs=[]
    def save(path,value,envelope=None):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(_envelope(envelope,value) if envelope else canonical(value))
        ref=file_reference(path);refs.append(ref);return ref
    config=save(root/'config.json',c)
    provenance=dict(schema_version=1,**{k:'1'*64 for k in ('source_tree_hash','generator_hash','dependencies_hash','environment_hash')},configuration_hash=digest(c))
    durability=dict(directory_fsync='supported',limitations=[])
    (run/'arrays').mkdir()
    arrays=_publish_arrays(run,{'retained':np.array([1.,2.])},'arrays')
    refs.extend(file_reference(run/a['path']) for a in arrays.values())
    key=SuiteKey(c['run_id'],0,'development',0)
    suite=save(run/'suites'/_suite_name(key),dict(schema_version=1,key=key.to_json(),provenance=provenance,
        expected_keys=[],rows=[],arrays=arrays,durability=durability),'suite')
    save(run/'manifest.json',dict(schema_version=1,run_id=c['run_id'],completed_suites=1,
        provenance=provenance,durability=durability,suites=[dict(key=key.to_json(),path='suites/'+Path(suite['path']).name,
        sha256=suite['sha256'],row_count=0,provenance_hash=digest(provenance))]),'manifest')
    checkpoints=[]
    for parent in (run,upstream):
        path=parent/'working-0.json';directory=_checkpoint_directory(path);(parent/directory).mkdir()
        arrays=_publish_arrays(parent,{'state':np.array([3.])},directory)
        refs.extend(file_reference(parent/a['path']) for a in arrays.values())
        state=dict(schema_version=1,provenance=provenance)
        for name in ('working-0.json','working-0.json.previous'):
            checkpoints.append(save(parent/name,dict(schema_version=1,state=state,arrays=arrays,durability=durability),'checkpoint'))
    ledger=root/'sources.jsonl';ledger.write_text(json.dumps(dict(schema_version=1,evidence_class='project_input',
        **(citation or dict(path='docs/blueprint.md',sha256='2'*64)),
        limitations='Inherited contextual input, not retrieved.'))+'\n')
    ledger_ref=file_reference(ledger);refs.append(ledger_ref)
    theory=root/'theory.md';theory.write_text('Retained theory.');theory_ref=file_reference(theory);refs.append(theory_ref)
    evidence=save(root/'provenance'/'historical.json',dict(schema_version=1,source_manifest={'old.py':'3'*64},
        generator_manifest={},dependencies={},stable_environment={},discovery={},git_revision='historical'))
    diagnostic=save(root/'diagnostics.json',dict(schema_version=1,config_hash=digest(c),provenance=provenance,
        evidence=evidence,gates=[],tables={}))
    inputs=[dict(ref,role=role,kind=kind) for role,kind,ref in
        [('run','run',config),('sources','source_ledger',ledger_ref),('theory','theory',theory_ref),('checks','diagnostics',diagnostic)]]
    index=save(bundle/'report-input.json',dict(schema_version=1,references=inputs))
    outputs={}
    figures=['shear.png','cycles.png','condition.png','tradeoff.png']
    for name in ['tables/scalars.json','findings.md']+['figures/'+f for f in figures]:
        path=report/name;path.parent.mkdir(exist_ok=True)
        path.write_bytes(canonical(dict(source_limitations=[json.loads(ledger.read_text())])) if name.endswith('.json') else name.encode())
        outputs[name]=file_reference(path)['sha256']
    manifest=dict(schema_version=1,artifact_roots=[str(bundle)],references=sorted(refs,key=lambda r:r['path']),
        outputs=outputs,figures=figures,figures_source_sha256=outputs['tables/scalars.json'],reporting_elapsed_ns=1,
        reporting_cost_boundary='retained historical report')
    path=report/'manifest.json';path.write_bytes(canonical(manifest))
    return file_reference(path),dict(manifest=manifest,ledger=ledger_ref,index=index,suite=suite,checkpoints=checkpoints,
        roots=[str(run),str(upstream)],outputs=[dict(path=str(report/n),sha256=s) for n,s in outputs.items()])


def resolved_admission_fixture(tmp,*,resolution='valid',foreign_report=False):
    """Actual-shaped raw/canonical TRAJ001–004 lineage, entirely temporary."""
    import hashlib
    from rilo.provenance import canonical,digest
    from rilo.trajectory_evidence import file_reference,admission_snapshot,ADMISSION_ENCODINGS
    root=Path(tmp);human=root/'human';saved=root/'admission';human.mkdir();saved.mkdir()
    originals=[];resolutions=[];current=[]
    for name in ('design.md','plan.md'):
        path=human/name;path.write_text('original '+name);original=file_reference(path);originals.append(original)
        archive=saved/(original['sha256']+'.md');archive.write_bytes(path.read_bytes())
        resolutions.append(dict(original_document_path=original['path'],original_sha256=original['sha256'],
            immutable_snapshot=file_reference(archive),git_revision='fixture-original'))
        prospective=saved/('prospective-'+name);prospective.write_text('prospective '+name)
        current.append(dict(human_document_path=original['path'],immutable_snapshot=file_reference(prospective)))
    leaf=root/'external-evidence.txt';leaf.write_text('retained old independent evidence')
    external=[]
    for name in ('no-candidate.json','old-report-manifest.json'):
        path=root/name;path.write_bytes(canonical(dict(evidence=[file_reference(leaf)],description=name)))
        external.append(file_reference(path))
    field=None
    if foreign_report:external[-1],field=retained_field_report_fixture(root/'field')
    if resolution=='missing':resolutions=[]
    if resolution=='wrong_hash':resolutions[0]['original_sha256']='0'*64
    records=[];snapshots=[]
    for index in range(3):
        value=dict(schema_version=1,decision_id=f'TRAJ-{index+1:03d}',trajectories_executed=False)
        if index==0:value['evidence']=originals+external
        else:
            value.update(prior_decision_id=f'TRAJ-{index:03d}',
                prior_record_sha256=hashlib.sha256(records[-1].encode()).hexdigest() if index==1 else digest(json.loads(records[-1])),
                current_prospective_documents=current)
        if index==1:value['historical_document_resolution']=resolutions
        raw=json.dumps(value,indent=2) if index<2 else canonical(value).decode()
        records.append(raw);path=saved/(hashlib.sha256(raw.encode()).hexdigest()+'.json');path.write_text(raw)
        snapshots.append(dict(decision_id=value['decision_id'],canonical_record_sha256=digest(value),immutable_snapshot=file_reference(path)))
    records.append(canonical(dict(schema_version=1,decision_id='TRAJ-004',actual_study_trajectories_executed=False,
        prior_decision_id='TRAJ-003',prior_record_sha256=digest(json.loads(records[-1])),prior_link_encoding='canonical',
        historical_prior_link_encodings={'TRAJ-002':'raw','TRAJ-003':'canonical'},future_prior_link_encoding='canonical',
        prior_link_encoding_definitions=ADMISSION_ENCODINGS,decision_record_snapshots=snapshots,
        current_prospective_documents=current)).decode())
    admission=admission_snapshot(records,root/'metadata')
    for original in originals:Path(original['path']).write_text('present-day replacement')
    return admission,dict(originals=originals,resolutions=resolutions,external=external,leaf=file_reference(leaf),records=records,snapshots=snapshots,field=field)


class HistoricalAdmissionClosureTests(unittest.TestCase):
    def test_field_owner_reached_through_jsonl_precedes_ledger_in_both_orders(self):
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_evidence import file_reference
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();manifest,field=retained_field_report_fixture(root/'field')
            wrapper=root/'wrapper.jsonl';wrapper.write_text(json.dumps(manifest)+'\n');ref=file_reference(wrapper)
            expected=sorted([ref,manifest]+field['manifest']['references']+field['outputs'],key=lambda r:r['path'])
            for refs in ([ref,field['ledger']],[field['ledger'],ref]):
                with self.subTest(refs=refs):
                    closure=EvidenceClosure();closure.walk(refs)
                    self.assertEqual(closure.result(),expected)
                    self.assertEqual(closure.roots,set(field['roots']))

    def test_nested_deferred_wrappers_retain_complete_graph_and_real_dependencies(self):
        from itertools import permutations
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_evidence import file_reference
        from rilo.provenance import canonical
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();manifest,field=retained_field_report_fixture(root/'field')
            leaf=root/'leaf.txt';leaf.write_text('ordinary dependency');leaf_ref=file_reference(leaf)
            child=root/'child.json';child.write_bytes(canonical(dict(evidence=[leaf_ref])));child_ref=file_reference(child)
            inner=root/'inner.jsonl';inner.write_text(json.dumps(manifest)+'\n');inner_ref=file_reference(inner)
            middle=root/'middle.json';middle.write_bytes(canonical(dict(schema_version=1,references=[child_ref,inner_ref])))
            middle_ref=file_reference(middle)
            outer=root/'outer.jsonl';outer.write_text(json.dumps(middle_ref)+'\n');outer_ref=file_reference(outer)
            expected=sorted([manifest,leaf_ref,child_ref,inner_ref,middle_ref,outer_ref]+
                field['manifest']['references']+field['outputs'],key=lambda r:r['path'])
            for refs in permutations([outer_ref,field['ledger'],field['outputs'][0]]):
                with self.subTest(refs=refs):
                    closure=EvidenceClosure();closure.walk(list(refs))
                    self.assertEqual(closure.result(),expected)
                    self.assertEqual(closure.roots,set(field['roots']))
            leaf.write_text('changed ordinary dependency')
            for refs in ([outer_ref,field['ledger']],[field['ledger'],outer_ref]):
                with self.subTest(tampered_refs=refs):
                    closure=EvidenceClosure();closure.walk(refs)
                    with self.assertRaises(IntegrityError):closure.result()

    def test_contextual_citation_cannot_supply_an_otherwise_unreachable_owner(self):
        from itertools import permutations
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_evidence import file_reference
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();cited,unowned=retained_field_report_fixture(root/'cited')
            manifest,field=retained_field_report_fixture(root/'field',citation=cited)
            wrapper=root/'wrapper.jsonl';wrapper.write_text(json.dumps(manifest)+'\n');ref=file_reference(wrapper)
            expected=sorted([ref,manifest]+field['manifest']['references']+field['outputs'],key=lambda r:r['path'])
            for refs in ([ref,field['ledger']],[field['ledger'],ref]):
                with self.subTest(refs=refs):
                    closure=EvidenceClosure();closure.walk(refs)
                    self.assertEqual(closure.result(),expected)
                    self.assertEqual(closure.roots,set(field['roots']))
            for refs in permutations([ref,field['ledger'],unowned['ledger']]):
                with self.subTest(unowned_refs=refs):
                    closure=EvidenceClosure();closure.walk(list(refs))
                    with self.assertRaises(IntegrityError):closure.result()
                    self.assertNotIn(cited['path'],closure.references)
                    self.assertFalse(set(unowned['roots'])&closure.roots)

    def test_deferred_order_keeps_the_already_retained_relative_namespace(self):
        from itertools import permutations
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_evidence import file_reference
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();manifest,field=retained_field_report_fixture(root/'field')
            direct=root/'relative.jsonl'
            direct.write_text(json.dumps(dict(path='field/published/manifest.json',sha256=manifest['sha256']))+'\n')
            direct_ref=file_reference(direct)
            other=root/'other';other.mkdir();wrapper=other/'wrapper.jsonl'
            wrapper.write_text(json.dumps(direct_ref)+'\n');wrapper_ref=file_reference(wrapper)
            expected=sorted([manifest,direct_ref,wrapper_ref]+field['manifest']['references']+field['outputs'],
                key=lambda r:r['path'])
            for refs in permutations([direct_ref,wrapper_ref,field['ledger']]):
                with self.subTest(refs=refs):
                    closure=EvidenceClosure();closure.walk(list(refs))
                    self.assertEqual(closure.result(),expected)
                    self.assertEqual(closure.roots,set(field['roots']))

    def test_field_declared_graph_is_pure_order_independent_and_protects_outputs(self):
        from contextlib import ExitStack
        from rilo.trajectory_report_inputs import EvidenceClosure,protect_output
        from rilo.trajectory_evidence import file_reference
        from rilo.artifacts import IntegrityError
        import os
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();manifest,field=retained_field_report_fixture(root/'field')
            members=field['manifest']['references']+field['outputs']
            with ExitStack() as guards:
                for target in ('pathlib.Path.glob','pathlib.Path.rglob','rilo.reporting._assemble',
                        'rilo.reporting._inventory','rilo.reporting.audit_artifacts','rilo.report_figures.export_figures',
                        'rilo.provenance.discover','rilo.trajectory_tasks.trajectory_rng','rilo.analysis.bootstrap_interval'):
                    guards.enter_context(patch(target,side_effect=AssertionError('impure FIELD projection: '+target)))
                expected=None
                for refs in ([manifest]+members,members+[manifest],list(reversed(members))+[manifest],members[::2]+[manifest]+members[1::2]):
                    closure=EvidenceClosure();closure.walk(refs);actual=closure.result()
                    if expected is None:expected=actual
                    self.assertEqual(actual,expected)
                    self.assertTrue(set(field['roots']).issubset(closure.roots))
            self.assertEqual({(r['path'],r['sha256']) for r in expected},
                {(r['path'],r['sha256']) for r in members+[manifest]})
            protect_output(Path(manifest['path']).parent/'trajectory',expected,closure.roots,['findings.md'])
            for directory in field['roots']:
                with self.assertRaises(ValueError):protect_output(Path(directory)/'new-report',expected,closure.roots,['findings.md'])
            alias=root/'alias';alias.mkdir()
            for ref in [field['ledger'],manifest,field['outputs'][0]]:
                os.link(ref['path'],alias/'findings.md')
                with self.assertRaises(IntegrityError):protect_output(alias,expected,closure.roots,['findings.md'])
                (alias/'findings.md').unlink()
            linked=root/'root-alias';linked.symlink_to(field['roots'][0],target_is_directory=True)
            with self.assertRaises(ValueError):protect_output(linked/'report',expected,closure.roots,['findings.md'])
            ordinary=root/'ordinary.jsonl'
            ordinary.write_text(json.dumps(dict(path=field['ledger']['path'],sha256=field['ledger']['sha256']))+'\n')
            unowned=EvidenceClosure();unowned.walk(file_reference(ordinary))
            # The ordinary JSONL keeps its child; the child's contextual citation
            # cannot inherit authority merely from its shape or from a basename.
            with self.assertRaises(IntegrityError):unowned.result()
            owned=EvidenceClosure();owned.walk(manifest);owned.walk(file_reference(ordinary))
            self.assertIn(file_reference(ordinary),owned.result())

    def test_field_manifest_hashes_every_declared_member_and_output(self):
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            manifest,field=retained_field_report_fixture(Path(tmp)/'field')
            for ref in [manifest]+field['manifest']['references']+field['outputs']:
                with self.subTest(path=ref['path']):
                    path=Path(ref['path']);raw=path.read_bytes();path.write_bytes(raw+b' changed')
                    try:
                        with self.assertRaises(IntegrityError):
                            closure=EvidenceClosure();closure.walk(manifest);closure.result()
                    finally:path.write_bytes(raw)

    def test_field_missing_edges_and_unsafe_namespaces_reject_even_when_rehashed(self):
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_evidence import file_reference
        from rilo.provenance import canonical
        from rilo.artifacts import IntegrityError,_envelope
        with tempfile.TemporaryDirectory() as tmp:
            manifest,field=retained_field_report_fixture(Path(tmp)/'field');path=Path(manifest['path'])
            original=path.read_bytes()
            for member in [field['index'],field['suite']]+[r for r in field['manifest']['references'] if r['path'].endswith(('.npy','/manifest.json','/historical.json'))]:
                with self.subTest(omitted=member['path']):
                    value=copy.deepcopy(field['manifest']);value['references'].remove(member);path.write_bytes(canonical(value))
                    with self.assertRaises(IntegrityError):EvidenceClosure().walk(file_reference(path))
            path.write_bytes(original)
            value=copy.deepcopy(field['manifest']);value['kind']='unknown_report';path.write_bytes(canonical(value))
            with self.assertRaises(ValueError):EvidenceClosure().walk(file_reference(path))
            path.write_bytes(original)
            checkpoint=Path(field['checkpoints'][1]['path']);raw=checkpoint.read_bytes();envelope=json.loads(raw)
            for bad in ('arrays/'+next(iter(envelope['payload']['arrays'].values()))['sha256']+'.npy','../outside.npy'):
                with self.subTest(namespace=bad):
                    payload=copy.deepcopy(envelope['payload']);payload['arrays']['state']['path']=bad
                    checkpoint.write_bytes(_envelope('checkpoint',payload));value=copy.deepcopy(field['manifest'])
                    value['references']=[file_reference(checkpoint) if r['path']==str(checkpoint) else r for r in value['references']]
                    path.write_bytes(canonical(value))
                    with self.assertRaises(IntegrityError):EvidenceClosure().walk(file_reference(path))
            checkpoint.write_bytes(raw);path.write_bytes(original)
            value=copy.deepcopy(field['manifest']);sha=value['outputs'].pop('findings.md');value['outputs']['../findings.md']=sha
            path.write_bytes(canonical(value))
            with self.assertRaises(IntegrityError):EvidenceClosure().walk(file_reference(path))
            path.write_bytes(original)
            target=Path(field['ledger']['path']);saved=target.with_suffix('.saved');target.rename(saved);target.symlink_to(saved)
            with self.assertRaises(IntegrityError):EvidenceClosure().walk(manifest)

    def test_field_conflicting_exact_member_roles_reject_in_either_order(self):
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_evidence import file_reference
        from rilo.provenance import canonical
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();first,field=retained_field_report_fixture(root/'field')
            index=json.loads(Path(field['index']['path']).read_text());new_root=root/'other-input';new_root.mkdir()
            ledger=root/'other-sources.jsonl';ledger.write_bytes(Path(field['ledger']['path']).read_bytes())
            for ref in index['references']:
                if ref['kind']=='source_ledger':ref['kind']='theory'
            index['references'].append(dict(file_reference(ledger),role='other-sources',kind='source_ledger'))
            index_path=new_root/'report-input.json';index_path.write_bytes(canonical(index))
            value=copy.deepcopy(field['manifest']);value['artifact_roots']=[str(new_root)]
            value['references']=[r for r in value['references'] if r!=field['index']]+[file_reference(index_path),file_reference(ledger)]
            other=Path(first['path']).with_name('another-manifest.json');other.write_bytes(canonical(value));second=file_reference(other)
            for left,right in ((first,second),(second,first)):
                closure=EvidenceClosure();closure.walk(left);closure.result()
                with self.assertRaisesRegex(IntegrityError,'conflicting typed FIELD'):closure.walk(right)
            wrappers=[]
            for index,ref in enumerate((first,second)):
                inner=root/f'inner-{index}.jsonl';inner.write_text(json.dumps(ref)+'\n')
                outer=root/f'outer-{index}.jsonl';outer.write_text(json.dumps(file_reference(inner))+'\n')
                wrappers.append(file_reference(outer))
            from itertools import permutations
            for refs in permutations(wrappers+[field['ledger']]):
                with self.subTest(wrapped_refs=refs):
                    closure=EvidenceClosure();closure.walk(list(refs))
                    with self.assertRaisesRegex(IntegrityError,'conflicting typed FIELD'):closure.result()

    def test_resolved_admission_survives_document_changes_through_report_and_audit(self):
        from rilo.provenance import canonical,digest
        from rilo.trajectory_evidence import file_reference,verify_admission_snapshot,read_receipt
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol,_hash_protocol
        from rilo.trajectory_unfinished import snapshot_unfinished_stage
        from rilo.trajectory_reporting import build_trajectory_report,audit_trajectory_report
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.artifacts import IntegrityError,SuiteKey
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);admission,fixture=resolved_admission_fixture(root,foreign_report=True)
            self.assertTrue(verify_admission_snapshot(admission)['passed'])
            from rilo.trajectory_config import default_config
            from rilo.artifacts import allocate_ids
            from rilo.trajectory_evidence import allocation_snapshot
            c=default_config(root/'old-run','development', policy='legacy_capped');c.update(run_id=0,replication_id=0)
            for method in c['method_configs']:
                if 'rate' in method:method['rate']=.01
            allocate_ids(Path(c['registry_path']),new_run=True)
            allocation=allocation_snapshot(c,root/'metadata')
            p=prepare_trajectory_protocol(c,purpose='selection',allocation=allocation,admission=admission)
            evidence=json.loads(Path(p['provenance_evidence']['path']).read_text())
            evidence['source_manifest']={'old_fixture.py':'0'*64};p['provenance']['source_tree_hash']=digest(evidence['source_manifest'])
            source=root/'historical-source.json';source.write_bytes(canonical(evidence));p['provenance_evidence']=file_reference(source);p['seal_hash']=_hash_protocol(p)
            from rilo.trajectory_protocol import validate_protocol
            validate_protocol(p)  # Historical source, never live execution authorization.
            protocol_path=Path(c['protocol_path']);protocol_path.parent.mkdir(parents=True,exist_ok=True);protocol_path.write_bytes(canonical(p))
            artifact=Path(c['artifact_root']);marker=artifact/'stage-start.json';marker.write_bytes(canonical(dict(configuration_hash=digest(c))))
            journal=artifact/('suite-cost-'+digest(SuiteKey(c['run_id'],0,'trajectories',c['suite_ids'][0]).to_json())+'.jsonl');journal.write_bytes(b'{"kind":"start"}\n')
            stages={s:dict(status='not_run',reason='not run',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
            with patch('rilo.provenance.discover',side_effect=AssertionError('historical discovery')),patch('rilo.trajectory_tasks.trajectory_rng',side_effect=AssertionError('historical RNG')),patch('rilo.analysis.bootstrap_interval',side_effect=AssertionError('historical resampling')):
                unfinished=snapshot_unfinished_stage(root/'input'/'unfinished.json',protocol=file_reference(c['protocol_path']),reason='old interrupted fixture',stage_start=file_reference(marker),suite_journals=[file_reference(journal)],terminal_rows=[])
                stages['development']=dict(status='incomplete',reason='old stop',receipts=[],protocols=[file_reference(c['protocol_path'])],attempts=[unfinished])
                build_trajectory_report_input(root/'input'/'report-input.json',stages=stages,controls_reason='not run')
                first=build_trajectory_report([root/'input'],root/'report-one')
                self.assertTrue(audit_trajectory_report(root/'report-one')['passed'])
                for original in fixture['originals']:Path(original['path']).write_text('later unrelated human revision')
                second=build_trajectory_report([root/'input'],root/'report-two')
                self.assertTrue(audit_trajectory_report(root/'report-two')['passed'])
            self.assertEqual(first['outputs'],second['outputs'])
            paths={r['path'] for r in first['references']}
            field=fixture['field']
            self.assertTrue({r['path'] for r in field['manifest']['references']+field['outputs']}.issubset(paths))
            closure=EvidenceClosure();closure.walk(admission);closure.result()
            self.assertTrue(set(field['roots']).issubset(closure.roots))
            linked=EvidenceClosure();linked.walk(file_reference(root/'report-one'/'manifest.json'));linked.result()
            self.assertTrue(set(field['roots']).issubset(linked.roots))
            self.assertTrue({r['path'] for r in fixture['originals']}.isdisjoint(paths))
            self.assertTrue({r['path'] for r in fixture['external']+[fixture['leaf']]}.issubset(paths))
            value,_=read_receipt(admission,'trajectory_admission_v1')
            retained=[d['raw_record'] for d in value['decisions']]+[r['immutable_snapshot'] for r in fixture['snapshots']]+value['document_snapshots']
            self.assertTrue({r['path'] for r in retained}.issubset(paths))
            self.assertEqual([Path(d['raw_record']['path']).read_text() for d in value['decisions']],fixture['records'])
            for ref in (fixture['resolutions'][0]['immutable_snapshot'],fixture['leaf'],value['decisions'][0]['raw_record']):
                path=Path(ref['path']);raw=path.read_bytes();path.write_bytes(raw+b' changed')
                with self.assertRaises(IntegrityError):EvidenceClosure().walk(admission)
                path.write_bytes(raw)
            # A resolution applies to the verified decision context, never to
            # another document that happens to refer to the same old location.
            unrelated=root/'outside-admission.json';unrelated.write_bytes(canonical(dict(evidence=fixture['originals'])))
            scoped=EvidenceClosure();scoped.walk(admission)
            with self.assertRaises(IntegrityError):scoped.walk(file_reference(unrelated))

    def test_missing_or_inconsistent_document_resolution_rejects(self):
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.artifacts import IntegrityError
        for resolution in ('missing','wrong_hash'):
            with self.subTest(resolution=resolution),tempfile.TemporaryDirectory() as tmp:
                admission,_=resolved_admission_fixture(tmp,resolution=resolution)
                with self.assertRaises(IntegrityError):EvidenceClosure().walk(admission)

    def test_record_order_is_irrelevant_and_unowned_json_keeps_dependencies(self):
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_evidence import read_receipt,file_reference
        from rilo.provenance import canonical
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            admission,fixture=resolved_admission_fixture(tmp);value,_=read_receipt(admission)
            records=[d['raw_record'] for d in value['decisions']]+[r['immutable_snapshot'] for r in fixture['snapshots']]
            baseline=EvidenceClosure();baseline.walk(admission);expected=baseline.result()
            for refs in (records+[admission],[admission]+list(reversed(records)),records[::2]+[admission]+records[1::2]):
                closure=EvidenceClosure();closure.walk(refs);self.assertEqual(closure.result(),expected)
            wrapper=Path(tmp)/'admission-wrapper.jsonl';wrapper.write_text(json.dumps(admission)+'\n')
            wrapped=file_reference(wrapper);wrapped_expected=sorted(expected+[wrapped],key=lambda r:r['path'])
            for refs in (records+[wrapped],[wrapped]+list(reversed(records))):
                closure=EvidenceClosure();closure.walk(refs);self.assertEqual(closure.result(),wrapped_expected)
            bare=EvidenceClosure();bare.walk(records[0])
            with self.assertRaises(IntegrityError):bare.result()  # No typed owner: ordinary refs must resolve.
            ordinary=Path(tmp)/'ordinary-record.json'
            ordinary.write_bytes(canonical(dict(schema_version=1,decision_id='TRAJ-001',evidence=[fixture['leaf']])))
            closure=EvidenceClosure();closure.walk(admission);closure.walk(file_reference(ordinary))
            self.assertIn(fixture['leaf'],closure.result())
            Path(fixture['leaf']['path']).write_text('tampered external dependency')
            closure=EvidenceClosure();closure.walk(file_reference(ordinary))
            with self.assertRaises(IntegrityError):closure.result()

    def test_shared_raw_record_rejects_conflicting_verified_resolutions(self):
        import hashlib
        from rilo.provenance import canonical,digest
        from rilo.trajectory_evidence import admission_snapshot,file_reference,verify_admission_snapshot
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);first,fixture=resolved_admission_fixture(root)
            values=[json.loads(raw) for raw in fixture['records']]
            old=values[1]['historical_document_resolution'][0]['immutable_snapshot']
            alternate=root/'alternative-immutable.md';alternate.write_bytes(Path(old['path']).read_bytes())
            values[1]['historical_document_resolution'][0]['immutable_snapshot']=file_reference(alternate)
            records=[];snapshots=[]
            for index,value in enumerate(values):
                if index:value['prior_record_sha256']=hashlib.sha256(records[-1].encode()).hexdigest() if index==1 else digest(json.loads(records[-1]))
                if index==3:value['decision_record_snapshots']=snapshots
                raw=json.dumps(value,indent=2) if index<2 else canonical(value).decode();records.append(raw)
                if index<3:
                    path=root/'admission'/(hashlib.sha256(raw.encode()).hexdigest()+'.json');path.write_text(raw)
                    snapshots.append(dict(decision_id=value['decision_id'],canonical_record_sha256=digest(value),immutable_snapshot=file_reference(path)))
            second=admission_snapshot(records,root/'metadata')
            self.assertTrue(verify_admission_snapshot(second)['passed'])
            for left,right in ((first,second),(second,first)):
                closure=EvidenceClosure();closure.walk(left)
                with self.assertRaisesRegex(IntegrityError,'conflicting typed admission'):closure.walk(right)
