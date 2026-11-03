"""Fresh immutable authority, exact stopped lineage and prospective producer gates."""
import copy
import importlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from rilo.artifacts import IntegrityError,allocate_ids
from rilo.provenance import build_provenance,canonical,digest
from rilo.trajectory_evidence import file_reference,allocation_snapshot,publish_receipt,read_receipt
from tests.results_first_history import historical_archive,put
from tests.test_execution_policy import results_first_fixture
from tests.test_resource_provision import discovery,forecast

KIND='trajectory_results_first_authorization_v1'
RULE='same_identity_append_only_provision_and_bootstrap_memory_v1'
ROLES=('calibration','eta_controls','selection','development','frontier','pilot','confirmatory')


def authority_inputs(tmp, *, context_payload=None):
    from rilo.resource_provision import prepare_resource_provision
    root=Path(tmp).resolve();history=historical_archive(root/'history')
    config=results_first_fixture(root/'fresh');fresh=root/'fresh'
    config['registry_path']=str(root/'history'/'new'/'data'/'manifests'/'registry.json')
    config['run_id'],config['replication_id']=allocate_ids(Path(config['registry_path']),new_run=True)
    config.update(artifact_root=str(fresh/'calibration'),protocol_path=str(fresh/'calibration'/'protocol.json'))
    config['resources']['profiling']['enabled']=True
    Path(config['artifact_root']).mkdir(parents=True)
    allocation=allocation_snapshot(config,fresh/'allocation')
    provenance,evidence=build_provenance(config)
    provision=prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],
        planned_bytes=forecast(fresh),output=fresh/'provision.json')
    (root/'mutable-design.md').write_text('reviewed design bytes')
    contexts=[dict(role=role,reference=put(root/'reviewed'/f'{role}.json',context_payload if role=='source_release' and context_payload is not None else dict(reviewed=role)))
        for role in ('results_first_design','planning_contracts','resource_update_contracts','source_release')]
    amendment=dict(schema_version=1,kind='trajectory_results_first_amendment_v1',decision_id='TRAJ-008',prior_decision_id='TRAJ-007',
        prior_record_sha256=digest(json.loads(Path(history['decision_records'][-1]['path']).read_text())),prior_link_encoding='canonical',
        decision_records=history['decision_records'],contextual_documents=contexts,original_admission=history['original_admission'],
        allocation=allocation,run_id=config['run_id'],replication_id=0,execution_scope='fixture',fresh_root=str(fresh),
        stage_roots={role:str(fresh/role.replace('_','-')) for role in ROLES},initial_config_sha256=digest(config),
        source_manifest=put(root/'reviewed'/'source-manifest.json',evidence['source_manifest']),
        **{k:provenance[k] for k in ('source_tree_hash','generator_hash','dependencies_hash','environment_hash')},
        execution_policy=config['execution_policy'],historical_inputs=history['historical_inputs'],prior_storage_roots=history['prior_storage_roots'],
        initial_resource_provision=provision,resource_update_rule=RULE,scientific_execution_started=False)
    ref=put(fresh/'amendment.json',amendment)
    return config,dict(allocation=allocation,historical_inputs=history['historical_inputs'],amendment=ref,
        prior_storage_roots=history['prior_storage_roots']),history


