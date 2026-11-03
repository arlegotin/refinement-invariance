"""Suite inference catches pseudoreplication, optimistic precision and lost failures."""
import unittest
from pathlib import Path
import tempfile
from unittest.mock import patch

import numpy as np
from scipy.stats import t

from rilo.analysis import (paired_interval, bootstrap_interval, choose_suite_count,
                           calibrate_pilot, analyze_suites)
from rilo.artifacts import SuiteStore, SuiteKey, RowKey
from tests.test_freeze import protocol_fixture


def rng_spec(phase='confirmatory'):
    return dict(run_id=0, replication_id=0, phase=phase, suite_id=0,
                stratum_id=0, data_repetition_id=0, stream_id=0)


def bootstrap_budget():
    return dict(batch_resamples=100, min_batches=3, max_batches=6,
                max_resamples=600, max_wall_seconds=10., max_memory_bytes=1000000)


def sd_criterion():
    return dict(initial_suites=14, max_suites=28, relative_half_width=.5,
                confidence=.95, sd_resamples=200, stream_id=1)


def forecast():
    return dict(h_values=[.05,.1], measured_suite_seconds=2., measured_suite_bytes=1000,
                measured_peak_rss_bytes=1000, fixed_seconds=1., fixed_bytes=100,
                runtime_budget_seconds=10000., storage_budget_bytes=10000000,
                memory_budget_bytes=1000000)


