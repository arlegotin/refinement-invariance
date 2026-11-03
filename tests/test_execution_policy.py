"""Pure version contracts and closed unreleased producer routes."""
import copy
from dataclasses import FrozenInstanceError
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rilo.trajectory_config import default_config, validate_trajectory_config
from rilo.configuration import read_json, validate_config
from rilo.provenance import digest


def results_first_fixture(root):
    c=default_config(Path(root),'development')
    c.update(run_id=11,replication_id=0,suite_ids=[21,22],execution_scope='fixture',stratum_ids=[0,3,16,31])
    c['population'].update(name='trajectory_fixture_v1',fixture_id='paired_fixture_v1')
    c['horizon'].update(gradient_evaluations=8,native_gradient_hard_cap=8)
    c['rewrites']['milestones']=[1,3,5]
    c['statistics']['fixed_n']=2
    c['statistics']['pilot'].update(initial_suites=2,suite_range=[21,100],bootstrap_resamples=20)
    c['statistics']['bootstrap']['resamples_per_batch']=20
    for method in c['method_configs']:
        if 'rate' in method:method['rate']=.01
    return c


def fixture_provenance(config):
    """Self-contained identity evidence; no environment discovery or suite data."""
    evidence=dict(schema_version=1,source_manifest={},generator_manifest={},dependencies={},stable_environment={})
    provenance=dict(schema_version=1,configuration_hash=digest(config),row_schema='trajectory_v1',
        source_tree_hash=digest({}),generator_hash=digest({}),dependencies_hash=digest({}),environment_hash=digest({}))
    return provenance,evidence


