"""Tiny exploratory protected orchestration; no production IDs or data."""
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from rilo import runner
from rilo.analysis import analyze_suites, expected_row_keys, freeze_protocol
from rilo.artifacts import SuiteStore, SuiteKey
from rilo.provenance import build_provenance, digest, file_hash
from tests.test_freeze import protocol_fixture
from tests.test_runner import fake_profiles


def two_suite_protocol(root, **kwargs):
    protocol=protocol_fixture(root, **kwargs)
    protocol.update(state='draft',freeze_hash=None,planned_n=2)
    protocol['config']['suite_ids']=[10,11]
    protocol['provenance'],evidence=build_provenance(protocol['config'])
    protocol['source_revision']=evidence['git_revision']
    protocol['expected_row_keys']=expected_row_keys(protocol['config'])
    return freeze_protocol(protocol,root/'two.json')


class ConfirmationTests(unittest.TestCase):
    def test_completed_pass_survives_high_resource_resume_and_ordinary_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=two_suite_protocol(Path(tmp));config=protocol['config'];root=Path(config['artifact_root'])
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):original=runner.run_confirmation(config,protocol)
            self.assertTrue(original['passed'])
            retained={name:(root/name).read_bytes() for name in ('confirmation.json','confirmation-cost.json','confirmation-admission.json','manifest.json')}
            with patch('rilo.runner._whole_peak',return_value=config['resources']['memory_budget_bytes']*2):high=runner.run_confirmation(config,protocol)
            self.assertTrue(high['passed']);self.assertFalse((root/'resource-failure.json').exists())
            ordinary=runner.run_confirmation(config,protocol)
            self.assertTrue(ordinary['passed'])
            self.assertEqual({name:(root/name).read_bytes() for name in retained},retained)
            self.assertEqual(high['completed_admission'],original['completed_admission'])
            self.assertTrue(high['completed_admission_reused'])
            self.assertEqual(high['resource_gate_scope'],'archived_completed_experiment_admission')
            self.assertEqual(high['resource_gate']['current_process_peak_rss_bytes'],original['resource_gate']['current_process_peak_rss_bytes'])
            self.assertIn('current invocation',high['invocation_cost_scope'])
            self.assertEqual(ordinary['analysis']['primary_interval'],original['analysis']['primary_interval'])
            with SuiteStore(root,protocol['provenance']) as store:analysis=analyze_suites(store,protocol,'confirmatory')
            self.assertEqual(analysis['confirmation_admission_sha256'],original['completed_admission_hash'])

    def test_generation_and_setup_failures_retain_full_rows_and_resume_without_redraw(self):
        import numpy as np
        for target in ('rilo.generators._orientation','rilo.runner.snapshot'):
            with self.subTest(target=target),tempfile.TemporaryDirectory() as tmp:
                protocol=two_suite_protocol(Path(tmp));config=protocol['config']
                with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch(target,side_effect=np.linalg.LinAlgError('numerical setup failed')):
                    result=runner.run_confirmation(config,protocol)
                self.assertEqual(result['completed_suites'],2);self.assertEqual(result['planned_suites'],2)
                self.assertEqual(result['analysis']['observed_rows'],len(protocol['expected_row_keys']))
                self.assertEqual(result['analysis']['failure_rows'],len(protocol['expected_row_keys']))
                self.assertEqual(result['analysis']['claim_status'],'missing_or_failed_primary_rows')
                with patch('rilo.runner.generate_case',side_effect=AssertionError('redraw completed failure')):resumed=runner.run_confirmation(config,protocol)
                self.assertEqual(resumed['completed_suites'],2)
                with SuiteStore(Path(config['artifact_root']),protocol['provenance']) as store:
                    rows=[row for suite in config['suite_ids'] for row in store.load_suite(SuiteKey(0,0,'confirmatory',suite))]
                self.assertEqual(len({tuple(row['seed_material']) for row in rows}),4)
                self.assertTrue(all(row['seed_material'][1]==3 and row['prescribed_condition_pair'] for row in rows))

    def test_failed_generation_checkpoint_is_strict_and_resumes_past_terminal_case(self):
        import numpy as np
        from rilo.artifacts import IntegrityError,load_checkpoint,save_checkpoint
        with tempfile.TemporaryDirectory() as tmp:
            protocol=two_suite_protocol(Path(tmp));config=protocol['config'];root=Path(config['artifact_root'])
            generate=runner.generate_case;publish=runner.save_checkpoint
            def fail_first(stratum,**kwargs):
                if stratum['stratum_id']==0:raise np.linalg.LinAlgError('QR failed')
                return generate(stratum,**kwargs)
            def interrupt(path,payload,arrays):
                publish(path,payload,arrays)
                if Path(path).name=='working-10.json' and payload['next_case']==1:raise RuntimeError('after failed case checkpoint')
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner.generate_case',side_effect=fail_first),patch('rilo.runner.save_checkpoint',side_effect=interrupt),self.assertRaises(RuntimeError):
                runner.run_confirmation(config,protocol)
            path=root/'working-10.json';state,arrays=load_checkpoint(path,protocol['provenance'])
            self.assertEqual(arrays,{});self.assertNotIn('last_case',state)
            key=SuiteKey(config['run_id'],config['replication_id'],'confirmatory',10)
            runner._restore(config,key,state,arrays)
            def reject_invented_diagnostics(checkpoint,checkpoint_arrays):
                from rilo.metrics import Measurement
                corruptions={(name,):123. for name,value in Measurement('numerical_unresolved',
                    failure_code='NUMERICAL_UNRESOLVED',failure_reason='failed setup').to_json().items() if value is None}
                corruptions.update({('residual_absolute',):321.,('local_update_norms',):[999.],
                    ('backward_scaled_residual',):10.,('condition_aware_error_bound',):.1,
                    ('context_diagnostics',):{'invented':1.},('prefix_cache',):[[1.,0.],[0.,1.]],
                    ('resource_admission',):{'invented':True},('method_metadata',):{'invented':1.},
                    ('timing','warmup_ns'):1,('timing','diagnostics_ns'):1,('timing','total_method_ns'):1,
                    ('timing','repetitions'):[{'parent_update_ns':999}],('timing','order_seed_material'):[1],
                    ('timing','order_slot'):0,('timing','method_order'):['invented'],
                    ('timing','setup_ns'):True,('timing','setup_scope'):'invented measurement'})
                for path,value in corruptions.items():
                    bad=copy.deepcopy(checkpoint);target=bad['rows'][0]
                    for name in path[:-1]:target=target[name]
                    target[path[-1]]=value
                    with self.subTest(invented_diagnostic=path,last_case='last_case' in checkpoint),self.assertRaises(IntegrityError):
                        runner._restore(config,key,bad,checkpoint_arrays)
                bad=copy.deepcopy(checkpoint);bad['rows'][0].pop('parent_norm')
                with self.subTest(missing_diagnostic='parent_norm'),self.assertRaises(IntegrityError):runner._restore(config,key,bad,checkpoint_arrays)
            reject_invented_diagnostics(state,arrays)
            variants=[]
            for field,value in [('schema_version',True),('case_id','s044-d0'),('stage','unknown'),('data_repetition_id',True)]:
                bad=copy.deepcopy(state);bad['failed_case'][field]=value;variants.append((bad,{}))
            bad=copy.deepcopy(state);bad['failed_case']['seed_material'][5]=99;variants.append((bad,{}))
            bad=copy.deepcopy(state);bad['failed_case']['B']=[[1.,0.],[0.,1.]];variants.append((bad,{}))
            bad=copy.deepcopy(state);bad['rows'][0]['failure_reason']='different failure';variants.append((bad,{}))
            bad=copy.deepcopy(state);bad['schema_version']=True;variants.append((bad,{}))
            bad=copy.deepcopy(state);bad['suite_key']['run_id']=False;variants.append((bad,{}))
            variants.append((state,{'W':np.eye(2)}))
            for index,(bad,bad_arrays) in enumerate(variants):
                with self.subTest(index=index),self.assertRaises(IntegrityError):runner._restore(config,key,bad,bad_arrays)
            def continue_generation(stratum,**kwargs):
                if kwargs['suite_id']==10 and stratum['stratum_id']==0:raise AssertionError('redraw retained failure')
                return fail_first(stratum,**kwargs)
            def interrupt_after_success(path,payload,arrays):
                publish(path,payload,arrays)
                if Path(path).name=='working-10.json' and payload['next_case']==2:raise RuntimeError('after later successful case')
            with patch('rilo.runner.generate_case',side_effect=continue_generation),patch('rilo.runner.save_checkpoint',side_effect=interrupt_after_success),self.assertRaises(RuntimeError):runner.run_confirmation(config,protocol)
            successful_state,successful_arrays=load_checkpoint(path,protocol['provenance'])
            self.assertIn('last_case',successful_state)
            runner._restore(config,key,successful_state,successful_arrays)
            reject_invented_diagnostics(successful_state,successful_arrays)
            for mutation in ('seed','marker','all_markers'):
                bad=copy.deepcopy(successful_state)
                if mutation=='seed':bad['rows'][0]['case_setup_failure']['seed_material'][5]=99
                elif mutation=='marker':bad['rows'][0].pop('case_setup_failure')
                else:
                    for row in bad['rows']:
                        if row['case_id']=='s000-d0':row.pop('case_setup_failure')
                with self.subTest(previous_failure=mutation),self.assertRaises(IntegrityError):runner._restore(config,key,bad,successful_arrays)
            with patch('rilo.runner.generate_case',side_effect=continue_generation):result=runner.run_confirmation(config,protocol)
            self.assertEqual(result['completed_suites'],2);self.assertEqual(result['analysis']['failure_rows'],12)
            self.assertEqual(result['analysis']['observed_rows'],len(protocol['expected_row_keys']))

    def test_numeric_generator_errors_are_retained_but_config_and_integrity_errors_escape(self):
        import numpy as np
        from rilo.artifacts import IntegrityError
        for kind in ('svd','svd_zero','solve','nonfinite','configuration','integrity'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as tmp:
                protocol=two_suite_protocol(Path(tmp));config=protocol['config'];generate=runner.generate_case
                def fail(stratum,**kwargs):
                    if kind=='svd':
                        with patch('rilo.generators.np.linalg.svd',side_effect=np.linalg.LinAlgError('SVD did not converge')):return generate(stratum,**kwargs)
                    if kind=='svd_zero':
                        with patch('rilo.generators.np.linalg.svd',return_value=np.array([1.,0.])):return generate(stratum,**kwargs)
                    if kind=='solve':raise np.linalg.LinAlgError('generator solve failed')
                    if kind=='nonfinite':raise ValueError('factor must be finite')
                    if kind=='configuration':raise ValueError('stratum differs from frozen main population')
                    raise IntegrityError('bad source binding')
                with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner.generate_case',side_effect=fail):
                    if kind in ('configuration','integrity'):
                        with self.assertRaises(IntegrityError if kind=='integrity' else ValueError):runner.run_confirmation(config,protocol)
                    else:
                        result=runner.run_confirmation(config,protocol)
                        self.assertEqual(result['completed_suites'],2)
                        self.assertEqual(result['analysis']['failure_rows'],len(protocol['expected_row_keys']))

    def test_confirmation_retains_planned_count_and_resumes_without_draws(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=two_suite_protocol(Path(tmp));config=protocol['config']
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):
                result=runner.run_confirmation(config,protocol)
            self.assertEqual(result['completed_suites'],2);self.assertEqual(result['planned_suites'],2)
            self.assertEqual(result['analysis']['observed_rows'],len(protocol['expected_row_keys']))
            with SuiteStore(Path(config['artifact_root']),protocol['provenance']) as store:
                rows=[r for s in config['suite_ids'] for r in store.load_suite(SuiteKey(0,0,'confirmatory',s))]
            self.assertEqual(len({tuple(r['seed_material']) for r in rows}),4)
            self.assertEqual({r['seed_material'][1] for r in rows},{3})
            receipt=Path(result['completed_admission_artifact']).read_bytes()
            with patch('rilo.runner.generate_case',side_effect=AssertionError('redraw')),patch('rilo.analysis.bootstrap_interval',side_effect=AssertionError('repeat inference outside admitted cost')):
                resumed=runner.run_confirmation(config,protocol)
            self.assertEqual(resumed['completed_suites'],2)
            self.assertEqual(Path(result['completed_admission_artifact']).read_bytes(),receipt)
            self.assertEqual(resumed['analysis']['confirmation_admission_sha256'],file_hash(Path(result['completed_admission_artifact'])))

    def test_invalid_freeze_and_upstream_evidence_reject_before_any_rng(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=two_suite_protocol(Path(tmp));config=protocol['config']
            variants=[]
            bad=copy.deepcopy(config);bad['numerics']['dtype']='float32';variants.append((bad,protocol))
            bad=copy.deepcopy(protocol);bad['provenance']['generator_hash']='f'*64;bad['freeze_hash']=None;bad['freeze_hash']=digest(bad);variants.append((config,bad))
            for config_arg,protocol_arg in variants:
                with self.subTest(config=config_arg),patch('rilo.runner.child_rng',side_effect=AssertionError('draw')),patch('rilo.generators.child_rng',side_effect=AssertionError('draw')),self.assertRaises(ValueError):
                    runner.run_confirmation(config_arg,protocol_arg)
            path=Path(protocol['selection']['artifact']).parent/'selection-cost.json';path.write_bytes(path.read_bytes()+b' ')
            with patch('rilo.generators.child_rng',side_effect=AssertionError('draw')),self.assertRaises(ValueError):runner.run_confirmation(config,protocol)

    def test_missing_final_admission_remains_unresolved_until_safe_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=two_suite_protocol(Path(tmp));config=protocol['config']
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._complete_admission',side_effect=RuntimeError('crash before final admission')):
                with self.assertRaises(RuntimeError):runner.run_confirmation(config,protocol)
            with SuiteStore(Path(config['artifact_root']),protocol['provenance']) as store:result=analyze_suites(store,protocol,'confirmatory')
            self.assertEqual(result['claim_status'],'confirmation_admission_unresolved');self.assertFalse(result['robust_superiority'])
            with patch('rilo.runner.generate_case',side_effect=AssertionError('redraw')):resumed=runner.run_confirmation(config,protocol)
            self.assertIsNotNone(resumed['analysis']['confirmation_admission_sha256'])

    def test_no_candidate_and_numerical_failures_are_retained(self):
        for distinct in (True,False):
            with self.subTest(distinct=distinct),tempfile.TemporaryDirectory() as tmp:
                protocol=two_suite_protocol(Path(tmp),distinct=distinct)
                with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._update',side_effect=ValueError('solve failed')):
                    result=runner.run_confirmation(protocol['config'],protocol)
                self.assertEqual(result['completed_suites'],2)
                self.assertEqual(result['analysis']['observed_rows'],len(protocol['expected_row_keys']))
                self.assertFalse(result['analysis']['robust_superiority'])
                self.assertEqual(result['analysis']['claim_status'],'missing_or_failed_primary_rows' if distinct else 'no_distinct_candidate')
                self.assertGreater(result['analysis']['failure_rows'],0)

    def test_replication_gets_linked_child_seal_fresh_identity_and_oracle(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=two_suite_protocol(Path(tmp));before=copy.deepcopy(protocol)
            admission=runner._complete_admission
            def complete(*args):
                self.assertEqual(args[-1],0,'fresh oracle processing is already in the current invocation')
                return admission(*args)
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._complete_admission',side_effect=complete):
                result=runner.confirm_replication(protocol,registry=Path(protocol['config']['registry_path']))
            child=json.loads(Path(result['protocol_artifact']).read_text())
            self.assertEqual(protocol,before);self.assertEqual(child['config']['replication_id'],1)
            self.assertEqual(child['config']['suite_ids'],protocol['config']['suite_ids'])
            for field in ('population','method_configs','numerics','timing','resources'):self.assertEqual(child['config'][field],protocol['config'][field])
            self.assertEqual(child['bootstrap']['rng_spec']['replication_id'],1)
            self.assertEqual(child['replication']['parent_freeze_hash'],protocol['freeze_hash'])
            self.assertTrue(result['independent_oracle']['passed'])
            self.assertEqual(result['completed_suites'],2)

    def test_cli_confirmation_and_replication(self):
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);protocol=two_suite_protocol(root);config=root/'config.json';config.write_text(json.dumps(protocol['config']))
            for args in (['run','--phase','confirmatory','--config',str(config),'--protocol',str(root/'two.json')],['confirm-replication','--protocol',str(root/'two.json')]):
                result=subprocess.run([sys.executable,'-m','rilo',*args],capture_output=True,text=True)
                self.assertIn(result.returncode,(0,4),result.stderr)
                self.assertEqual(json.loads(result.stdout)['completed_suites'],2)

    def test_negative_comparison_and_favorable_intervals_still_execute_exact_n(self):
        from rilo.analysis import paired_interval
        for favorable in (False,True):
            with self.subTest(favorable=favorable),tempfile.TemporaryDirectory() as tmp:
                protocol=two_suite_protocol(Path(tmp));config=protocol['config'];measure_method=runner._measure_method
                def measurement(*args,**kwargs):
                    row=measure_method(*args,**kwargs)
                    candidate=row['method_id']==protocol['primary']['candidate_id']
                    row.update(status='ok',failure_code=None,failure_reason=None,
                        residual_relative=(.2 if favorable else .7)+.001*row['suite_id'] if candidate else .5)
                    return row
                def final_only(differences,confidence=.95):
                    self.assertEqual(len(differences),2)
                    return paired_interval(differences,confidence)
                with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._measure_method',side_effect=measurement),patch('rilo.analysis.paired_interval',side_effect=final_only):
                    result=runner.run_confirmation(config,protocol)
                self.assertEqual(result['completed_suites'],2)
                self.assertEqual(result['analysis']['claim_status'],'robust_superiority' if favorable else 'no_superiority')

    def test_replication_oracle_failure_remains_blocked_on_standalone_analysis(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp:
            protocol=two_suite_protocol(Path(tmp))
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.robustness.independent_residual',return_value=np.zeros((2,2))):
                result=runner.confirm_replication(protocol,registry=Path(protocol['config']['registry_path']))
            child=json.loads(Path(result['protocol_artifact']).read_text())
            with SuiteStore(Path(child['config']['artifact_root']),child['provenance']) as store:
                analysis=analyze_suites(store,child,'confirmatory')
            self.assertEqual(analysis['claim_status'],'independent_oracle_failed')
            self.assertFalse(analysis['robust_superiority'])
            self.assertFalse(runner.run_confirmation(child['config'],child)['passed'])

    def test_completed_admission_and_oracle_bytes_are_bound_to_analysis(self):
        from rilo.artifacts import IntegrityError,load_checkpoint,save_checkpoint
        with tempfile.TemporaryDirectory() as tmp:
            protocol=two_suite_protocol(Path(tmp));config=protocol['config']
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):result=runner.run_confirmation(config,protocol)
            path=Path(result['completed_admission_artifact']);state,arrays=load_checkpoint(path,protocol['provenance'])
            state['completed_admission']['accounted_experiment_ns']=0;save_checkpoint(path,state,arrays)
            with SuiteStore(Path(config['artifact_root']),protocol['provenance']) as store,self.assertRaises(IntegrityError):analyze_suites(store,protocol,'confirmatory')

    def test_replication_rejects_altered_scientific_settings_and_parent_bytes(self):
        from rilo.analysis import _validate_protocol
        with tempfile.TemporaryDirectory() as tmp:
            protocol=two_suite_protocol(Path(tmp))
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):result=runner.confirm_replication(protocol,registry=Path(protocol['config']['registry_path']))
            child=json.loads(Path(result['protocol_artifact']).read_text())
            changed=copy.deepcopy(child);changed['h']=.2;changed['freeze_hash']=None;changed['freeze_hash']=digest(changed)
            with self.assertRaises(ValueError):_validate_protocol(changed,sealed=True)
            parent_path=Path(child['replication']['parent_artifact']);parent_path.write_bytes(parent_path.read_bytes()+b' ')
            with patch('rilo.generators.child_rng',side_effect=AssertionError('draw')),self.assertRaises(ValueError):runner.run_confirmation(child['config'],child)

    def test_completed_resource_failure_keeps_both_intervals_and_is_sticky(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=two_suite_protocol(Path(tmp));config=protocol['config'];final=runner._final_resources
            def blocked(*args,**kwargs):
                with patch('rilo.runner._whole_peak',return_value=config['resources']['memory_budget_bytes']+1):return final(*args,**kwargs)
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._final_resources',side_effect=blocked):result=runner.run_confirmation(config,protocol)
            self.assertEqual(result['completed_suites'],2);self.assertFalse(result['passed'])
            self.assertEqual(result['analysis']['claim_status'],'resource_limited')
            self.assertIsNotNone(result['analysis']['primary_interval']);self.assertIsNotNone(result['analysis']['bootstrap_interval'])
            receipt=Path(result['completed_admission_artifact']).read_bytes()
            with patch('rilo.runner.generate_case',side_effect=AssertionError('redraw')),patch('rilo.analysis.bootstrap_interval',side_effect=AssertionError('repeat inference')),patch('rilo.runner._whole_peak',return_value=1):resumed=runner.run_confirmation(config,protocol)
            self.assertFalse(resumed['passed']);self.assertEqual(resumed['analysis']['claim_status'],'resource_limited')
            self.assertEqual(Path(result['completed_admission_artifact']).read_bytes(),receipt)