class AnalysisTests(unittest.TestCase):
    def test_paired_interval_uses_suite_count(self):
        d=np.array([-.2,-.1,0,.1,.2]); result=paired_interval(d)
        self.assertEqual(result['n'],5)
        self.assertLess(abs(result['mean']),1e-15)
        self.assertAlmostEqual(result['half_width'],t.ppf(.975,4)*np.std(d,ddof=1)/np.sqrt(5))
        self.assertAlmostEqual(result['lower'],-result['upper'])
        self.assertFalse(result['degenerate'])

    def test_scaled_variance_and_identical_values_are_distinguished(self):
        result=paired_interval(np.array([-1e-300,0.,1e-300]))
        self.assertFalse(result['degenerate']); self.assertGreater(result['half_width'],0)
        same=paired_interval(np.full(5,-.1))
        self.assertTrue(same['degenerate']);self.assertEqual(same['half_width'],0)
        for d in ([1.],[[1.,2.]], [0.,float('nan')], [1e308,-1e308]):
            with self.subTest(d=d),self.assertRaises(ValueError):paired_interval(np.array(d))

    def test_suite_planning_satisfies_t_width_and_rejects_unbounded_counts(self):
        n=choose_suite_count(.2,.05)
        self.assertGreaterEqual(n,2);self.assertLessEqual(t.ppf(.975,n-1)*.2/np.sqrt(n),.05)
        self.assertEqual(choose_suite_count(0.,.1),2)
        for args in ((1e300,1e-300),(-1.,.1),(.1,0.),(.1,True)):
            with self.subTest(args=args),self.assertRaises(ValueError):choose_suite_count(*args)

    def test_bootstrap_reproduces_whole_pair_reference(self):
        from rilo.generators import child_rng
        d=np.array([-.2,-.1,0.,.1,.2]);budget=bootstrap_budget();budget.update(max_batches=3,max_resamples=300)
        result=bootstrap_interval(d,rng_spec=rng_spec(),h=1e-9,budget=budget)
        means=[]
        for repetition in range(300):
            rng,_=child_rng('bootstrap',**rng_spec(),repetition_id=repetition)
            means.append(float(np.mean(d[rng.integers(0,5,size=5)])))
        expected=np.quantile(means,[.025,.975])
        np.testing.assert_allclose([result['lower'],result['upper']],expected,rtol=0,atol=1e-15)
        self.assertEqual(result,bootstrap_interval(d,rng_spec=rng_spec(),h=1e-9,budget=budget))
        self.assertEqual(result['resampling_unit'],'whole_paired_suite')
        self.assertEqual(result['status'],'mc_precision_unresolved')
        self.assertEqual(result['resamples'],300)

    def test_bootstrap_budget_and_degeneracy_remain_explicit(self):
        budget=bootstrap_budget();budget['max_resamples']=2
        result=bootstrap_interval(np.array([-.2,.1]),rng_spec=rng_spec(),h=.1,budget=budget)
        self.assertFalse(result['mc_precision_satisfied']);self.assertEqual(result['resamples'],0)
        self.assertIsNone(result['lower'])
        result=bootstrap_interval(np.full(4,-.1),rng_spec=rng_spec(),h=.1,budget=bootstrap_budget())
        self.assertTrue(result['degenerate'])
        self.assertEqual(result['lower'],-.1)

    def test_pilot_sd_precision_and_measured_resource_curve(self):
        result=calibrate_pilot(np.linspace(-.2,.2,28),h=.1,criterion=sd_criterion(),
            rng_spec=rng_spec('pilot'),budget=bootstrap_budget(),resource_forecast=forecast())
        self.assertEqual(result['used_suites'],14)
        self.assertGreater(result['sd_upper'],np.std(np.linspace(-.2,.2,28)[:14],ddof=1))
        self.assertTrue(result['sd_precision_satisfied'])
        self.assertEqual(result['planning_status'],'feasible')
        self.assertEqual(len(result['precision_compute_curve']),2)
        for row in result['precision_compute_curve']:
            self.assertEqual(row['forecast_seconds'],1+2*row['required_n'])
        criterion=sd_criterion();criterion['relative_half_width']=1e-9
        result=calibrate_pilot(np.linspace(-.2,.2,28),h=.1,criterion=criterion,
            rng_spec=rng_spec('pilot'),budget=bootstrap_budget(),resource_forecast=forecast())
        self.assertEqual(result['used_suites'],28);self.assertFalse(result['sd_precision_satisfied'])
        limited=forecast();limited['runtime_budget_seconds']=1
        result=calibrate_pilot(np.linspace(-.2,.2,28),h=.1,criterion=sd_criterion(),
            rng_spec=rng_spec('pilot'),budget=bootstrap_budget(),resource_forecast=limited)
        self.assertEqual(result['planning_status'],'resource_limited')

    def test_complete_suite_pairing_failure_denominators_and_sensitivity(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=protocol_fixture(Path(tmp)); config=protocol['config']
            with SuiteStore(Path(config['artifact_root']),protocol['provenance']) as store:
                candidate=protocol['primary']['candidate_id'];comparator=protocol['primary']['comparator_id']
                for suite in config['suite_ids']:
                    rows=[];expected=set()
                    for obj in protocol['expected_row_keys']:
                        key=RowKey.from_json(obj)
                        if key.suite_id!=suite:continue
                        expected.add(key)
                        rows.append(dict(**{k:v for k,v in obj.items() if k!='schema_version'},
                            stratum_id=int(key.case_id[1:4]),data_repetition_id=0,
                            gradient_norm=1.,status='ok',residual_relative=(.2+.01*suite if key.method_id==candidate else .5)))
                    store.commit_suite(SuiteKey(config['run_id'],config['replication_id'],'confirmatory',suite),rows,expected)
                result=analyze_suites(store,protocol,'confirmatory')
                self.assertEqual(result['primary_interval']['n'],len(config['suite_ids']))
                self.assertEqual(result['planned_rows'],len(protocol['expected_row_keys']))
                self.assertIn('bootstrap_interval',result)
                self.assertEqual(len(result['per_stratum']),2)
                self.assertTrue(all(row['planned_rows']==18 for row in result['per_stratum']))
                self.assertTrue(all(abs(row['mean_difference']+.29)<1e-14 for row in result['per_stratum']))
                with patch('rilo.analysis.bootstrap_interval',return_value=dict(lower=.1,upper=.2,degenerate=False,mc_precision_satisfied=True)):
                    sensitive=analyze_suites(store,protocol,'confirmatory')
                self.assertTrue(sensitive['inference_sensitive']);self.assertFalse(sensitive['robust_superiority'])
                from rilo.runner import _complete_admission,perf_counter_ns
                from rilo.provenance import build_provenance
                _,evidence=build_provenance(config)
                _complete_admission(config,store,dict(memory_admission=dict(allowance_bytes=1)),
                    evidence['discovery'],None,None,perf_counter_ns(),0)
                limited=analyze_suites(store,protocol,'confirmatory')
                self.assertEqual(limited['claim_status'],'resource_limited')
                self.assertFalse(limited['robust_superiority'])
                self.assertIsNotNone(limited['primary_interval']);self.assertIsNotNone(limited['bootstrap_interval'])
            # Missing entire suites retain the full planned count and block inference.
            other=Path(tmp)/'missing'
            with SuiteStore(other,protocol['provenance']) as store:
                missing=analyze_suites(store,protocol,'confirmatory')
            self.assertFalse(missing['robust_superiority'])
            self.assertEqual(missing['missing_suites'],config['suite_ids'])
            self.assertEqual(missing['planned_rows'],len(protocol['expected_row_keys']))

    def test_stalled_primary_retains_failure_denominator(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=protocol_fixture(Path(tmp));config=protocol['config'];candidate=protocol['primary']['candidate_id']
            with SuiteStore(Path(config['artifact_root']),protocol['provenance']) as store:
                for suite in config['suite_ids']:
                    keys={RowKey.from_json(row) for row in protocol['expected_row_keys'] if row['suite_id']==suite}
                    rows=[]
                    for key in keys:
                        stalled=suite==0 and key.method_id==candidate and key.mass_id==0
                        rows.append(dict(**{k:v for k,v in key.to_json().items() if k!='schema_version'},stratum_id=int(key.case_id[1:4]),
                            data_repetition_id=0,gradient_norm=1.,status='stall' if stalled else 'ok',residual_relative=None if stalled else .5,
                            failure_reason='synthetic stall' if stalled else None))
                    store.commit_suite(SuiteKey(config['run_id'],config['replication_id'],'confirmatory',suite),rows,keys)
                result=analyze_suites(store,protocol,'confirmatory')
            self.assertEqual(result['claim_status'],'missing_or_failed_primary_rows')
            self.assertEqual(result['failure_rows'],2);self.assertEqual(result['complete_pairs'],2)
            self.assertEqual(result['primary_planned_rows'],36);self.assertFalse(result['robust_superiority'])

    def test_pilot_runner_binds_development_selection_without_retuning_and_resumes(self):
        import copy
        from rilo import runner
        from tests.test_runner import tiny_config,fake_profiles
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);development=tiny_config(root)
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):selected=runner.run_phase(development)
            config=copy.deepcopy(development);config.pop('selection')
            config.update(phase='pilot',suite_ids=[100,101,102,103],artifact_root=str(root/'pilot'))
            for method in ('candidate','comparator'):
                chosen=selected['selection'][method]
                if chosen['method_id'] not in {m['method_id'] for m in config['method_configs']}:config['method_configs'].append(chosen)
            criterion=sd_criterion();criterion.update(initial_suites=2,max_suites=4,relative_half_width=2.,sd_resamples=100)
            config['pilot']=dict(h=.1,sd_precision_criterion=criterion,bootstrap_calibration_budget=bootstrap_budget(),
                resource_forecast=dict(h_values=[.05,.1],confirmation_resources=copy.deepcopy(config['resources'])),
                selection=dict(artifact=selected['selection_artifact'],sha256=selected['selection_artifact_hash'],provenance=selected['provenance']))
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner.select_local_rules',side_effect=AssertionError('pilot retuned')),patch('rilo.runner._complete_admission',side_effect=InterruptedError('before completed pilot admission')):
                with self.assertRaises(InterruptedError):runner.run_phase(config)
            pilot_root=Path(config['artifact_root'])
            self.assertTrue((pilot_root/'pilot.json').is_file());self.assertTrue((pilot_root/'pilot-cost.json').is_file())
            self.assertFalse((pilot_root/'pilot-admission.json').exists())
            with patch('rilo.runner.generate_case',side_effect=AssertionError('admission recovery redraw')),patch('rilo.runner.select_local_rules',side_effect=AssertionError('pilot retuned')):
                result=runner.run_phase(config)
            self.assertEqual(result['completed_admission']['stage'],'pilot')
            self.assertIn(result['pilot']['planning_status'],('feasible','no_distinct_candidate','sd_precision_unresolved','resource_limited'))
            self.assertGreaterEqual(result['completed_suites'],2)
            with SuiteStore(Path(config['artifact_root']),result['provenance']) as store:
                rows=store.load_suite(SuiteKey(config['run_id'],config['replication_id'],'pilot',100))
            self.assertTrue(all(row['seed_material'][1]==2 and row['seed_material'][4]==2 for row in rows))
            scientific=Path(result['pilot_artifact']).read_bytes()
            with patch('rilo.runner.generate_case',side_effect=AssertionError('resume redraw')),patch('rilo.runner.select_local_rules',side_effect=AssertionError('resume retune')):
                resumed=runner.run_phase(config)
            self.assertEqual(Path(resumed['pilot_artifact']).read_bytes(),scientific)
            self.assertEqual(resumed['pilot_stage_resources'],result['pilot_stage_resources'])
            self.assertEqual(resumed['retained_pilot_stage_ns'],result['pilot_stage_resources']['elapsed_ns'])

    def test_cli_freezes_and_analyzes_complete_temporary_protocol(self):
        import io,json
        from contextlib import redirect_stdout
        from rilo.__main__ import main
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);protocol=protocol_fixture(root);path=root/'frozen.json'
            with redirect_stdout(io.StringIO()):self.assertEqual(main(['freeze','--protocol',str(path)]),0)
            output=io.StringIO()
            with redirect_stdout(output):code=main(['analyze','--phase','confirmatory','--protocol',str(path)])
            self.assertEqual(code,4)
            self.assertEqual(json.loads(output.getvalue())['claim_status'],'missing_or_failed_primary_rows')
            output=io.StringIO()
            with redirect_stdout(output):self.assertEqual(main(['analyze','--phase','pilot','--protocol',str(path)]),0)
            self.assertEqual(json.loads(output.getvalue())['claim_status'],'pilot_calibration_only')

    def test_pilot_simulations_report_empirical_precision_without_coverage_claim(self):
        result=calibrate_pilot(np.linspace(-.2,.2,28),h=.1,criterion=sd_criterion(),rng_spec=rng_spec('pilot'),
            budget=bootstrap_budget(),resource_forecast=forecast())
        simulation=result['precision_simulation']
        self.assertEqual(simulation['suite_count'],result['required_n'])
        self.assertEqual(simulation['completed'],200)
        self.assertGreaterEqual(simulation['fraction_half_width_at_most_h'],0.)
        self.assertLessEqual(simulation['fraction_half_width_at_most_h'],1.)
        self.assertFalse(simulation['population_coverage_guaranteed'])

    def test_pilot_stage_runtime_and_peak_survive_resume(self):
        import copy
        from rilo import runner
        from tests.test_runner import tiny_config,fake_profiles
        for resource in ('runtime','memory'):
            with self.subTest(resource=resource),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);development=tiny_config(root)
                with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):selected=runner.run_phase(development)
                config=copy.deepcopy(development);config.pop('selection');config.update(phase='pilot',suite_ids=[100,101],artifact_root=str(root/'pilot'))
                for name in ('candidate','comparator'):
                    chosen=selected['selection'][name]
                    if chosen['method_id'] not in {m['method_id'] for m in config['method_configs']}:config['method_configs'].append(chosen)
                criterion=sd_criterion();criterion.update(initial_suites=2,max_suites=2,relative_half_width=2.,sd_resamples=30)
                config['pilot']=dict(h=.1,sd_precision_criterion=criterion,bootstrap_calibration_budget=bootstrap_budget(),
                    resource_forecast=dict(h_values=[.1],confirmation_resources=copy.deepcopy(config['resources'])),
                    selection=dict(artifact=selected['selection_artifact'],sha256=selected['selection_artifact_hash'],provenance=selected['provenance']))
                if resource=='runtime':config['resources']['runtime_budget_seconds']=30.
                else:config['resources']['memory_budget_bytes']=10000
                clock=[0];peak=[1]
                def calibrate(*args,**kwargs):
                    result=calibrate_pilot(*args,**kwargs)
                    if resource=='runtime':clock[0]+=40_000_000_000
                    else:peak[0]=20000
                    return result
                with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.analysis.calibrate_pilot',side_effect=calibrate),patch('rilo.runner.perf_counter_ns',side_effect=lambda:clock[0]),patch('rilo.runner._whole_peak',side_effect=lambda:peak[0]):
                    result=runner.run_phase(config)
                self.assertFalse(result['passed']);self.assertEqual(result['resource_gate']['status'],'resource_blocked')
                before={path.name:path.read_bytes() for path in Path(config['artifact_root']).glob('*.json') if path.name in ('pilot.json','pilot-cost.json','resource-failure.json')}
                clock[0]=0;peak[0]=1
                with patch('rilo.runner.perf_counter_ns',side_effect=lambda:clock[0]),patch('rilo.runner._whole_peak',side_effect=lambda:peak[0]),patch('rilo.runner.generate_case',side_effect=AssertionError('redraw')),patch('rilo.analysis.calibrate_pilot',side_effect=AssertionError('recalibration')):
                    resumed=runner.run_phase(config)
                self.assertFalse(resumed['passed'])
                self.assertEqual(resumed['resource_gate']['whole_run_peak_rss_bytes'],20000 if resource=='memory' else 1)
                if resource=='runtime':self.assertEqual(resumed['accounted_experiment_ns'],40_000_000_000)
                self.assertEqual({name:(Path(config['artifact_root'])/name).read_bytes() for name in before},before)

    def test_pilot_expansion_obeys_total_calibration_resample_budget(self):
        import copy
        from rilo import runner
        from tests.test_runner import tiny_config,fake_profiles
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);development=tiny_config(root)
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):selected=runner.run_phase(development)
            config=copy.deepcopy(development);config.pop('selection');config.update(phase='pilot',suite_ids=list(range(100,108)),artifact_root=str(root/'pilot'))
            for name in ('candidate','comparator'):
                chosen=selected['selection'][name]
                if chosen['method_id'] not in {m['method_id'] for m in config['method_configs']}:config['method_configs'].append(chosen)
            criterion=sd_criterion();criterion.update(initial_suites=2,max_suites=8,relative_half_width=1e-9,sd_resamples=30)
            budget=bootstrap_budget();budget['max_resamples']=60
            config['pilot']=dict(h=.1,sd_precision_criterion=criterion,bootstrap_calibration_budget=budget,
                resource_forecast=dict(h_values=[.1],confirmation_resources=copy.deepcopy(config['resources'])),
                selection=dict(artifact=selected['selection_artifact'],sha256=selected['selection_artifact_hash'],provenance=selected['provenance']))
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):result=runner.run_phase(config)
            self.assertEqual(result['pilot']['calibration_resamples_actual'],60)
            self.assertEqual(result['completed_suites'],4)
            self.assertEqual(result['pilot']['planning_status'],'sd_precision_unresolved')


