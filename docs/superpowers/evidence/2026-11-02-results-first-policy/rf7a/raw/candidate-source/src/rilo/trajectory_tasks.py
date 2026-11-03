"""Separate paired-regression population and evaluator/learner access boundary.

Draw order v1: target orientations, covariance orientation, X columns, noise
(including a zero-noise Gaussian draw). No outcome-based rejection is allowed.
"""
import copy
from dataclasses import dataclass
import json
import math

import numpy as np

from .circuits import Array, JsonObject, _copy_array, _matrix
from .generators import MASTER_SEED, SEED_NAMESPACE, _seed_word

STAGES = {'development': 1, 'pilot': 2, 'confirmatory': 3, 'frontier': 4}
STREAMS = {'task': 0, 'batch_order': 1, 'rewrite': 2, 'timing_order': 20,
           'primary': 10, 'finalrisk': 11, 'DID': 12, 'pilotSD': 13}
SEED_FIELDS = {'run_id', 'replication_id', 'stage', 'suite_id', 'stratum_id', 'data_repetition_id'}


def trajectory_seed_manifest() -> JsonObject:
    return dict(schema_version=1, name='trajectory_seed_maps_v1', master_seed=MASTER_SEED,
                rng_bit_generator='PCG64', namespace_map=dict(SEED_NAMESPACE),
                stage_map=dict(STAGES), stage_namespace_aliases={'frontier': 'robustness'},
                stream_map=dict(STREAMS),
                stream_namespaces={s: 'timing_order' if s == 'timing_order' else
                                   'bootstrap' if s in ('primary','finalrisk','DID','pilotSD')
                                   else 'trajectories' for s in STREAMS},
                word_order=['master_seed','namespace','run_id','replication_id','stage',
                            'suite_id','stratum_id','data_repetition_id','repetition_id',
                            'mass_slot','stream_id'], mass_slot=0)


def trajectory_population_manifest() -> JsonObject:
    strata = []
    for n in (2, 8):
        for target in ('spectral_k1', 'spectral_k10', 'nonnormal_a025', 'nonnormal_a1'):
            for condition in (1., 10.):
                for noise in (0., .01):
                    strata.append(dict(stratum_id=len(strata), n=n, target_level=target,
                                       covariance_condition=condition, noise_level=noise, weight=1/32))
    return dict(schema_version=1, name='trajectory_population_v1', generator_version=1,
                seed_derivation_version=1, independent_unit='suite_id',
                master_seed=MASTER_SEED, strata=strata, base_case_count=32,
                data_repetitions=1, batch_size_multiplier=4, initial_product='identity',
                orientation='SO(n)', spectrum='logspace_geometric_mean_one',
                noise_policy='coordinate_sd=noise_level*sqrt(trace(T@covariance@T.T)/n)',
                draw_order=['target_orientations','covariance_orientation','X','noise'],
                rejection_policy='count mathematically invalid Gaussian/QR draws only; retain numerical failures')


def trajectory_rng(seed_spec: JsonObject, *, stream: str = 'task',
                   repetition_id: int = 0) -> tuple[np.random.Generator, list[int]]:
    """Exact eleven integer words; no method/twin/order-dependent data seed."""
    if not isinstance(seed_spec, dict) or set(seed_spec) != SEED_FIELDS:
        raise ValueError('seed_spec requires exactly the trajectory identity fields')
    for key in SEED_FIELDS - {'stage'}:
        _seed_word(seed_spec[key], key)
    if (not isinstance(seed_spec['stage'],str) or seed_spec['stage'] not in STAGES
            or not isinstance(stream,str) or stream not in STREAMS):
        raise ValueError('unknown trajectory stage or stream')
    if seed_spec['stratum_id'] >= 32 or seed_spec['data_repetition_id'] != 0:
        raise ValueError('trajectory population has 32 strata and one data repetition')
    _seed_word(repetition_id, 'repetition_id')
    if stream in ('task', 'batch_order') and repetition_id != 0:
        raise ValueError('fixed task/full-batch streams use repetition zero')
    namespace = trajectory_seed_manifest()['stream_namespaces'][stream]
    words = [MASTER_SEED, SEED_NAMESPACE[namespace], seed_spec['run_id'],
             seed_spec['replication_id'], STAGES[seed_spec['stage']], seed_spec['suite_id'],
             seed_spec['stratum_id'], 0, repetition_id, 0, STREAMS[stream]]
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(words))), words