class ExecutionPolicyTests(unittest.TestCase):
    def test_new_policy_rejects_unknown_and_legacy_promotion(self):
        self.assertEqual(default_config(Path('/tmp/pure-policy'),'development')['schema_version'],2)
        from rilo.execution_policy import results_first_policy,validate_execution_policy,policy_for_config
        policy=results_first_policy()
        self.assertEqual(policy,dict(schema_version=1,kind='results_first_execution_v1',wall_clock_termination=False,
                                     elapsed_accounting='observed_nonoverlapping_segments'))
        for key in policy:
            bad=copy.deepcopy(policy);del bad[key]
            with self.subTest(missing=key),self.assertRaises(ValueError):validate_execution_policy(bad)
        for delta in ({'schema_version':True},{'wall_clock_termination':0},{'kind':'legacy_capped'},
                      {'max_seconds':float('inf')},{'max_seconds':1e300},{'extra':None}):
            with self.subTest(delta=delta),self.assertRaises(ValueError):validate_execution_policy(dict(policy,**delta))
        value=validate_execution_policy(policy)
        with self.assertRaises(FrozenInstanceError):value.kind='legacy_capped'
        self.assertEqual(policy_for_config(default_config(Path('.'),'development')),value)
        legacy=default_config(Path('.'),'development',policy='legacy_capped')
        promoted=copy.deepcopy(legacy);promoted.update(schema_version=2,kind='trajectory_config_v2',execution_policy=policy)
        with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
             patch('rilo.generators.child_rng',side_effect=AssertionError('RNG')):
            with self.assertRaises(ValueError):validate_trajectory_config(promoted,allow_draft=True)
        for delta in ({'schema_version':True},{'kind':'trajectory_config_v9'},{'execution_policy':policy}):
            with self.subTest(delta=delta),self.assertRaises(ValueError):policy_for_config(dict(legacy,**delta))

    def test_elapsed_is_observed_without_a_new_policy_termination(self):
        from rilo.execution_policy import ExecutionPolicy,results_first_policy,validate_execution_policy,policy_for_config,elapsed_gate
        policy=validate_execution_policy(results_first_policy())
        for observed in (0,1,14_400_000_000_001,10**30):
            self.assertTrue(elapsed_gate(policy,elapsed_ns=observed))
        legacy=policy_for_config(default_config(Path('.'),'development',policy='legacy_capped'))
        self.assertTrue(elapsed_gate(legacy,elapsed_ns=100,legacy_limit_ns=100))
        self.assertFalse(elapsed_gate(legacy,elapsed_ns=101,legacy_limit_ns=100))
        with self.assertRaises(ValueError):elapsed_gate(legacy,elapsed_ns=0)
        for malformed in (None,ExecutionPolicy(True,'results_first_execution_v1',False,'observed_nonoverlapping_segments'),
                          ExecutionPolicy(1,'results_first_execution_v1',0,'observed_nonoverlapping_segments')):
            with self.assertRaises(ValueError):elapsed_gate(malformed,elapsed_ns=0)
        for value in (True,-1,1.,float('inf')):
            with self.subTest(value=value),self.assertRaises(ValueError):elapsed_gate(policy,elapsed_ns=value)
            with self.subTest(limit=value),self.assertRaises(ValueError):elapsed_gate(legacy,elapsed_ns=0,legacy_limit_ns=value)

    def test_closed_new_trajectory_nested_contract_and_capacity(self):
        for stage in ('development','pilot','confirmatory','frontier'):
            c=default_config(Path('.'),stage)
            self.assertEqual(validate_trajectory_config(c,allow_draft=True),c)
            self.assertEqual(c['statistics']['bootstrap'],dict(completion_policy='endpoint_mc_precision_v1',
                resamples_per_batch=2000,min_batches=4,memory_bytes=67108864,endpoint_mc_h_fraction=.1))
            self.assertEqual(c['statistics']['pilot'],dict(initial_suites=14,expansion_factor=2,suite_range=[7000000,8000000],
                expansion_reason='SD_precision_only',sd_confidence=.95,relative_sd_half_width=.4,bootstrap_resamples=2000))
            for section,old in [('resources','runtime_budget_seconds'),('resources','memory_budget_bytes'),
                                ('tuning','max_seconds_per_profile'),('tuning','max_settings_per_profile'),
                                ('statistics','max_n')]:
                bad=copy.deepcopy(c);bad[section][old]=1e300
                with self.subTest(stage=stage,old=old),self.assertRaises(ValueError):validate_trajectory_config(bad,allow_draft=True)
        c=default_config(Path('.'),'confirmatory');c['statistics']['fixed_n']=64;c['suite_ids']=list(range(8000000,8000064))
        self.assertEqual(validate_trajectory_config(c,allow_draft=True),c)
        c['statistics']['fixed_n']=1000001
        with self.assertRaises(ValueError):validate_trajectory_config(c,allow_draft=True)
        with tempfile.TemporaryDirectory() as tmp:
            c=results_first_fixture(tmp);self.assertEqual(validate_trajectory_config(c),c)
            for mutate in (lambda v:v.update(execution_scope='production'),
                           lambda v:v['statistics']['bootstrap'].update(min_batches=2),
                           lambda v:v['statistics']['pilot'].update(suite_range=[21,6000001]),
                           lambda v:v['statistics']['pilot'].update(suite_range=[22,100])):
                bad=copy.deepcopy(c);mutate(bad)
                with self.assertRaises(ValueError):validate_trajectory_config(bad)

    def test_null_authorized_v3_fixture_is_constructible_but_not_production(self):
        from rilo.trajectory_protocol import prepare_trajectory_protocol,validate_protocol,_hash_protocol,run_trajectory_phase,authorize_trajectory_protocol
        from rilo.trajectories import admit_execution
        with tempfile.TemporaryDirectory() as tmp:
            c=results_first_fixture(tmp)
            with patch('rilo.trajectory_protocol.build_provenance',side_effect=fixture_provenance):
                protocol=prepare_trajectory_protocol(c)
            self.assertEqual((protocol['schema_version'],protocol['kind']),(3,'trajectory_protocol_v3'))
            self.assertIsNone(protocol['results_first_authorization']);self.assertIs(protocol['claim_eligible'],False)
            self.assertEqual(validate_protocol(protocol),protocol)
            production=default_config(Path(tmp),'development');production.update(run_id=12,replication_id=0)
            for method in production['method_configs']:
                if 'rate' in method:method['rate']=.01
            validate_trajectory_config(production)
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
                 patch('rilo.generators.child_rng',side_effect=AssertionError('RNG')):
                for operation in (lambda:run_trajectory_phase(c),lambda:admit_execution(c),
                                  lambda:prepare_trajectory_protocol(production)):
                    with self.assertRaisesRegex(ValueError,'results.first.*closed|integration'):operation()
                with self.assertRaisesRegex(ValueError,'results-first operations/seals require a resource provision'):
                    authorize_trajectory_protocol(protocol,Path(tmp)/'live.json')
                self.assertFalse(list(Path(c['artifact_root']).glob('execution-*.jsonl')))
                for mutate in (lambda p:p.pop('results_first_authorization'),
                               lambda p:p.update(config=production),
                               lambda p:p.update(claim_eligible=True),
                               lambda p:p['config'].update(execution_scope='production'),
                               lambda p:p['config'].update(schema_version=1,kind='trajectory_config_v1')):
                    bad=copy.deepcopy(protocol);mutate(bad)
                    bad['provenance']['configuration_hash']=digest(bad['config']);bad['seal_hash']=_hash_protocol(bad)
                    with self.assertRaises(ValueError):validate_protocol(bad)
                from tests.test_trajectory_config import fixture_config
                legacy=fixture_config(tmp);validate_trajectory_config(legacy)
                old=copy.deepcopy(protocol);old['config']=legacy;old['provenance']['configuration_hash']=digest(legacy);old['seal_hash']=_hash_protocol(old)
                with self.assertRaises(ValueError):validate_protocol(old)

    def test_new_field_shapes_and_unknown_kind_dispatch(self):
        from rilo.study import prospective_settings
        from rilo.analysis import validate_bootstrap_budget
        settings=prospective_settings()
        self.assertEqual(settings['schema_version'],2)
        self.assertEqual(settings['tuning'],dict(tau_tune=1e-6,completion_policy='two_consecutive_refinements_v1'))
        self.assertEqual(settings['bootstrap_budget'],dict(completion_policy='endpoint_mc_precision_v1',batch_resamples=1000,
            min_batches=4,max_memory_bytes=67108864))
        validate_bootstrap_budget(settings['bootstrap_budget'])
        old=prospective_settings(policy='legacy_capped')
        self.assertEqual(digest(old),'18a07490486cfb31bf7e89a4bd77778a517da2c2f3a438b9be0106976720214c')
        validate_bootstrap_budget(old['bootstrap_budget'])
        for delta in ({'batch_resamples':2000},{'max_batches':40},{'min_batches':True}):
            with self.assertRaises(ValueError):validate_bootstrap_budget(dict(settings['bootstrap_budget'],**delta))
        base=read_json(Path(__file__).resolve().parents[1]/'configs/smoke.json')
        c=copy.deepcopy(base);c.update(schema_version=2,execution_policy=settings['execution_policy'],resources=settings['resources'])
        c['selection']={k:v for k,v in c['selection'].items() if k in ('tau_tune','resolution_justification')}
        c['selection']['completion_policy']='two_consecutive_refinements_v1'
        self.assertEqual(validate_config(c),c)
        for bad in (dict(base,kind='unknown'),dict(base,schema_version=2,execution_policy=settings['execution_policy']),
                    dict(c,schema_version=True),dict(c,kind='trajectory_config_v9')):
            with self.assertRaises(ValueError):validate_config(bad)


    def test_new_field_operations_reject_before_discovery_rng_or_registry(self):
        from rilo.study import prospective_settings
        from rilo.analysis import bootstrap_interval,calibrate_pilot
        from rilo import runner
        from tests.test_analysis import rng_spec,sd_criterion,forecast
        settings=prospective_settings()
        c=read_json(Path(__file__).resolve().parents[1]/'configs/smoke.json')
        c.update(schema_version=2,execution_policy=settings['execution_policy'],resources=settings['resources'])
        c['selection']={k:v for k,v in c['selection'].items() if k in ('tau_tune','resolution_justification')}
        c['selection']['completion_policy']='two_consecutive_refinements_v1'
        protected=copy.deepcopy(c);protected.update(phase='confirmatory');del protected['selection']
        with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
             patch('rilo.generators.child_rng',side_effect=AssertionError('RNG')), \
             patch('rilo.runner._registry_admits',side_effect=AssertionError('registry')):
            operations=(lambda:runner.run_phase(c),lambda:runner.run_suite(c,0,None),
                lambda:runner.run_confirmation(protected,{}),
                lambda:bootstrap_interval([-.1,.1],rng_spec=rng_spec(),h=.02,budget=settings['bootstrap_budget']),
                lambda:calibrate_pilot([-.1,.1],h=.02,criterion=sd_criterion(),rng_spec=rng_spec('pilot'),
                    budget=settings['bootstrap_budget'],resource_forecast=forecast()))
            for operation in operations:
                with self.assertRaisesRegex(ValueError,'results.first.*closed|integration'):operation()

    def test_new_provenance_keeps_trajectory_row_and_generator_identity(self):
        from rilo.provenance import build_provenance
        record={k:{} for k in ('os','interpreter','dependencies','blas','layout','threads')}
        record['hardware']={k:dict(value=v) for k,v in dict(model='fixture',chip='fixture',native_architecture='fixture',
            physical_memory_bytes=1000000,physical_cpu_count=1,translated_process=False).items()}
        with tempfile.TemporaryDirectory() as tmp,patch('rilo.provenance.discover',return_value=record):
            provenance,evidence=build_provenance(results_first_fixture(tmp))
        self.assertEqual(provenance['row_schema'],'trajectory_v1')
        self.assertEqual(set(evidence['generator_manifest']),{'src/rilo/generators.py','data/manifests/main_population.json',
            'data/manifests/seed_maps.json','src/rilo/trajectory_tasks.py','src/rilo/trajectory_config.py',
            'data/manifests/trajectory_population.json','data/manifests/trajectory_seed_maps.json'})


    def test_cli_rejects_unknown_kinds_and_closed_new_execution_without_discovery(self):
        import json
        import io
        from contextlib import redirect_stderr
        from rilo.__main__ import main
        with tempfile.TemporaryDirectory() as tmp,patch('rilo.provenance.discover',side_effect=AssertionError('discovery')),redirect_stderr(io.StringIO()):
            root=Path(tmp);path=root/'input.json'
            path.write_text(json.dumps(dict(kind='trajectory_protocol_future')))
            for command in (['freeze'],['confirm-replication'],['analyze','--phase','trajectories']):
                with self.subTest(command=command):self.assertEqual(main(command+['--protocol',str(path)]),2)
            path.write_text(json.dumps(results_first_fixture(root)))
            self.assertEqual(main(['run','--phase','trajectories','--config',str(path)]),2)
            self.assertFalse(Path(results_first_fixture(root)['artifact_root']).exists())

    def test_field_pilot_versions_reject_budget_mixing_before_legacy_selection_reads(self):
        from rilo.study import prospective_settings
        settings=prospective_settings()
        base=read_json(Path(__file__).resolve().parents[1]/'configs/smoke.json')
        base.update(phase='pilot',suite_ids=list(range(14)));del base['selection']
        base['pilot']=dict(h=.01,sd_precision_criterion=dict(initial_suites=14,max_suites=14,relative_half_width=.4,
            confidence=.95,sd_resamples=2000,stream_id=1),bootstrap_calibration_budget=settings['bootstrap_budget'],
            resource_forecast=dict(h_values=[.01],confirmation_resources=copy.deepcopy(base['resources'])),selection={})
        new=copy.deepcopy(base);new.update(schema_version=2,execution_policy=settings['execution_policy'],resources=settings['resources'])
        new['pilot']['resource_forecast']['confirmation_resources']=settings['resources']
        with patch('rilo.analysis.selection_binding',side_effect=AssertionError('legacy selection reader')):
            with self.assertRaises(ValueError):validate_config(base)
            with self.assertRaisesRegex(ValueError,'results.first.*closed|integration'):validate_config(new)
            new['pilot']['bootstrap_calibration_budget']=prospective_settings(policy='legacy_capped')['bootstrap_budget']
            with self.assertRaises(ValueError):validate_config(new)

    def test_field_replication_dispatch_rejects_new_and_unknown_versions_before_discovery(self):
        import io
        import json
        from contextlib import redirect_stderr,redirect_stdout
        from rilo.__main__ import main
        from rilo.protected import confirm_replication
        from rilo.study import prospective_settings
        from tests.test_freeze import protocol_fixture
        settings=prospective_settings()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);old=protocol_fixture(root)
            new=copy.deepcopy(old)
            new.update(schema_version=2,execution_policy=settings['execution_policy'])
            new['config'].update(schema_version=2,execution_policy=settings['execution_policy'],resources=settings['resources'])
            new['bootstrap']['budget']=settings['bootstrap_budget']
            new['provenance']['configuration_hash']=digest(new['config'])
            cases=[('results_first',new),('unknown',dict(old,schema_version=9)),('boolean',dict(old,schema_version=True))]
            for name,protocol in cases:
                protocol['freeze_hash']=None;protocol['freeze_hash']=digest(protocol)
                path=root/f'{name}.json';path.write_text(json.dumps(protocol))
                with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
                     patch('rilo.generators.child_rng',side_effect=AssertionError('RNG')), \
                     patch('rilo.analysis.child_rng',side_effect=AssertionError('inference RNG')), \
                     patch('rilo.protected.allocate_ids',side_effect=AssertionError('registry allocation')), \
                     patch('rilo.runner._registry_admits',side_effect=AssertionError('registry admission')):
                    with self.subTest(name=name,route='direct'),self.assertRaises(ValueError):
                        confirm_replication(protocol,registry=Path(old['config']['registry_path']))
                    with self.subTest(name=name,route='CLI'),redirect_stderr(io.StringIO()),redirect_stdout(io.StringIO()):
                        self.assertEqual(main(['confirm-replication','--protocol',str(path)]),2)
