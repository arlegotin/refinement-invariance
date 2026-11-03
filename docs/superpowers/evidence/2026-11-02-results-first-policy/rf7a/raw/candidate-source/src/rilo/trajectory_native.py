"""Native dense training transactions, without evaluator access or field rules.

Only completed outer updates commit scientific state. Every performed call is
charged in diagnostics, including work discarded by an exhausted Wolfe search.
"""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from time import perf_counter_ns
import warnings

import numpy as np
from scipy.linalg import lstsq
from scipy.optimize import line_search
from scipy.optimize._linesearch import LineSearchWarning

from .circuits import Array, JsonObject, _copy_array, _matrix
from .trajectory_config import default_config
from .trajectory_steps import TrainingPoint, batch_hash, _finite_json, _policy, _eta
from .trajectory_tasks import BatchView, regression_loss, regression_loss_grad

_METHODS = {m['method_id']: m for m in default_config(Path('.'), 'development')['method_configs']
            if m['method_id'] in ('dense_adam', 'dense_lbfgs')}


def _method(method):
    if (not isinstance(method, dict) or not isinstance(method.get('method_id'), str)
            or method['method_id'] not in _METHODS):
        raise ValueError('native method must be dense_adam or dense_lbfgs')
    template = _METHODS[method['method_id']]
    if set(method) != set(template):
        raise ValueError('native method fields differ from the trajectory schema')
    for key, expected in template.items():
        if key == 'rate':
            _eta(method[key])
        elif key in ('beta1', 'beta2'):
            allowed = (0., .9) if key == 'beta1' else (.99, .999)
            if type(method[key]) not in (int, float) or method[key] not in allowed:
                raise ValueError('unsupported Adam moment profile')
        elif type(method[key]) is not type(expected) or method[key] != expected:
            raise ValueError(f'native method {key} differs from fixed configuration')
    return hashlib.sha256(json.dumps(_finite_json(method), sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def _integer(value, name, maximum=None):
    if type(value) is not int or value < 0 or (maximum is not None and value > maximum):
        raise ValueError(f'{name} must be a nonnegative integer within its bound')
    return value


def _scalar(value, name):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f'{name} must be finite and nonnegative')
    return float(value)


def _dot(A, B):
    with np.errstate(over='raise', invalid='raise', divide='raise'):
        value = float(np.vdot(A, B))
    if not math.isfinite(value):
        raise ValueError('nonfinite native inner product')
    return value


def _norm(A):
    value = float(np.linalg.norm(A))
    if not math.isfinite(value):
        raise ValueError('nonfinite native norm')
    return value


def _histories(history_s, history_y, shape):
    if len(history_s) != len(history_y) or len(history_s) > 10:
        raise ValueError('L-BFGS requires matched history with at most ten pairs')
    ss = tuple(_matrix(s, 'history s', shape) for s in history_s)
    ys = tuple(_matrix(y, 'history y', shape) for y in history_y)
    for s, y in zip(ss, ys):
        if _dot(s, y) <= 1e-12*_norm(s)*_norm(y):
            raise ValueError('stored curvature pair does not satisfy the admission policy')
        if _dot(y, y) <= 0:
            raise ValueError('stored curvature pair has zero scale')
    return ss, ys


@dataclass(frozen=True, eq=False)
class NativeState:
    """Owned scientific arrays; method_hash binds the exact fixed configuration.

    Histories are oldest first. point is a previously charged ordinary gradient
    at W, retained by accepted Wolfe updates; Adam normally has no next-point
    cache. Costs and interrupted trial work never enter this record.
    """
    W: Array
    method_id: str
    method_hash: str
    accepted_updates: int = 0
    initial_gradient_norm: float | None = None
    first_moment: Array | None = None
    second_moment: Array | None = None
    history_s: tuple[Array, ...] = ()
    history_y: tuple[Array, ...] = ()
    point: TrainingPoint | None = None
    schema_version: int = 1

    def __post_init__(self):
        W = _matrix(self.W, 'native W')
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError('unsupported native state version')
        if not isinstance(self.method_id, str) or self.method_id not in _METHODS:
            raise ValueError('unknown native state method')
        if (not isinstance(self.method_hash, str) or len(self.method_hash) != 64
                or any(c not in '0123456789abcdef' for c in self.method_hash)):
            raise ValueError('native state requires a canonical method hash')
        _integer(self.accepted_updates, 'accepted_updates')
        if self.initial_gradient_norm is not None:
            _scalar(self.initial_gradient_norm, 'initial_gradient_norm')
        elif self.accepted_updates:
            raise ValueError('accepted native state must retain its initial gradient scale')
        ss, ys = _histories(self.history_s, self.history_y, W.shape)
        if len(ss) > self.accepted_updates:
            raise ValueError('native history cannot exceed completed updates')
        if self.method_id == 'dense_adam':
            if self.first_moment is None or self.second_moment is None or ss:
                raise ValueError('Adam requires moments and no L-BFGS history')
            m = _matrix(self.first_moment, 'first moment', W.shape)
            v = _matrix(self.second_moment, 'second moment', W.shape)
            if np.any(v < 0):
                raise ValueError('Adam second moment must be nonnegative')
        else:
            if self.first_moment is not None or self.second_moment is not None:
                raise ValueError('L-BFGS state cannot carry Adam moments')
            m = v = None
        point = self.point
        if point is not None:
            if not isinstance(point, TrainingPoint) or not np.array_equal(point.W, W):
                raise ValueError('native cached gradient must be bound exactly to W')
            point = TrainingPoint(point.W, point.loss, point.G, point.batch_hash)
        for name, value in (('W', W), ('first_moment', m), ('second_moment', v),
                            ('history_s', ss), ('history_y', ys), ('point', point)):
            object.__setattr__(self, name, value)


@dataclass(frozen=True, eq=False)
class NativeStepResult:
    W: Array
    state: NativeState
    diagnostics: JsonObject
    direction: Array | None = None

    def __post_init__(self):
        W = _matrix(self.W, 'native result W')
        if not isinstance(self.state, NativeState) or not np.array_equal(W, self.state.W):
            raise ValueError('native result and scientific state must have identical W')
        object.__setattr__(self, 'W', W)
        object.__setattr__(self, 'diagnostics', _finite_json(self.diagnostics))
        if self.direction is not None:
            object.__setattr__(self, 'direction', _matrix(self.direction, 'native direction', W.shape))


@dataclass(frozen=True, eq=False)
class LeastSquaresResult:
    W: Array
    metadata: JsonObject
    singular_values: Array | None = None

    def __post_init__(self):
        W = _matrix(self.W, 'least squares result')
        object.__setattr__(self, 'W', W)
        object.__setattr__(self, 'metadata', _finite_json(self.metadata))
        if self.singular_values is not None:
            values = _copy_array(self.singular_values, 'design singular values')
            if values.ndim != 1 or np.any(values < 0):
                raise ValueError('design singular values must be a nonnegative vector')
            object.__setattr__(self, 'singular_values', values)


def initial_native_state(W: Array, method: JsonObject, numerics: JsonObject) -> NativeState:
    """Create empty native history/moments without evaluating training data."""
    _policy(numerics); method_hash = _method(method)
    W = _matrix(W, 'initial native W')
    adam = method['method_id'] == 'dense_adam'
    return NativeState(W, method['method_id'], method_hash,
                       first_moment=np.zeros_like(W) if adam else None,
                       second_moment=np.zeros_like(W) if adam else None)


def lbfgs_direction(G: Array, history_s: tuple[Array, ...], history_y: tuple[Array, ...]) -> Array:
    """Standard two-loop recursion, scale 1 then latest sTy/yTy, no fallback."""
    G = _matrix(G, 'L-BFGS gradient')
    ss, ys = _histories(history_s, history_y, G.shape)
    q = G.copy(); alphas = []
    with np.errstate(over='raise', invalid='raise', divide='raise'):
        for s, y in reversed(tuple(zip(ss, ys))):
            alpha = _dot(s, q)/_dot(s, y)
            alphas.append(alpha); q -= alpha*y
        scale = 1. if not ss else _dot(ss[-1], ys[-1])/_dot(ys[-1], ys[-1])
        r = scale*q
        for s, y, alpha in zip(ss, ys, reversed(alphas)):
            r += s*(alpha-_dot(y, r)/_dot(s, y))
    return _matrix(-r, 'L-BFGS direction', G.shape)


def curvature_history(history_s: tuple[Array, ...], history_y: tuple[Array, ...],
                      s: Array, y: Array) -> tuple[tuple[Array, ...], tuple[Array, ...], bool]:
    """Admit a pair iff sTy > 1e-12 norm(s)norm(y); keep the latest ten."""
    s = _matrix(s, 'new curvature s'); y = _matrix(y, 'new curvature y', s.shape)
    ss, ys = _histories(history_s, history_y, s.shape)
    skipped = _dot(s, y) <= 1e-12*_norm(s)*_norm(y)
    return (ss, ys, True) if skipped else ((ss+(s,))[-10:], (ys+(y,))[-10:], False)


def _endpoint(W):
    values = np.linalg.svd(W, compute_uv=False)
    if not np.isfinite(values).all():
        raise ValueError('nonfinite native endpoint singular values')
    return dict(singular=bool(values[-1] == 0), sigma_min=float(values[-1]),
                sigma_max=float(values[0]), determinant_sign=int(np.linalg.slogdet(W)[0]))


class _BudgetExhausted(Exception):
    pass


def native_step(W: Array, batch: BatchView, method: JsonObject, state: NativeState,
                numerics: JsonObject, *, remaining_gradients: int) -> NativeStepResult:
    """One pure Adam/Wolfe transaction with a hard remaining-gradient cap.

    acceptance_gradient_evaluations is the local cumulative gradient cost when
    returned W became accepted. All earlier budgets retain the input W. Null
    means no new accepted model. Cached accepted Wolfe gradients cost zero on
    reuse; each actual combined loss/gradient callback costs one of each.
    """
    start = perf_counter_ns(); clocks = dict(gradient=0, objective_trial=0)
    _policy(numerics); method_hash = _method(method)
    _integer(remaining_gradients, 'remaining_gradients', 128)
    if type(batch) is not BatchView:
        raise ValueError('native learner requires only a BatchView')
    W = _matrix(W, 'native input W', (batch.X.shape[0], batch.X.shape[0]))
    if (not isinstance(state, NativeState) or state.method_id != method['method_id']
            or state.method_hash != method_hash or not np.array_equal(state.W, W)):
        raise ValueError('native state is not bound to these parameters and method')
    training_hash = batch_hash(batch)
    if state.point is not None and state.point.batch_hash != training_hash:
        raise ValueError('cached ordinary gradient is bound to a different batch')
    d = dict(schema_version=1, status=None, accepted=False, alpha=None, trial_count=0,
             rejected_trials=0, gradient_evaluations=0, combined_evaluations=0,
             objective_only_evaluations=0, objective_evaluations=0,
             acceptance_gradient_evaluations=None, current_gradient_reused=state.point is not None,
             gradient_calls=[], trials=[], loss_before=None, loss_after=None,
             gradient_norm=None, initial_gradient_norm=state.initial_gradient_norm,
             convergence_tolerance=None, directional_derivative=None,
             curvature_skipped=None, history_length=len(state.history_s), endpoint=None,
             line_search_warnings=[])
    direction = None

    def finish(status, committed=state, *, accepted=False):
        d['status'] = status; d['accepted'] = accepted
        d['acceptance_gradient_evaluations'] = d['gradient_evaluations'] if accepted else None
        d['rejected_trials'] = max(0, d['trial_count']-int(accepted))
        result = NativeStepResult(committed.W, committed, d, direction)
        total = perf_counter_ns()-start
        result.diagnostics['timing_ns'] = dict(clocks, context=total-sum(clocks.values()), total=total)
        return result

    def gradient(A, kind):
        if d['gradient_evaluations'] >= remaining_gradients:
            raise _BudgetExhausted
        d['gradient_evaluations'] += 1; d['combined_evaluations'] += 1
        d['objective_evaluations'] += 1
        event = dict(gradient_evaluations=d['gradient_evaluations'], kind=kind, loss=None)
        d['gradient_calls'].append(event)
        began = perf_counter_ns()
        try:
            with np.errstate(over='raise', invalid='raise', divide='raise'):
                loss, G = regression_loss_grad(A, batch.X, batch.Y)
            point = TrainingPoint(A, loss, G, training_hash)
            event['loss'] = point.loss
            return point
        finally:
            clocks['gradient'] += perf_counter_ns()-began

    def objective(A):
        d['objective_only_evaluations'] += 1; d['objective_evaluations'] += 1
        event = dict(objective_only_evaluations=d['objective_only_evaluations'],
                     gradient_evaluations=d['gradient_evaluations'], loss=None)
        d['trials'].append(event)
        began = perf_counter_ns()
        try:
            with np.errstate(over='raise', invalid='raise', divide='raise'):
                loss = regression_loss(A, batch.X, batch.Y)
            event['loss'] = loss
            return loss
        finally:
            clocks['objective_trial'] += perf_counter_ns()-began

    try:
        # Zero remaining work cannot create a new accepted update, even if a
        # cached gradient is available. It can still certify cached convergence.
        point = state.point if state.point is not None else gradient(W, 'current')
        norm = _norm(point.G)
        initial = norm if state.initial_gradient_norm is None else state.initial_gradient_norm
        tolerance = numerics['convergence']['relative_gradient_tolerance']*max(1., initial)
        d.update(loss_before=point.loss, loss_after=point.loss, gradient_norm=norm,
                 initial_gradient_norm=initial, convergence_tolerance=tolerance)
        if norm <= tolerance:
            return finish('converged')
        if remaining_gradients == 0:
            return finish('budget_exhausted')
        if state.method_id == 'dense_adam':
            d['trial_count'] = 1
            t = state.accepted_updates+1; b1 = method['beta1']; b2 = method['beta2']
            with np.errstate(over='raise', invalid='raise', divide='raise'):
                m = b1*state.first_moment+(1-b1)*point.G
                v = b2*state.second_moment+(1-b2)*point.G*point.G
                update = (m/(1-b1**t))/(np.sqrt(v/(1-b2**t))+method['epsilon'])
                candidate = _matrix(W-method['rate']*update, 'Adam proposal')
            if np.array_equal(candidate, W):
                return finish('numerical_plateau')
            loss = objective(candidate)
            committed = NativeState(candidate, state.method_id, state.method_hash, t, initial, m, v)
            d.update(loss_after=loss, endpoint=_endpoint(candidate))
            return finish('accepted', committed, accepted=True)

        direction = lbfgs_direction(point.G, state.history_s, state.history_y)
        slope = _dot(point.G, direction); d['directional_derivative'] = slope
        if slope >= 0:
            return finish('non_descent_direction')
        last_point = None

        def f(x):
            d['trial_count'] += 1
            return objective(x.reshape(W.shape))

        def g(x):
            nonlocal last_point
            last_point = gradient(x.reshape(W.shape), 'trial')
            return last_point.G.ravel()

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always', LineSearchWarning)
            alpha, _, _, loss, _, accepted_gradient = line_search(
                f, g, W.ravel(), direction.ravel(), gfk=point.G.ravel(), old_fval=point.loss,
                c1=method['wolfe_c1'], c2=method['wolfe_c2'], amax=method['alpha_max'],
                maxiter=method['max_search_iterations'])
        d['line_search_warnings'] = [str(w.message) for w in caught]
        if alpha is None or accepted_gradient is None:
            return finish('wolfe_failure')
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            candidate = _matrix(W+alpha*direction, 'L-BFGS proposal')
        if last_point is None or not np.array_equal(last_point.W, candidate):
            raise ValueError('Wolfe primitive returned no matching already charged gradient')
        # Verify the primitive's actual accepted endpoint; no tolerance, repair,
        # damping or alternate search can promote a non-Wolfe trial.
        new_slope = _dot(last_point.G, direction)
        if (last_point.loss > point.loss+method['wolfe_c1']*alpha*slope
                or abs(new_slope) > method['wolfe_c2']*abs(slope)):
            return finish('wolfe_failure')
        ss, ys, skipped = curvature_history(state.history_s, state.history_y,
                                             candidate-W, last_point.G-point.G)
        committed = NativeState(candidate, state.method_id, state.method_hash,
                                state.accepted_updates+1, initial,
                                history_s=ss, history_y=ys, point=last_point)
        d.update(alpha=float(alpha), loss_after=last_point.loss, curvature_skipped=skipped,
                 history_length=len(ss), endpoint=_endpoint(candidate))
        return finish('accepted', committed, accepted=True)
    except _BudgetExhausted:
        return finish('budget_exhausted')
    except (ValueError, FloatingPointError, np.linalg.LinAlgError, OverflowError) as error:
        d['message'] = str(error)
        return finish('numerical_unresolved')


def least_squares(batch: BatchView, driver: str) -> LeastSquaresResult:
    """One-shot QR/SVD solve on X.T/Y.T at cond=1e-12, never normal equations."""
    start = perf_counter_ns()
    if type(batch) is not BatchView or driver not in ('gelsy', 'gelsd'):
        raise ValueError('direct learner requires only BatchView and gelsy/gelsd driver')
    with np.errstate(over='raise', invalid='raise', divide='raise'):
        solution, _, rank, values = lstsq(batch.X.T, batch.Y.T, cond=1e-12,
                                        lapack_driver=driver, check_finite=True)
        W = _matrix(solution.T, 'least squares W')
        began = perf_counter_ns()
        loss = regression_loss(W, batch.X, batch.Y)
        objective_time = perf_counter_ns()-began
    result = LeastSquaresResult(W, dict(schema_version=1, driver=driver, cond=1e-12,
                                rank=int(rank), loss=loss, gradient_evaluations=0,
                                combined_evaluations=0, objective_only_evaluations=1,
                                objective_evaluations=1, endpoint=_endpoint(W)), values)
    total = perf_counter_ns()-start
    result.metadata['timing_ns'] = dict(gradient=0, objective_trial=objective_time,
                                      context=total-objective_time, total=total)
    return result


def pack_native_state(state: NativeState) -> tuple[JsonObject, Array]:
    """Finite JSON plus one owned read-only C-order native-float64 vector.

    Array order is W, [Adam m,v], oldest-first interleaved s,y, [cached G].
    Task4 composes this codec with its driver/factor/RNG codecs.
    """
    if not isinstance(state, NativeState):
        raise ValueError('pack requires a NativeState')
    arrays = [state.W]
    if state.first_moment is not None:
        arrays.extend((state.first_moment, state.second_moment))
    for s, y in zip(state.history_s, state.history_y):
        arrays.extend((s, y))
    if state.point is not None:
        arrays.append(state.point.G)
    metadata = dict(schema_version=1, kind='native_state_v1', dtype='float64',
                    dimension=state.W.shape[0], method_id=state.method_id,
                    method_hash=state.method_hash, accepted_updates=state.accepted_updates,
                    initial_gradient_norm=state.initial_gradient_norm,
                    has_moments=state.first_moment is not None, history_length=len(state.history_s),
                    cached_point=None if state.point is None else
                    dict(loss=state.point.loss, batch_hash=state.point.batch_hash))
    return _finite_json(metadata), _copy_array(np.concatenate([A.ravel() for A in arrays]), 'packed native state')


def restore_native_state(metadata: JsonObject, arrays: Array) -> NativeState:
    """Strict version/dtype/shape/finite codec; scientific arrays never use JSON."""
    metadata = _finite_json(metadata)
    keys = {'schema_version', 'kind', 'dtype', 'dimension', 'method_id', 'method_hash',
            'accepted_updates', 'initial_gradient_norm', 'has_moments', 'history_length', 'cached_point'}
    if (not isinstance(metadata, dict) or set(metadata) != keys
            or type(metadata['schema_version']) is not int or metadata['schema_version'] != 1
            or metadata['kind'] != 'native_state_v1' or metadata['dtype'] != 'float64'
            or type(metadata['has_moments']) is not bool):
        raise ValueError('invalid native state codec metadata')
    n = _integer(metadata['dimension'], 'dimension')
    if n == 0:
        raise ValueError('native state dimension must be positive')
    h = _integer(metadata['history_length'], 'history_length', 10)
    cached = metadata['cached_point']
    if cached is not None and (not isinstance(cached, dict) or set(cached) != {'loss', 'batch_hash'}):
        raise ValueError('invalid cached TrainingPoint metadata')
    count = 1+2*metadata['has_moments']+2*h+int(cached is not None)
    if (not isinstance(arrays, np.ndarray) or arrays.dtype != np.dtype('float64')
            or arrays.shape != (count*n*n,) or not arrays.flags.c_contiguous
            or not np.isfinite(arrays).all()):
        raise ValueError('packed native arrays require exact finite C-order float64 shape')
    matrices = iter(arrays.reshape(count, n, n))
    W = next(matrices)
    m, v = (next(matrices), next(matrices)) if metadata['has_moments'] else (None, None)
    ss, ys = [], []
    for _ in range(h):
        ss.append(next(matrices)); ys.append(next(matrices))
    point = None if cached is None else TrainingPoint(W, cached['loss'], next(matrices), cached['batch_hash'])
    return NativeState(W, metadata['method_id'], metadata['method_hash'], metadata['accepted_updates'],
                       metadata['initial_gradient_norm'], m, v, tuple(ss), tuple(ys), point)