@dataclass(frozen=True, eq=False)
class BatchView:
    """The complete data object permitted at the learner boundary."""
    X: Array
    Y: Array

    def __post_init__(self) -> None:
        X, Y = _copy_array(self.X, 'X'), _copy_array(self.Y, 'Y')
        if X.ndim != 2 or 0 in X.shape or X.shape != Y.shape:
            raise ValueError('X and Y require matching nonempty (n,b) shapes')
        object.__setattr__(self, 'X', X)
        object.__setattr__(self, 'Y', Y)


@dataclass(frozen=True, eq=False)
class RegressionTask:
    """Evaluator-owned evidence; never pass this record to a learner adapter."""
    X: Array
    Y: Array
    T: Array
    covariance: Array
    noise_std: float

    def __post_init__(self) -> None:
        batch = BatchView(self.X, self.Y)
        n, b = batch.X.shape
        if b != 4*n:
            raise ValueError('admitted regression tasks require b=4*n')
        T = _matrix(self.T, 'T', (n,n), invertible=True)
        covariance = _matrix(self.covariance, 'covariance', (n,n))
        if not np.allclose(covariance, covariance.T, rtol=0, atol=32*np.finfo(float).eps*max(1.,np.linalg.norm(covariance))):
            raise ValueError('covariance must be symmetric')
        try:
            np.linalg.cholesky(covariance)
        except np.linalg.LinAlgError as error:
            raise ValueError('covariance must be positive definite') from error
        if type(self.noise_std) not in (int,float) or not math.isfinite(self.noise_std) or self.noise_std < 0:
            raise ValueError('noise_std must be finite and nonnegative')
        for name, value in [('X',batch.X),('Y',batch.Y),('T',T),('covariance',covariance),
                            ('noise_std',float(self.noise_std))]:
            object.__setattr__(self, name, value)

    def batch_view(self) -> BatchView:
        return BatchView(self.X, self.Y)