class ResultsFirstBootstrapTests(unittest.TestCase):
    def test_field_bootstrap_completes_after_120_seconds(self):
        from rilo.bootstrap_samples import BootstrapSamples
        from rilo.analysis import field_bootstrap_interval
        from rilo.execution_policy import field_bootstrap_budget
        from rilo.generators import child_rng
        from tests.test_bootstrap_samples import identity
        budget=field_bootstrap_budget();self.assertEqual((budget['batch_resamples'],budget['min_batches']),(1000,4))
        with tempfile.TemporaryDirectory() as tmp:
            samples=BootstrapSamples(Path(tmp).resolve()/'samples',identity=identity(),memory_bytes=budget['max_memory_bytes'])
            observed=[]
            with patch('rilo.analysis.perf_counter',side_effect=lambda:1000.+len(observed)*121.), \
                 patch('rilo.analysis.child_rng',wraps=child_rng) as rng:
                result=field_bootstrap_interval(np.array([-.001,.001]),rng_spec=rng_spec(),h=.02,
                    samples=samples,budget=budget,boundary=observed.append)
            self.assertEqual(result['resamples'],4000)
            self.assertEqual([c.kwargs['repetition_id'] for c in rng.call_args_list],list(range(4000)))
            self.assertTrue(result['mc_precision_satisfied'])
