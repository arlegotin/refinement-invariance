"""Independent algebra, access, population and stateless-stream checks."""
from dataclasses import fields, FrozenInstanceError
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from rilo.trajectory_tasks import (BatchView, RegressionTask, RegressionCase,
    trajectory_population_manifest, trajectory_seed_manifest, trajectory_rng,
    generate_regression_task, generate_regression_case, regression_loss,
    regression_loss_grad, population_risk, population_excess_risk, target_signal)
from tests.test_trajectory_config import fixture_config


class TrajectoryTaskTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.config = fixture_config(self.tmp.name)
        self.seed = dict(run_id=11, replication_id=0, stage='development', suite_id=21,
                         stratum_id=0, data_repetition_id=0)

    def test_population_geometry_covariance_noise_and_frozen_maps(self):
        manifest = trajectory_population_manifest()
        self.assertEqual(len(manifest['strata']), 32)
        self.assertEqual([(s['n'], s['target_level'], s['covariance_condition'], s['noise_level'])
                          for s in manifest['strata'][:4]],
                         [(2, 'spectral_k1', 1., 0.), (2, 'spectral_k1', 1., .01),
                          (2, 'spectral_k1', 10., 0.), (2, 'spectral_k1', 10., .01)])
        self.config['stratum_ids'] = list(range(32))
        for s in manifest['strata']:
            case = generate_regression_case(self.config, self.seed | {'stratum_id': s['stratum_id']})
            task = case.task; n = s['n']
            self.assertEqual(task.X.shape, (n, 4*n))
            self.assertEqual(case.descriptor['case_id'], f"tr-s{s['stratum_id']:03d}-d0")
            self.assertAlmostEqual(np.linalg.cond(task.covariance), s['covariance_condition'], places=10)
            self.assertAlmostEqual(np.linalg.det(task.covariance), 1., places=10)
            self.assertGreater(np.linalg.det(task.T), 0)
            if s['target_level'].startswith('spectral'):
                expected = 1 if s['target_level'] == 'spectral_k1' else 10
                self.assertAlmostEqual(np.linalg.cond(task.T), expected, places=10)
                self.assertAlmostEqual(np.prod(np.linalg.svd(task.T, compute_uv=False)), 1., places=10)
                for orientation in case.descriptor['orientations'].values():
                    self.assertGreater(np.linalg.det(orientation), 0)
            else:
                a = .25 if s['target_level'] == 'nonnormal_a025' else 1.
                assert_allclose((task.T-np.eye(n))@(task.T-np.eye(n)), 0, atol=2e-15)
                self.assertAlmostEqual(np.linalg.norm(task.T-np.eye(n)), a)
            expected_noise = s['noise_level']*np.sqrt(np.trace(task.T@task.covariance@task.T.T)/n)
            self.assertAlmostEqual(task.noise_std, expected_noise)
            self.assertEqual(population_excess_risk(task.T, task), 0.)
            self.assertEqual(population_risk(task.T, task), n*task.noise_std**2/2)
            self.assertGreater(target_signal(task), 0.)
        for filename, value in [('trajectory_population.json', manifest), ('trajectory_seed_maps.json', trajectory_seed_manifest())]:
            self.assertEqual(json.loads((Path('data/manifests')/filename).read_text()), value)

    def test_gradient_matches_independent_formula_and_finite_difference_ladder(self):
        task = generate_regression_task(self.config, self.seed)
        W = np.array([[.8, -.15], [.2, 1.1]]); D = np.array([[.3, -.2], [.1, .4]])
        loss, G = regression_loss_grad(W, task.X, task.Y)
        expected = (W@task.X-task.Y)@task.X.T/task.X.shape[1]
        assert_allclose(G, expected, atol=1e-15)
        self.assertEqual(loss, regression_loss(W, task.X, task.Y))
        analytic = np.sum(G*D)
        errors = [abs((regression_loss(W+h*D,task.X,task.Y)-regression_loss(W-h*D,task.X,task.Y))/(2*h)-analytic)/abs(analytic)
                  for h in (1e-4, 1e-5, 1e-6, 1e-7)]
        self.assertLess(min(errors), 1e-8)
        assert_allclose(population_excess_risk(W,task), .5*np.linalg.norm((W-task.T)@np.linalg.cholesky(task.covariance))**2)

    def test_owned_immutable_data_and_learner_only_view(self):
        X = np.ones((2,8)); Y = X.copy(); T = np.eye(2); cov = T.copy()
        task = RegressionTask(X,Y,T,cov,.01)
        view = task.batch_view()
        self.assertEqual([f.name for f in fields(BatchView)], ['X','Y'])
        self.assertFalse(hasattr(view, 'T')); self.assertFalse(hasattr(view, 'noise_std'))
        X[0,0] = 99; T[0,0] = 4
        self.assertEqual(task.X[0,0], 1); self.assertEqual(task.T[0,0], 1)
        for a in (task.X,task.Y,task.T,task.covariance,view.X,view.Y):
            self.assertEqual(a.dtype, np.dtype('float64')); self.assertFalse(a.flags.writeable)
        with self.assertRaises(FrozenInstanceError): task.noise_std = 3
        near = RegressionTask(X,Y,np.eye(2)+1e-14*np.array([[0.,1.],[0.,0.]]),cov,.01)
        self.assertGreater(target_signal(near), 0)
        self.assertTrue(np.isfinite(population_excess_risk(np.eye(2),near)/target_signal(near)))
        for bad in (np.full((2,8),np.nan), np.ones((2,7)), np.ones((3,8))):
            with self.assertRaises(ValueError): RegressionTask(bad,Y,np.eye(2),cov,.01)
        for bad_cov in (-np.eye(2),np.array([[1.,.1],[0.,1.]])):
            with self.assertRaises(ValueError): RegressionTask(X,Y,np.eye(2),bad_cov,.01)
        with self.assertRaises(ValueError): RegressionTask(X,Y,np.eye(2),cov,True)

    def test_exact_seed_words_stages_streams_and_single_draw_metadata(self):
        for stage, phaseword in [('development',1), ('pilot',2), ('confirmatory',3), ('frontier',4)]:
            rng, words = trajectory_rng(self.seed | {'stage':stage})
            self.assertEqual(words,[20261031,6,11,0,phaseword,21,0,0,0,0,0])
            reference = np.random.Generator(np.random.PCG64(np.random.SeedSequence(words)))
            assert_array_equal(rng.normal(size=4),reference.normal(size=4))
        case = generate_regression_case(self.config,self.seed)
        other = generate_regression_task(self.config,self.seed)
        assert_array_equal(case.task.X, other.X); assert_array_equal(case.task.Y,other.Y)
        self.assertEqual(case.descriptor['seed_material'],[20261031,6,11,0,1,21,0,0,0,0,0])
        json.dumps(case.descriptor,allow_nan=False)
        original = case.descriptor; original['case_id'] = 'bad'
        self.assertEqual(case.descriptor['case_id'], 'tr-s000-d0')
        self.assertEqual(case.descriptor['rng_state_after']['bit_generator'],'PCG64')
        self.assertIsInstance(case.descriptor['rng_state_after']['state']['state'],int)
        for change in ({'run_id':True}, {'stratum_id':32}, {'method_id':'right_raw'},
                       {'data_repetition_id':1}, {'stage':'robustness'}):
            with self.assertRaises(ValueError): generate_regression_task(self.config,self.seed|change)
        for stream in ('task','batch_order','rewrite','timing_order','primary','finalrisk','DID','pilotSD'):
            _, words = trajectory_rng(self.seed, stream=stream, repetition_id=2 if stream=='rewrite' else 0)
            self.assertEqual(words[9],0)
        from rilo.generators import RegressionTask as Exported, generate_regression_task as public_generate
        self.assertIs(Exported,RegressionTask)
        assert_array_equal(public_generate(self.config,self.seed).X,case.task.X)

    def test_literal_draw_reconstruction_includes_noise_and_rng_position(self):
        # Independent literal words/QR algebra: catches skipped draws, O(n)
        # instead of SO(n), random scale, wrong spectra, and noise covariance.
        self.config['stratum_ids'] = [3,31]
        for sid in (3,31):
            n = 2 if sid==3 else 8
            seed = self.seed | {'stratum_id':sid}
            case = generate_regression_case(self.config,seed)
            rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(
                [20261031,6,11,0,1,21,sid,0,0,0,0])))
            def so():
                q,r = np.linalg.qr(rng.normal(size=(n,n)))
                q *= np.where(np.diag(r)<0,-1.,1.)
                if np.linalg.det(q)<0: q[:,-1] *= -1
                return q
            if sid==3:
                U,V=so(),so(); T=U@V.T
            else:
                basis=so(); T=np.eye(n)-np.outer(basis[:,0],basis[:,1])
            Q=so(); eigenvalues=np.geomspace(1/np.sqrt(10),np.sqrt(10),n)
            covariance=(Q*eigenvalues)@Q.T
            X=(Q*np.sqrt(eigenvalues))@rng.normal(size=(n,4*n))
            noise=.01*np.sqrt(np.trace(T@covariance@T.T)/n)
            Y=T@X+noise*rng.normal(size=(n,4*n))
            assert_allclose(case.task.T,T,rtol=1e-14,atol=1e-14)
            assert_allclose(case.task.X,X,rtol=1e-14,atol=1e-14)
            assert_allclose(case.task.Y,Y,rtol=1e-14,atol=1e-14)
            self.assertEqual(case.descriptor['rng_state_after'],rng.bit_generator.state)

    def test_validation_precedes_rng_and_rejects_malformed_numeric_inputs(self):
        from unittest.mock import patch
        bad = self.config | {'kind':'field_v1'}
        with patch('rilo.trajectory_tasks.trajectory_rng',side_effect=AssertionError('RNG reached')):
            with self.assertRaises(ValueError): generate_regression_task(bad,self.seed)
        for W,X,Y in [(np.zeros((3,3)),np.ones((2,8)),np.ones((2,8))),
                      (np.eye(2),np.ones((2,8)),np.ones((2,7))),
                      (np.eye(2)*1j,np.ones((2,8)),np.ones((2,8))),
                      (np.eye(2),np.full((2,8),float('inf')),np.ones((2,8)))]:
            with self.assertRaises(ValueError): regression_loss_grad(W,X,Y)

    def test_case_descriptor_rejects_corruption_and_noninteger_seed_words(self):
        import copy
        case = generate_regression_case(self.config,self.seed)
        mutations = [lambda d: d['seed_material'].__setitem__(3,False),
                     lambda d: d['orientations'].update(unexpected=np.eye(2).tolist()),
                     lambda d: d['orientations'].__setitem__('U',np.diag([-1.,1.]).tolist()),
                     lambda d: d['rng_state_after']['state'].__setitem__('state',True),
                     lambda d: d['rng_state_before']['state'].__setitem__('state',1),
                     lambda d: d['redraw_counts'].__setitem__('qr',True),
                     lambda d: d['stratum'].__setitem__('stratum_id',False)]
        for mutate in mutations:
            descriptor=copy.deepcopy(case.descriptor); mutate(descriptor)
            with self.subTest(descriptor=descriptor), self.assertRaises(ValueError):
                RegressionCase(case.task,descriptor)
        for change in ({'stage':[]},{'stratum_id':True}):
            with self.assertRaises(ValueError): trajectory_rng(self.seed|change)
        with self.assertRaises(ValueError): trajectory_rng(self.seed,stream=[])

    def test_mathematically_invalid_qr_redraw_is_counted_without_outcome_filtering(self):
        from unittest.mock import patch
        rng,words=trajectory_rng(self.seed)
        class SingularOnce:
            calls=0
            bit_generator=rng.bit_generator
            def normal(self,*,size):
                self.calls+=1
                return np.zeros(size) if self.calls==1 else rng.normal(size=size)
        with patch('rilo.trajectory_tasks.trajectory_rng',return_value=(SingularOnce(),words)):
            case=generate_regression_case(self.config,self.seed)
        self.assertEqual(case.descriptor['redraw_counts'],{'gaussian':0,'qr':1})