@dataclass(frozen=True, eq=False, init=False)
class RegressionCase:
    task: RegressionTask
    _descriptor: JsonObject

    def __init__(self, task: RegressionTask, descriptor: JsonObject):
        if not isinstance(task, RegressionTask):
            raise ValueError('case requires evaluator task evidence')
        expected = SEED_FIELDS | {'schema_version','case_id','stratum','seed_material',
                                 'orientations','rng_state_before','rng_state_after','redraw_counts'}
        if not isinstance(descriptor, dict) or set(descriptor) != expected:
            raise ValueError('case requires complete trajectory descriptor')
        json.dumps(descriptor,allow_nan=False)
        seed = {k: descriptor[k] for k in SEED_FIELDS}
        _, words = trajectory_rng(seed)
        sid = seed['stratum_id']; stratum = trajectory_population_manifest()['strata'][sid]
        material=descriptor['seed_material']
        if not isinstance(material,list) or len(material) != 11:
            raise ValueError('descriptor requires eleven integer seed words')
        for word in material: _seed_word(word,'seed_material')
        if (type(descriptor['schema_version']) is not int or descriptor['schema_version'] != 1
                or material != words
                or json.dumps(descriptor['stratum'],sort_keys=True) != json.dumps(stratum,sort_keys=True)
                or descriptor['case_id'] != f'tr-s{sid:03d}-d0' or task.X.shape[0] != stratum['n']):
            raise ValueError('case descriptor differs from frozen identity')
        redraws=descriptor['redraw_counts']
        if not isinstance(redraws,dict) or set(redraws) != {'gaussian','qr'}:
            raise ValueError('descriptor requires Gaussian/QR redraw counts')
        for count in redraws.values(): _seed_word(count,'redraw count')
        initial=np.random.PCG64(np.random.SeedSequence(words)).state
        for name in ('rng_state_before','rng_state_after'):
            _validate_rng_state(descriptor[name])
            if descriptor[name]['state']['inc'] != initial['state']['inc']:
                raise ValueError('descriptor RNG increment differs from seeded stream')
        if descriptor['rng_state_before'] != initial:
            raise ValueError('descriptor initial RNG state differs from seeded stream')
        orientations=descriptor['orientations']; n=stratum['n']
        spectral=stratum['target_level'].startswith('spectral')
        keys={'U','V','Q'} if spectral else {'target_basis','Q'}
        if not isinstance(orientations,dict) or set(orientations) != keys:
            raise ValueError('descriptor requires the declared target/covariance orientations')
        matrices={k:_matrix(v,k,(n,n)) for k,v in orientations.items()}
        for matrix in matrices.values():
            if np.linalg.det(matrix) <= 0 or not np.allclose(matrix.T@matrix,np.eye(n),rtol=1e-11,atol=1e-13):
                raise ValueError('orientations must belong to SO(n)')
        if spectral:
            kappa=1. if stratum['target_level']=='spectral_k1' else 10.
            target=(matrices['U']*_spectrum(n,kappa))@matrices['V'].T
        else:
            basis=matrices['target_basis']
            a=.25 if stratum['target_level']=='nonnormal_a025' else 1.
            target=np.eye(n)-a*np.outer(basis[:,0],basis[:,1])
        covariance=(matrices['Q']*_spectrum(n,stratum['covariance_condition']))@matrices['Q'].T
        noise=stratum['noise_level']*np.sqrt(np.trace(target@covariance@target.T)/n)
        if (not np.allclose(task.T,target,rtol=1e-11,atol=1e-13)
                or not np.allclose(task.covariance,covariance,rtol=1e-11,atol=1e-13)
                or not math.isclose(task.noise_std,noise,rel_tol=1e-11,abs_tol=0.)):
            raise ValueError('task evidence differs from its prescribed population')
        object.__setattr__(self, 'task', task)
        object.__setattr__(self, '_descriptor', copy.deepcopy(descriptor))

    @property
    def descriptor(self) -> JsonObject:
        return copy.deepcopy(self._descriptor)


def _validate_rng_state(state):
    if (not isinstance(state,dict) or set(state) != {'bit_generator','state','has_uint32','uinteger'}
            or state['bit_generator'] != 'PCG64' or not isinstance(state['state'],dict)
            or set(state['state']) != {'state','inc'}):
        raise ValueError('descriptor requires exact JSON PCG64 state')
    for key in ('state','inc'):
        value=state['state'][key]
        if type(value) is not int or not 0 <= value < 2**128:
            raise ValueError('PCG64 state words must be uint128 integers')
    if state['state']['inc'] % 2 != 1:
        raise ValueError('PCG64 increment must be odd')
    _seed_word(state['uinteger'],'PCG64 uinteger')
    if type(state['has_uint32']) is not int or state['has_uint32'] not in (0,1):
        raise ValueError('PCG64 has_uint32 must be zero or one')


def _so(rng, n, redraws) -> Array:
    while True:
        z = rng.normal(size=(n,n))
        if not np.all(np.isfinite(z)):
            redraws['gaussian'] += 1
            continue
        q, r = np.linalg.qr(z)
        if np.any(np.diag(r) == 0):
            redraws['qr'] += 1
            continue
        q = q*np.where(np.diag(r) < 0, -1., 1.)
        if np.linalg.det(q) < 0:
            q[:, -1] *= -1
        return q


def _spectrum(n, condition):
    return np.exp(np.linspace(-math.log(condition)/2, math.log(condition)/2, n))


