"""Retained suite inference: fixed denominators, seed words and no RNG audit."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from rilo.analysis import bootstrap_interval
from rilo.trajectory_analysis import pilot_sd, infer_endpoints, bootstrap_spec
from tests.test_trajectory_config import fixture_config


class TrajectoryAnalysisTests(unittest.TestCase):
    def test_opt_in_samples_preserve_default_bootstrap_result_and_literal_words(self):
        config=fixture_config('/tmp/not-drawn','confirmatory')
        spec=bootstrap_spec(config,'primary')
        self.assertEqual(spec,dict(run_id=11,replication_id=0,phase='confirmatory',suite_id=0,
                                  stratum_id=0,data_repetition_id=0,stream_id=10))
        budget=dict(batch_resamples=20,min_batches=3,max_batches=3,max_resamples=60,
                    max_wall_seconds=120.,max_memory_bytes=64*2**20)
        values=np.array([-.03,-.01]);saved=[]
        ordinary=bootstrap_interval(values,rng_spec=spec,h=.02,budget=budget)
        retained=bootstrap_interval(values,rng_spec=spec,h=.02,budget=budget,samples_sink=saved.append)
        self.assertEqual(ordinary,retained)
        self.assertFalse(saved[0].flags.writeable)
        rng=np.random.Generator(np.random.PCG64(np.random.SeedSequence([20261031,7,11,0,3,0,0,0,0,0,10])))
        self.assertEqual(saved[0][0],float(np.mean(values[rng.integers(0,2,size=2)])))
        np.testing.assert_allclose(np.quantile(saved[0],[.025,.975]),[ordinary['lower'],ordinary['upper']])

    def test_pilot_uses_sd_only_and_retains_draws_without_stream14(self):
        from rilo.trajectory_config import default_config,validate_trajectory_config
        from rilo.analysis import choose_suite_count
        fixture=fixture_config('/tmp/not-drawn','pilot')
        fixture['statistics']['pilot']['bootstrap_resamples']=2000
        self.assertEqual(validate_trajectory_config(fixture),fixture)
        values=np.array([-.01,.01])
        a,draws=pilot_sd(values,fixture)
        b,_=pilot_sd(values+10,fixture)
        self.assertEqual(a['sd_precision_satisfied'],b['sd_precision_satisfied'])
        self.assertEqual(a['used_suites'],2)
        self.assertEqual(a['rng_spec']['stream_id'],13)
        self.assertEqual(a['rng_spec']['phase'],'pilot')
        self.assertEqual(len(draws),2000)
        self.assertFalse(a['expand_for_sd'])
        flat,_=pilot_sd(np.ones(2),fixture)
        self.assertFalse(flat['sd_precision_satisfied'])
        self.assertFalse(flat['expand_for_sd'])
        self.assertIsNone(flat['required_n'])
        # The production-shaped pure planning contract retains literal N14;
        # no task, store, registry or scientific receipt is produced here.
        config=default_config(Path('/tmp/pure-production-sd'),'pilot')
        config.update(run_id=11,replication_id=0)
        for method in config['method_configs']:method['rate']=.01
        config['selection_binding']=dict(receipt_path='/tmp/selection.json',receipt_sha256='a'*64,selected_rates_hash='b'*64)
        self.assertEqual(validate_trajectory_config(config),config)
        values=np.linspace(-.01,.01,14)
        a,draws=pilot_sd(values,config)
        b,_=pilot_sd(values+10,config)
        self.assertEqual(a['sd_precision_satisfied'],b['sd_precision_satisfied'])
        self.assertEqual(a['used_suites'],14)
        self.assertEqual(a['rng_spec']['stream_id'],13)
        self.assertEqual(a['rng_spec']['phase'],'pilot')
        self.assertEqual(len(draws),2000)
        self.assertEqual(a['sd_upper'],max(a['sd'],float(np.quantile(draws,.975))))
        self.assertEqual(a['required_n'],8)
        self.assertEqual(choose_suite_count(a['sd_upper'],.02,minimum=2),3)
        flat,_=pilot_sd(np.ones(14),config)
        self.assertFalse(flat['sd_precision_satisfied'])
        self.assertTrue(flat['expand_for_sd'])
        self.assertIsNone(flat['required_n'])

    def test_both_intervals_guardrails_and_degeneracy_persist(self):
        config=fixture_config('/tmp/not-drawn','confirmatory')
        result,arrays=infer_endpoints({'primary':[-.031,-.029], 'final_risk':[.1,.11], 'D':[-.01,-.02]},config)
        self.assertTrue(result['primary_positive'])
        self.assertTrue(result['material'])
        self.assertTrue(result['final_risk_regression'])
        self.assertEqual(set(result['endpoints']),{'primary','final_risk','D'})
        self.assertEqual(set(arrays),{'primary','final_risk','D'})
        flat,_=infer_endpoints({name:[-.03,-.03] for name in ('primary','final_risk','D')},config)
        self.assertFalse(flat['primary_positive'])
        self.assertEqual(flat['claim_status'],'degenerate_unresolved')
        failed,_=infer_endpoints({'primary':[None,-.03],'final_risk':[.1,.2],'D':[.1,.2]},config)
        self.assertFalse(failed['primary_positive'])
        self.assertEqual(failed['claim_status'],'missing_or_failed_primary_rows')
        self.assertIsNone(failed['endpoints']['primary']['student_t'])

    def test_historical_sample_audit_detects_tampering_without_rng(self):
        from rilo.trajectory_oracle import audit_resamples,audit_pilot_samples
        from rilo.artifacts import IntegrityError
        c=fixture_config('/tmp/not-drawn','confirmatory')
        values={'primary':[-.031,-.029],'final_risk':[.1,.11],'D':[-.01,-.02]}
        result,arrays=infer_endpoints(values,c)
        with patch('rilo.analysis.child_rng',side_effect=AssertionError('RNG')):
            self.assertTrue(audit_resamples(result,arrays,values)['passed'])
            bad={k:a.copy() for k,a in arrays.items()};bad['primary']+=1
            with self.assertRaises(IntegrityError):audit_resamples(result,bad,values)
        pilot=fixture_config('/tmp/not-drawn','pilot')
        check,draws=pilot_sd([-.01,.01],pilot);check['values']={'primary':[-.01,.01]}
        with patch('rilo.trajectory_analysis.child_rng',side_effect=AssertionError('RNG')):
            self.assertTrue(audit_pilot_samples(check,draws,pilot)['passed'])

    def test_secondary_degeneracy_remains_visible_without_replacing_primary_gate(self):
        config=fixture_config('/tmp/not-drawn','confirmatory')
        result,_=infer_endpoints({'primary':[-.031,-.029],'final_risk':[.1,.1],'D':[0.,0.]},config)
        self.assertTrue(result['primary_positive'])
        self.assertTrue(result['endpoints']['D']['student_t']['degenerate'])
        self.assertFalse(result['reduced_rewrite_penalty_support'])
        self.assertFalse(result['guardrails_resolved'])

    def test_negative_is_resolved_and_mc_budget_failures_remain_unresolved(self):
        c=fixture_config('/tmp/not-drawn','confirmatory')
        negative,_=infer_endpoints({'primary':[.03,.031],'final_risk':[.1,.11],'D':[.01,.02]},c)
        self.assertEqual(negative['claim_status'],'nonpositive')
        self.assertFalse(negative['primary_positive'])
        from rilo.trajectory_analysis import bootstrap_budget
        budget=bootstrap_budget(c);budget['max_memory_bytes']=1
        self.assertEqual(c['statistics']['bootstrap']['memory_bytes'],64*2**20)
        with patch('rilo.trajectory_analysis.bootstrap_budget',return_value=budget):
            unresolved,draws=infer_endpoints({'primary':[-.03,-.031],'final_risk':[.1,.11],'D':[.01,.02]},c)
        self.assertEqual(unresolved['claim_status'],'mc_precision_unresolved')
        self.assertTrue(all(len(a)==0 for a in draws.values()))
        self.assertIsNotNone(unresolved['endpoints']['primary']['student_t'])
        self.assertEqual(unresolved['endpoints']['primary']['bootstrap']['resource_reason'],'memory_budget')


class ResultsFirstTrajectoryAnalysisTests(unittest.TestCase):
    def test_results_first_endpoints_have_typed_samples_and_independent_audit(self):
        from tests.test_execution_policy import results_first_fixture
        from rilo.provenance import digest
        from rilo.trajectory_oracle import audit_resamples
        from rilo.trajectory_config import default_config
        production=default_config(Path('/tmp/production-contract'),'confirmatory')['statistics']['bootstrap']
        self.assertEqual((production['resamples_per_batch'],production['min_batches']),(2000,4))
        with tempfile.TemporaryDirectory() as tmp:
            c=results_first_fixture(tmp)
            values={name:[-.031,-.029] for name in ('primary','final_risk','D')}
            result,arrays=infer_endpoints(values,c,samples_root=Path(tmp).resolve()/'samples',
                source_tree_hash='2'*64,protocol_hash='3'*64)
            self.assertEqual(result['schema_version'],2);self.assertEqual(arrays,{})
            self.assertTrue(result['primary_positive'])
            with patch('rilo.analysis.child_rng',side_effect=AssertionError('RNG')):
                self.assertTrue(audit_resamples(result,arrays,values)['passed'])
            for name,entry in result['endpoints'].items():
                self.assertEqual(entry['bootstrap']['samples']['kind'],'bootstrap_samples_v1')

    def test_new_saved_schema_rejects_unknown_and_changed_claims(self):
        from tests.test_execution_policy import results_first_fixture
        from rilo.trajectory_oracle import audit_resamples
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            c=results_first_fixture(Path(tmp).resolve())
            values={name:[.03,.031] for name in ('primary','final_risk','D')}
            result,arrays=infer_endpoints(values,c,samples_root=Path(c['artifact_root'])/'samples',source_tree_hash='2'*64,protocol_hash='3'*64)
            for mutate in ('extra','flag','count_bool','missing','wrong_target','wrong_dtype'):
                bad=copy.deepcopy(result)
                if mutate=='extra':bad['endpoints']['primary']['bootstrap']['max_batches']=20
                elif mutate=='flag':bad['primary_positive']=True
                elif mutate=='count_bool':bad['endpoints']['primary']['bootstrap']['n']=True
                elif mutate=='missing':bad['complete']=False
                elif mutate=='wrong_target':bad['endpoints']['primary']['bootstrap']['endpoint_mc_target']=-1
                else:bad['endpoints']['primary']['bootstrap']['resamples']=float(bad['endpoints']['primary']['bootstrap']['resamples'])
                with self.subTest(mutate=mutate),self.assertRaises((ValueError,IntegrityError)):audit_resamples(bad,arrays,values)

    def test_schema2_audit_binds_student_t_confidence_and_saved_denominator(self):
        from tests.test_execution_policy import results_first_fixture
        from rilo.analysis import paired_interval
        from rilo.trajectory_oracle import audit_resamples
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            config=results_first_fixture(Path(tmp).resolve())
            values={name:[-.031,-.029] for name in ('primary','final_risk','D')}
            inference,arrays=infer_endpoints(values,config,samples_root=Path(config['artifact_root'])/'samples',
                source_tree_hash='2'*64,protocol_hash='3'*64)
            self.assertTrue(audit_resamples(inference,arrays,values)['passed'])
            for mutation in ('confidence','denominator','extra_values','missing_values','extra_endpoint','missing_endpoint'):
                bad=copy.deepcopy(inference);vectors=copy.deepcopy(values)
                if mutation=='confidence':
                    for name in vectors:bad['endpoints'][name]['student_t']=paired_interval(np.array(vectors[name]),.5)
                elif mutation=='denominator':
                    for name in vectors:
                        vectors[name]=[-.031,-.030,-.029]
                        bad['endpoints'][name]['student_t']=paired_interval(np.array(vectors[name]),.95)
                elif mutation=='extra_values':vectors['undeclared']=[-.031,-.029]
                elif mutation=='missing_values':del vectors['D']
                elif mutation=='extra_endpoint':bad['endpoints']['undeclared']=copy.deepcopy(bad['endpoints']['D'])
                else:del bad['endpoints']['D']
                with self.subTest(mutation=mutation),self.assertRaises((ValueError,IntegrityError)):
                    audit_resamples(bad,arrays,vectors)
                if mutation in ('confidence','denominator'):
                    with self.subTest(mutation=mutation,values=None),self.assertRaises((ValueError,IntegrityError)):
                        audit_resamples(bad,arrays)

    def test_schema2_audit_checks_missing_endpoint_vectors_against_fixed_n(self):
        from tests.test_execution_policy import results_first_fixture
        from rilo.trajectory_oracle import audit_resamples
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            config=results_first_fixture(Path(tmp).resolve())
            values={'primary':[None,-.029],'final_risk':[-.031,-.029],'D':[-.031,-.029]}
            inference,arrays=infer_endpoints(values,config,samples_root=Path(config['artifact_root'])/'samples',
                source_tree_hash='2'*64,protocol_hash='3'*64)
            self.assertTrue(audit_resamples(inference,arrays,values)['passed'])
            for mutation in ('short','long','finite_missing','missing_complete','extra','absent'):
                vectors=copy.deepcopy(values)
                if mutation=='short':vectors['primary']=[None]
                elif mutation=='long':vectors['primary']=[None,-.030,-.029]
                elif mutation=='finite_missing':vectors['primary']=[-.031,-.029]
                elif mutation=='missing_complete':vectors['D']=[None,-.029]
                elif mutation=='extra':vectors['undeclared']=[None,None]
                else:del vectors['primary']
                with self.subTest(mutation=mutation),self.assertRaises((ValueError,IntegrityError)):
                    audit_resamples(inference,arrays,vectors)
