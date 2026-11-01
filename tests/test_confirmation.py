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