def _draw(config, seed_spec) -> RegressionCase:
    # Import locally to keep manifests/data types independent of runtime config.
    from .trajectory_config import validate_trajectory_config
    config = validate_trajectory_config(config)
    for key in ('run_id','replication_id','stage'):
        if config[key] != seed_spec[key]:
            raise ValueError(f'seed/config {key} mismatch')
    if config['schema_version']==2 and config['stage']=='pilot':
        from .trajectory_planning import _pilot_membership
        _pilot_membership(config,seed_spec['suite_id'])
    elif seed_spec['suite_id'] not in config['suite_ids']:
        raise ValueError('seed identity is outside the admitted task set')
    if seed_spec['stratum_id'] not in config['stratum_ids']:
        raise ValueError('seed identity is outside the admitted task set')
    rng, words = trajectory_rng(seed_spec)
    stratum = trajectory_population_manifest()['strata'][seed_spec['stratum_id']]
    n = stratum['n']; redraws = {'gaussian': 0, 'qr': 0}
    before = copy.deepcopy(rng.bit_generator.state)
    target = stratum['target_level']
    if target.startswith('spectral'):
        U, V = _so(rng,n,redraws), _so(rng,n,redraws)
        T = (U*_spectrum(n, 1. if target == 'spectral_k1' else 10.))@V.T
        orientations = {'U':U.tolist(),'V':V.tolist()}
    else:
        basis = _so(rng,n,redraws)
        T = np.eye(n)-(.25 if target == 'nonnormal_a025' else 1.)*np.outer(basis[:,0],basis[:,1])
        orientations = {'target_basis':basis.tolist()}
    Q = _so(rng,n,redraws); orientations['Q'] = Q.tolist()
    eigenvalues = _spectrum(n, stratum['covariance_condition'])
    covariance = (Q*eigenvalues)@Q.T
    X = (Q*np.sqrt(eigenvalues))@rng.normal(size=(n,4*n))
    noise_std = float(stratum['noise_level']*np.sqrt(np.trace(T@covariance@T.T)/n))
    Y = T@X+noise_std*rng.normal(size=(n,4*n))
    task = RegressionTask(X,Y,T,covariance,noise_std)
    descriptor = dict(schema_version=1, **copy.deepcopy(seed_spec),
                      case_id=f"tr-s{seed_spec['stratum_id']:03d}-d0", stratum=stratum,
                      seed_material=words, orientations=orientations, redraw_counts=redraws,
                      rng_state_before=before, rng_state_after=copy.deepcopy(rng.bit_generator.state))
    return RegressionCase(task, descriptor)


def generate_regression_case(config: JsonObject, seed_spec: JsonObject) -> RegressionCase:
    return _draw(config, seed_spec)


def generate_regression_task(config: JsonObject, seed_spec: JsonObject) -> RegressionTask:
    return _draw(config, seed_spec).task


def _training(W, X, Y):
    batch = BatchView(X,Y)
    W = _matrix(W, 'W', (batch.X.shape[0],batch.X.shape[0]))
    return W, batch.X, batch.Y


def _finite_scalar(value, name):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f'{name} is outside finite float64 range')
    return value


def regression_loss(W: Array, X: Array, Y: Array) -> float:
    W, X, Y = _training(W,X,Y)
    residual = W@X-Y
    return _finite_scalar(np.sum(residual*residual)/(2*X.shape[1]), 'loss')


def regression_loss_grad(W: Array, X: Array, Y: Array) -> tuple[float, Array]:
    W, X, Y = _training(W,X,Y)
    residual = W@X-Y
    return (_finite_scalar(np.sum(residual*residual)/(2*X.shape[1]), 'loss'),
            _copy_array(residual@X.T/X.shape[1], 'gradient'))


def population_excess_risk(W: Array, task: RegressionTask) -> float:
    W = _matrix(W, 'W', task.T.shape)
    # Whiten directly: never subtract two risks containing the noise floor.
    whitened = (W-task.T)@np.linalg.cholesky(task.covariance)
    return _finite_scalar(.5*np.sum(whitened*whitened), 'excess risk')


def population_risk(W: Array, task: RegressionTask) -> float:
    return _finite_scalar(population_excess_risk(W,task)+task.T.shape[0]*task.noise_std**2/2, 'risk')


def target_signal(task: RegressionTask) -> float:
    whitened = task.T@np.linalg.cholesky(task.covariance)
    value = _finite_scalar(.5*np.sum(whitened*whitened), 'target signal')
    if value <= 0:
        raise ValueError('target signal must be strictly positive')
    return value