class ResultsFirstAuthorizationTests(unittest.TestCase):
    def module(self):
        self.assertIsNotNone(importlib.util.find_spec('rilo.trajectory_results_first'),'fresh immutable authority module is missing')
        return importlib.import_module('rilo.trajectory_results_first')

    def test_two_stopped_source_distinct_histories_validate_without_live_producers(self):
        from rilo.trajectory_protocol import validate_protocol
        from rilo.trajectory_recovery import read_execution_recovery,RUNTIME_NS,STORAGE_BYTES
        from rilo.trajectory_report_inputs import load_trajectory_report_inputs
        with tempfile.TemporaryDirectory() as tmp:
            with patch('rilo.provenance.discover',side_effect=AssertionError('cold discovery')),patch('rilo.trajectory_tasks.trajectory_rng',side_effect=AssertionError('cold RNG')):
                archive=historical_archive(tmp)
                protocols=[validate_protocol(json.loads(Path(c['protocol_path']).read_text())) for c in (archive['old_config'],archive['config'])]
                self.assertNotEqual(protocols[0]['provenance']['source_tree_hash'],protocols[1]['provenance']['source_tree_hash'])
                for ref in archive['historical_inputs']:
                    index,_,_=load_trajectory_report_inputs([Path(ref['path']).parent])
                    self.assertTrue(any(s['attempts'] for s in index['stages'].values()))
                recovery=read_execution_recovery(archive['recovery'])
                self.assertEqual(recovery['additional_runtime_ns'],RUNTIME_NS)
                self.assertEqual(recovery['shared_storage_budget_bytes'],STORAGE_BYTES)
                self.assertFalse(recovery['claim_eligible'])

    def test_genuine_authority_and_explicit_fixture_protocol_remain_cold_and_lifecycle_closed(self):
        module=self.module()
        from rilo.trajectory_protocol import prepare_trajectory_protocol,validate_protocol,authorize_trajectory_protocol
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_report_read import _ReportReadScope
        from rilo.trajectory_report_inputs import EvidenceClosure
        with tempfile.TemporaryDirectory() as tmp:
            config,args,history=authority_inputs(tmp)
            ref=module.prepare_results_first_authorization(config,**args)
            self.assertEqual(ref['kind'],KIND)
            self.assertEqual(json.loads((Path(tmp)/'fresh'/'results-first-authorization'/'authorization.json').read_text()),ref)
            value=module.validate_results_first_authorization(ref,config=config)
            self.assertEqual(value['resource_update_rule'],RULE)
            self.assertEqual(value['historical_inputs'],history['historical_inputs'])
            self.assertEqual(module.prepare_results_first_authorization(config,**args),ref)
            protocol=prepare_trajectory_protocol(config,purpose='calibration',allocation=args['allocation'],
                results_first_authorization=ref,resource_provision=value['initial_resource_provision'])
            authorize_trajectory_protocol(protocol,config['protocol_path'])
            self.assertIsNone(protocol['admission']);self.assertFalse(protocol['claim_eligible'])
            with patch('rilo.provenance.discover',side_effect=AssertionError('cold discovery')),patch('rilo.trajectory_tasks.trajectory_rng',side_effect=AssertionError('cold RNG')):
                self.assertEqual(validate_protocol(protocol),protocol)
                with _ReportReadScope() as reader:
                    self.assertEqual(module.validate_results_first_authorization(ref,config=config,report_read=reader),value)
                closure=EvidenceClosure();closure.walk(ref);before=closure.result()
                for journal in history['journals']:
                    with Path(journal).open('ab') as stream:stream.write(b'{"later":"context"}\n')
                (Path(tmp)/'mutable-design.md').write_text('later review revision')
                self.assertEqual(module.validate_results_first_authorization(ref,config=config),value)
                again=EvidenceClosure();again.walk(ref);self.assertEqual(again.result(),before)
                with self.assertRaisesRegex((IntegrityError,ValueError,RuntimeError),'RF7|lifecycle|closed'):
                    _open_stage_execution(config,purpose='calibration',operation_kind='calibration')
            with _ReportReadScope() as reader,self.assertRaises((IntegrityError,ValueError)):
                module.validate_results_first_authorization(ref,config=config,live=True,report_read=reader)

    def test_cold_authority_ignores_later_admission_state_but_live_rechecks(self):
        from contextlib import ExitStack
        from types import SimpleNamespace
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol,validate_protocol
        from rilo.trajectory_report_read import _ReportReadScope
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.resource_inventory import InventoryResourceError
        module=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config,args,history=authority_inputs(tmp)
            ref=module.prepare_results_first_authorization(config,**args)
            value=module.validate_results_first_authorization(ref,config=config,live=True)
            provision=json.loads(Path(value['initial_resource_provision']['path']).read_text())
            protocol=prepare_trajectory_protocol(config,purpose='calibration',allocation=args['allocation'],
                results_first_authorization=ref,resource_provision=value['initial_resource_provision'])
            authorize_trajectory_protocol(protocol,config['protocol_path'])
            pref=file_reference(config['protocol_path'])
            hold=Path(provision['inventory']['path']).with_name('.'+Path(provision['inventory']['path']).name+'.provision-pending')
            registry=Path(config['registry_path']);registry_bytes=registry.read_bytes()
            forbidden={registry,*map(Path,history['journals'])};original_open=Path.open
            def opened(path,*a,**kw):
                if path in forbidden:raise AssertionError('cold read consulted mutable registry or current journal')
                return original_open(path,*a,**kw)
            def cold_reads():
                with patch.object(Path,'open',opened), \
                     patch('rilo.provenance.discover',side_effect=AssertionError('cold discovery')), \
                     patch('rilo.trajectory_tasks.trajectory_rng',side_effect=AssertionError('cold task RNG')), \
                     patch('rilo.generators.child_rng',side_effect=AssertionError('cold RNG')):
                    self.assertEqual(module.validate_results_first_authorization(ref,config=config),value)
                    self.assertEqual(read_receipt(ref)[0],value)
                    self.assertEqual(validate_protocol(protocol),protocol)
                    direct=EvidenceClosure();direct.walk(ref);expected=direct.result()
                    with _ReportReadScope() as reader:
                        self.assertEqual(module.validate_results_first_authorization(ref,config=config,report_read=reader),value)
                        self.assertEqual(reader.receipt_payload(ref),value)
                        self.assertEqual(reader.protocol(pref),protocol)
                        owned=EvidenceClosure(_report_read=reader);owned.walk(ref)
                        self.assertEqual(owned.result(),expected);reader.barrier(expected)
            for later in ('hold','high_rss','lower_free','missing_registry'):
                with self.subTest(later=later),ExitStack() as stack:
                    if later=='hold':
                        hold.touch();stack.callback(hold.unlink)
                    elif later=='high_rss':
                        high=provision['memory']['allowance_bytes']+1
                        stack.enter_context(patch('rilo.resource_provision._peak_rss',return_value=high))
                        stack.enter_context(patch('rilo.resource_inventory._peak_rss',return_value=high))
                    elif later=='lower_free':
                        reserve=min(fs['free_bytes']-fs['permitted_growth_bytes'] for fs in provision['filesystems'])
                        self.assertGreater(reserve,2*67108864)
                        stack.enter_context(patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=reserve//2)))
                    else:
                        registry.unlink();stack.callback(registry.write_bytes,registry_bytes)
                    cold_reads()
                    with self.assertRaises(ValueError):module.validate_results_first_authorization(ref,config=config,live=True)
            self.assertEqual(module.validate_results_first_authorization(ref,config=config,live=True),value)
            # Cold work uses its own current read budget; it does not waive real
            # scratch shortages or integrity checks on retained inventory bytes.
            with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=0)):
                with self.assertRaises(InventoryResourceError):module.validate_results_first_authorization(ref,config=config)
                with _ReportReadScope() as reader,self.assertRaises(InventoryResourceError):
                    module.validate_results_first_authorization(ref,config=config,report_read=reader)
            descriptor=json.loads(Path(provision['inventory']['path']).read_text())
            backing=Path(descriptor['records']['path']);before=backing.read_bytes()
            try:
                backing.write_bytes(before+b' ')
                with self.assertRaises(ValueError):read_receipt(ref)
                with _ReportReadScope() as reader,self.assertRaises(ValueError):
                    module.validate_results_first_authorization(ref,config=config,report_read=reader)
            finally:backing.write_bytes(before)
            self.assertEqual(module.validate_results_first_authorization(ref,config=config,live=True),value)

    def test_initial_provision_v1_rejects_before_legacy_inventory_read(self):
        from tests.test_resource_provision import literal_v1
        from rilo.trajectory_report_read import _ReportReadScope
        module=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config,args,_=authority_inputs(tmp);ref=module.prepare_results_first_authorization(config,**args)
            value=module.validate_results_first_authorization(ref,config=config)
            legacy,raw=literal_v1(config)
            change=json.loads(Path(args['amendment']['path']).read_text())
            change['initial_resource_provision']=legacy
            value['amendment']=put(Path(tmp)/'bad-amendment.json',change)
            value['initial_resource_provision']=legacy
            bad=publish_receipt(Path(tmp)/'bad-authority',KIND,value)
            original=Path.open
            def opened(path,*a,**kw):
                if path==Path(raw['inventory']['path']):raise AssertionError('legacy inventory dereferenced')
                return original(path,*a,**kw)
            with patch.object(Path,'open',opened):
                with self.assertRaisesRegex(ValueError,'v2'):read_receipt(bad)
                with _ReportReadScope() as reader,self.assertRaisesRegex(ValueError,'v2'):
                    module.validate_results_first_authorization(bad,config=config,report_read=reader)

    def test_rehashed_authority_substitutions_and_missing_second_stop_reject(self):
        module=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config,args,history=authority_inputs(tmp);ref=module.prepare_results_first_authorization(config,**args)
            value=module.validate_results_first_authorization(ref,config=config)
            variants=[('replication_id',True),('run_id',11),('resource_update_rule','unknown'),('historical_inputs',list(reversed(args['historical_inputs']))),
                ('historical_inputs',[args['historical_inputs'][0]]*2),('prior_storage_roots',[]),('execution_scope','production'),
                ('initial_config',dict(config,horizon=dict(config['horizon'],gradient_evaluations=16))),
                ('provenance',dict(value['provenance'],source_tree_hash='0'*64)),('stage_roots',dict(value['stage_roots'],selection=value['stage_roots']['development']))]
            for key,replacement in variants:
                with self.subTest(key=key,replacement=replacement):
                    changed=copy.deepcopy(value);changed[key]=replacement
                    bad=publish_receipt(Path(tmp)/'bad',KIND,changed)
                    with self.assertRaises((IntegrityError,ValueError)):module.validate_results_first_authorization(bad,config=config)
            from rilo.trajectory_report_inputs import REPORT_STAGES,build_trajectory_report_input
            stages={s:dict(status='not_run',reason='never run',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
            empty=build_trajectory_report_input(Path(tmp)/'empty'/'report-input.json',stages=stages,controls_reason='never run')
            changed=copy.deepcopy(value);changed['historical_inputs'][1]=empty
            change=json.loads(Path(args['amendment']['path']).read_text());change['historical_inputs']=changed['historical_inputs']
            changed['amendment']=put(Path(tmp)/'empty-amendment.json',change)
            bad=publish_receipt(Path(tmp)/'bad',KIND,changed)
            with self.assertRaises((IntegrityError,ValueError)):module.validate_results_first_authorization(bad,config=config)

    def test_decision_context_storage_and_role_substitutions_reject_before_discovery(self):
        module=self.module()
        from rilo.trajectory_protocol import prepare_trajectory_protocol
        with tempfile.TemporaryDirectory() as tmp:
            config,args,history=authority_inputs(tmp)
            amendment=json.loads(Path(args['amendment']['path']).read_text())
            for key,replacement in [('decision_records',amendment['decision_records'][::-1]),('scientific_execution_started',True),
                    ('prior_link_encoding','raw'),('contextual_documents',amendment['contextual_documents'][:1]),
                    ('source_manifest',put(Path(tmp)/'wrong-source.json',{}))]:
                with self.subTest(key=key):
                    changed=dict(amendment,**{key:replacement});bad=put(Path(tmp)/f'bad-{key}.json',changed)
                    with patch('rilo.provenance.discover',side_effect=AssertionError('invalid authority discovery')):
                        with self.assertRaises((IntegrityError,ValueError)):module.prepare_results_first_authorization(config,**dict(args,amendment=bad))
            ref=module.prepare_results_first_authorization(config,**args)
            eta=module._project_role(module.validate_results_first_authorization(ref,config=config),'eta_controls')
            from rilo.resource_provision import prepare_resource_provision
            provision=prepare_resource_provision(eta,discovery=discovery(),storage_roots=[Path(tmp).resolve()],
                planned_bytes=forecast(Path(tmp).resolve()),output=Path(tmp).resolve()/'eta-provision.json')
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery before predecessor proof')):
                with self.assertRaisesRegex(IntegrityError,'predecessor|prefix'):
                    prepare_trajectory_protocol(eta,purpose='selection',allocation=args['allocation'],results_first_authorization=ref,resource_provision=provision)
            for field,replacement in [('artifact_root',str(Path(tmp)/'fresh'/'selection')),('protocol_path',str(Path(tmp)/'other.json')),
                    ('registry_path',str(Path(tmp)/'foreign-registry.json'))]:
                changed=dict(config,**{field:replacement})
                with self.subTest(field=field),patch('rilo.provenance.discover',side_effect=AssertionError('role discovery')):
                    with self.assertRaises((IntegrityError,ValueError)):
                        prepare_trajectory_protocol(changed,purpose='calibration',allocation=args['allocation'],results_first_authorization=ref,resource_provision=amendment['initial_resource_provision'])

    def test_legacy_producers_reject_before_discovery_or_rng(self):
        from rilo.trajectory_protocol import prepare_trajectory_protocol,preflight_execution,authorize_trajectory_protocol,run_trajectory_phase
        from rilo.trajectory_profiles import collect_trajectory_profiles
        from rilo.trajectory_evidence import collect_trajectory_calibration
        from rilo.trajectory_recovery import prepare_execution_recovery
        from rilo.trajectories import admit_execution
        with tempfile.TemporaryDirectory() as tmp:
            archive=historical_archive(tmp);config=archive['config'];protocol=json.loads(Path(config['protocol_path']).read_text())
            recovery=read_receipt(archive['recovery'])[0]
            operations=[lambda:prepare_trajectory_protocol(config),lambda:preflight_execution(config,purpose='calibration'),
                lambda:authorize_trajectory_protocol(protocol,config['protocol_path']),lambda:run_trajectory_phase(config,protocol=protocol),
                lambda:collect_trajectory_profiles(config),lambda:collect_trajectory_calibration(config),lambda:admit_execution(config,purpose='calibration'),
                lambda:prepare_execution_recovery(config,original_admission=recovery['original_admission'],previous_report_input=recovery['previous_report_input'],
                    actual_decision_records=[],allocation=recovery['allocation'],prior_storage_roots=recovery['prior_storage_roots'],amendment=recovery['amendment'])]
            for operation in operations:
                with self.subTest(operation=operation),patch('rilo.provenance.discover',side_effect=AssertionError('legacy discovery')),patch('rilo.trajectory_tasks.trajectory_rng',side_effect=AssertionError('legacy RNG')):
                    with self.assertRaisesRegex((IntegrityError,ValueError),'legacy production'):operation()


class AuthorityProjectionTests(unittest.TestCase):
    def test_exact_fixture_projection_capacity_and_seed_stage_identity(self):
        from rilo.trajectory_results_first import _project_role
        from rilo.trajectory_config import validate_trajectory_config
        from rilo.trajectory_tasks import trajectory_seed_manifest
        config=results_first_fixture(Path('/tmp/pure-rf7a-projection'))
        config['resources']['profiling']['enabled']=True
        config.update(artifact_root='/tmp/pure-rf7a-projection/calibration',protocol_path='/tmp/pure-rf7a-projection/calibration/protocol.json')
        value=dict(initial_config=config,stage_roots={role:'/tmp/pure-rf7a-projection/'+role.replace('_','-') for role in ROLES})
        for role,ids in [('calibration',[21,22]),('eta_controls',[22,23]),('selection',[22,23])]:
            projected=_project_role(value,role)
            self.assertEqual(projected['suite_ids'],ids);self.assertEqual(projected['seed_maps'],trajectory_seed_manifest())
            validate_trajectory_config(projected)
        bad=copy.deepcopy(value);bad['initial_config']['statistics']['pilot']['suite_range']=[21,27]
        with self.assertRaisesRegex(IntegrityError,'capacity'):_project_role(bad,'calibration')
        # New pure suite projection lets tests pin all stage IDs without a
        # fabricated completed selection receipt or opening the RF7B lifecycle.
        import rilo.trajectory_results_first as module
        self.assertTrue(hasattr(module,'_role_suite_ids'),'exact role suite projection is missing')
        for role,ids in [('development',[22,23]),('frontier',[24,25]),('pilot',[21,22]),('confirmatory',[26,27])]:
            self.assertEqual(module._role_suite_ids(config,role,fixed_n=2),ids)
        from rilo.trajectory_tasks import trajectory_rng
        import numpy as np
        base=dict(run_id=1,replication_id=0,suite_id=21,stratum_id=0,data_repetition_id=0)
        # Stage is a literal independent PCG word, so the permitted fixture
        # pilot numeric overlap cannot pool development observations.
        self.assertNotEqual(trajectory_rng(dict(base,stage='development'))[0].random(),trajectory_rng(dict(base,stage='pilot'))[0].random())

    def test_real_child_membership_snapshot_is_independent_of_parent(self):
        from rilo.trajectory_results_first import _allocation
        with tempfile.TemporaryDirectory() as tmp:
            config=results_first_fixture(Path(tmp))
            config['run_id'],config['replication_id']=allocate_ids(Path(config['registry_path']),new_run=True)
            parent=allocation_snapshot(config,Path(tmp)/'parent')
            child=copy.deepcopy(config)
            child['run_id'],child['replication_id']=allocate_ids(Path(config['registry_path']),new_run=False,run_id=config['run_id'])
            allocation=allocation_snapshot(child,Path(tmp)/'child')
            self.assertEqual(_allocation(allocation,child)['allocated_replication_ids'],[0,1])
            self.assertEqual(_allocation(parent,config,initial=True)['allocated_replication_ids'],[0])
            with self.assertRaises(IntegrityError):_allocation(parent,child)
            with self.assertRaises(IntegrityError):_allocation(allocation,config,initial=True)

    def test_fresh_markers_partial_publication_and_omitted_storage_reject(self):
        from rilo.trajectory_results_first import prepare_results_first_authorization
        from rilo.resource_provision import prepare_resource_provision
        with tempfile.TemporaryDirectory() as tmp:
            config,args,history=authority_inputs(tmp);root=Path(tmp).resolve();fresh=root/'fresh'
            marker=fresh/'pilot'/'stage-start.json';put(marker,dict(configuration_hash=digest(config)))
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery after work')):
                with self.assertRaisesRegex(IntegrityError,'work|artifact'):prepare_results_first_authorization(config,**args)
            marker.unlink()
            stray=fresh/'orphan-science.bin';stray.write_bytes(b'unowned data')
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery after unnamed artifact')):
                with self.assertRaisesRegex(IntegrityError,'work|artifact'):prepare_results_first_authorization(config,**args)
            stray.unlink()
            partial=fresh/'results-first-authorization'/'partial.json';put(partial,dict(failed=True))
            with self.assertRaisesRegex(IntegrityError,'partial'):prepare_results_first_authorization(config,**args)
            partial.unlink()
            change=json.loads(Path(args['amendment']['path']).read_text())
            change['initial_resource_provision']=prepare_resource_provision(config,discovery=discovery(),storage_roots=[fresh],
                planned_bytes=forecast(fresh),output=fresh/'narrow.json')
            bad=put(root/'narrow-amendment.json',change)
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery before storage coverage')):
                with self.assertRaisesRegex(IntegrityError,'coverage'):prepare_results_first_authorization(config,**dict(args,amendment=bad))


class AuthorityClosureBoundaryTests(unittest.TestCase):
    def test_context_bytes_are_opaque_in_flat_order_and_owned_barrier_rechecks(self):
        from rilo.trajectory_results_first import prepare_results_first_authorization
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_report_read import _ReportReadScope
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            config,args,history=authority_inputs(tmp,context_payload=dict(example=dict(path=str(root/'mutable-latest.json'),sha256='0'*64)))
            change=json.loads(Path(args['amendment']['path']).read_text())
            context=change['contextual_documents'][-1]['reference']
            authority=prepare_results_first_authorization(config,**args)
            with _ReportReadScope() as reader:
                closure=EvidenceClosure(_report_read=reader);closure.walk([context,authority]);refs=closure.result()
                reader.barrier(refs)
                self.assertNotIn(str(root/'mutable-latest.json'),{ref['path'] for ref in refs})
                path=Path(context['path']);raw=path.read_bytes();path.write_bytes(raw+b' ')
                try:
                    with self.assertRaises(IntegrityError):reader.barrier(refs)
                finally:path.write_bytes(raw)

    def test_direct_legacy_publication_seams_reject_before_mutation(self):
        from rilo.trajectory_evidence import retain_trajectory_calibration,finalize_stage_receipt
        with tempfile.TemporaryDirectory() as tmp:
            history=historical_archive(tmp);config=history['config'];root=Path(config['artifact_root'])
            for operation in (lambda:retain_trajectory_calibration(config,{}),
                    lambda:finalize_stage_receipt(root,'trajectory_stage_v1',{},root/'forbidden.json',config=config)):
                with patch('rilo.provenance.discover',side_effect=AssertionError('legacy discovery')),patch('rilo.trajectory_evidence._atomic_write',side_effect=AssertionError('legacy write')):
                    with self.assertRaisesRegex(IntegrityError,'legacy production'):operation()
