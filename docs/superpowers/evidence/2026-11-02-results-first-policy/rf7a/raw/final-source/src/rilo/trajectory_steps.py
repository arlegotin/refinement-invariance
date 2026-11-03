"""Pure transactions for paired-training fields and finite controls.

Directions are unweighted and positive; additive proposals apply -eta*m once.
Every Armijo trial uses one immutable old snapshot. Only accepted transactions
advance state; expected scientific failures are retained in diagnostics.
"""
import copy
from dataclasses import dataclass
import hashlib
import json
import math
from numbers import Real
from pathlib import Path
from time import perf_counter_ns

import numpy as np
from scipy.linalg import expm

from .circuits import (Array, Circuit, CircuitSnapshot, JsonObject, _matrix,
                       _product, represented_velocity, snapshot)
from .context import _check_snapshot, _solve, directions as context_directions
from .rules import MethodConfig, direction, rule_metadata, trace_K
from .trajectory_config import LOCAL_IDS, default_config
from .trajectory_tasks import BatchView, regression_loss_grad, regression_loss

_DEFAULT = default_config(Path('.'), 'development')
_NUMERICS = _DEFAULT['numerics']
_METHODS = {m['method_id']: m for m in _DEFAULT['method_configs']}
_FIELD_IDS = set(LOCAL_IDS) | {'dense_flow', 'one_metric_factor', 'anchor',
                              'collapse', 'trace_exponential'}
_EPS = np.finfo(np.float64).eps


class NumericalTrialRejection(ValueError):
    """An invalid numerical proposal, with finite JSON failure evidence."""
    def __init__(self, reason: str, message: str):
        super().__init__(message)
        self.reason = reason


@dataclass(frozen=True, eq=False)
class TrainingPoint:
    """An owned ordinary gradient and loss, bound to W and training-batch bytes."""
    W: Array
    loss: float
    G: Array
    batch_hash: str

    def __post_init__(self):
        W = _matrix(self.W, 'training W')
        G = _matrix(self.G, 'training G', W.shape)
        if (isinstance(self.loss, bool) or not isinstance(self.loss, Real)
                or not math.isfinite(self.loss) or self.loss < 0):
            raise ValueError('training loss must be finite and nonnegative')
        if not isinstance(self.batch_hash, str) or not self.batch_hash:
            raise ValueError('training point requires a batch hash')
        object.__setattr__(self, 'W', W)
        object.__setattr__(self, 'G', G)
        object.__setattr__(self, 'loss', float(self.loss))


@dataclass(frozen=True, eq=False)
class StepResult:
    circuit: Circuit
    state: JsonObject
    diagnostics: JsonObject


@dataclass(frozen=True, eq=False)
class DenseStepResult:
    W: Array
    state: JsonObject
    diagnostics: JsonObject

    def __post_init__(self):
        object.__setattr__(self, 'W', _matrix(self.W, 'dense result'))


def _batch(batch):
    if type(batch) is not BatchView:
        raise ValueError('learner requires only a BatchView')
    return batch


def batch_hash(batch: BatchView) -> str:
    """Hash versioned dimensions and C-order little-endian float64 X/Y bytes."""
    _batch(batch)
    h = hashlib.sha256(b'trajectory_batch_v1\0')
    h.update(json.dumps(list(batch.X.shape), separators=(',', ':')).encode('ascii'))
    for A in (batch.X, batch.Y):
        h.update(np.asarray(A, dtype='<f8').tobytes(order='C'))
    return h.hexdigest()


def training_point(W: Array, batch: BatchView) -> TrainingPoint:
    """Perform exactly one training loss and one ordinary global gradient call."""
    _batch(batch)
    W = _matrix(W, 'W', (batch.X.shape[0], batch.X.shape[0]))
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            loss, G = regression_loss_grad(W, batch.X, batch.Y)
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        raise NumericalTrialRejection('training_point', str(error)) from error
    return TrainingPoint(W, loss, G, batch_hash(batch))


def _finite_json(value):
    # Roundtrip also rejects numpy arrays and isolates caller-owned nested data.
    try:
        return json.loads(json.dumps(value, allow_nan=False))
    except (ValueError, TypeError, OverflowError) as error:
        raise ValueError('state and diagnostics require finite JSON') from error


def _policy(numerics):
    if json.dumps(_finite_json(numerics), sort_keys=True) != json.dumps(_NUMERICS, sort_keys=True):
        raise ValueError('numerics must match the fixed trajectory policy')


def _state(state, numerics):
    result = _finite_json(state)
    if (not isinstance(result, dict)
            or not {'schema_version', 'accepted_updates', 'numerics'} <= set(result)
            or type(result['schema_version']) is not int or result['schema_version'] != 1
            or type(result['accepted_updates']) is not int or result['accepted_updates'] < 0
            or json.dumps(result['numerics'], sort_keys=True) != json.dumps(numerics, sort_keys=True)):
        raise ValueError('state requires schema_version, accepted_updates and matching numerics')
    initial = result.get('initial_gradient_norm')
    if 'initial_gradient_norm' in result and (type(initial) not in (int, float) or not math.isfinite(initial) or initial < 0):
        raise ValueError('initial_gradient_norm must be finite and nonnegative')
    if result['accepted_updates'] and initial is None:
        raise ValueError('accepted state must retain initial_gradient_norm')
    return result


def _eta(value):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real) or not math.isfinite(value) or value <= 0:
        raise ValueError('eta must be finite and positive')
    return float(value)


def _method(method, allowed):
    if not isinstance(method, dict) or method.get('method_id') not in allowed:
        raise ValueError('method is not supported by this adapter')
    mid = method['method_id']; template = _METHODS[mid]
    if set(method) != set(template):
        raise ValueError('method fields do not match trajectory schema')
    for key, expected in template.items():
        if key == 'rate':
            _eta(method[key])
        elif type(method[key]) is not type(expected) or method[key] != expected:
            raise ValueError(f'method {key} differs from the fixed trajectory configuration')
    return mid


def _local(method):
    return MethodConfig.from_json({k: method[k] for k in
                                  ('schema_version', 'method_id', 'family', 'weights', 'normalized')})


def _snapshot(circuit, snap):
    _check_snapshot(circuit, snap)
    # A total product does not identify its factorization. Rebuild only algebraic
    # caches at the supplied old G; this never evaluates a training gradient.
    expected = snapshot(circuit, snap.global_grad)
    actual_arrays = (snap.W, *snap.prefix, *snap.suffix, *snap.local_grads)
    expected_arrays = (expected.W, *expected.prefix, *expected.suffix, *expected.local_grads)
    if any(not np.array_equal(actual, correct) for actual, correct in zip(actual_arrays, expected_arrays)):
        raise ValueError('snapshot caches are stale or inconsistent with this factorization')


def field_directions(circuit: Circuit, snap: CircuitSnapshot, method: JsonObject) -> tuple[list[Array], JsonObject]:
    """Positive factor fields plus access metadata; finite controls return [].

    Anchor/collapse have dense velocity -G and no simultaneous factor field.
    Their metadata labels that convention; callers must use that velocity.
    """
    mid = _method(method, _FIELD_IDS)
    _snapshot(circuit, snap)
    if mid in LOCAL_IDS:
        config = _local(method)
        return [direction(A, g, config) for A, g in zip(circuit.factors, snap.local_grads)], rule_metadata(config)
    if mid in ('dense_flow', 'one_metric_factor'):
        return context_directions(circuit, snap, mid)
    if mid == 'trace_exponential':
        config = MethodConfig('trace_exponential', 'trace', None, False)
        return [direction(A, g, config) for A, g in zip(circuit.factors, snap.local_grads)], rule_metadata(config)
    return [], dict(method_id=mid, direction_convention='dense_finite_control',
                    represented_velocity='-G', local_factor_field_unique=False,
                    information_access=['global_product', 'global_gradient'] +
                    (['factor', 'prefix_factors', 'suffix_factors'] if mid == 'anchor' else []))


def _velocity(circuit, snap, fields, mid):
    return -snap.global_grad if mid in ('anchor', 'collapse') else represented_velocity(circuit, snap, fields)


def _dense_endpoint(W):
    if not np.all(np.isfinite(W)):
        raise NumericalTrialRejection('nonfinite', 'nonfinite dense endpoint')
    sign, logabs = np.linalg.slogdet(W)
    singular = sign == 0
    return dict(product_determinant_sign=int(sign), singular=bool(singular),
                product_logabsdet=None if singular else float(logabs))


def _factor_endpoint(before, factors, masses, numerics, *, additive):
    floor = numerics['factor_endpoint']
    signs, minimums, ratios = [], [], []
    for A in factors:
        if not np.all(np.isfinite(A)):
            raise NumericalTrialRejection('factor_endpoint', 'nonfinite factor endpoint')
        sv = np.linalg.svd(A, compute_uv=False)
        minimum = float(sv[-1]); ratio = minimum/float(sv[0]) if sv[0] else 0.
        if minimum < floor['sigma_min'] or ratio < floor['relative_sigma_min']:
            raise NumericalTrialRejection('factor_endpoint', 'factor singular-value floor failed')
        minimums.append(minimum); ratios.append(ratio)
        signs.append(int(np.linalg.slogdet(A)[0]))
    updated = Circuit(factors, masses)
    W = _product(updated)
    d = _dense_endpoint(W)
    old_signs = [int(np.linalg.slogdet(A)[0]) for A in before.factors]
    d.update(factor_determinant_signs=signs, factor_sigma_min=minimums,
             factor_relative_sigma_min=ratios,
             factor_sign_jumps=([a != b for a, b in zip(old_signs, signs)]
                                if additive and len(old_signs) == len(signs) else None),
             product_sign_jump=(int(np.linalg.slogdet(_product(before))[0]) != d['product_determinant_sign'])
                                if additive else None,
             interpolating_segment_invertibility_certified=False)
    return updated, d


def _committed(state, initial):
    state = copy.deepcopy(state)
    state['accepted_updates'] += 1
    state['initial_gradient_norm'] = initial
    return state


def _initial_norm(state, G):
    if 'initial_gradient_norm' in state:
        return state['initial_gradient_norm']
    try:
        with np.errstate(over='raise', invalid='raise'):
            norm = float(np.linalg.norm(G))
        if not math.isfinite(norm):
            raise ValueError('nonfinite initial gradient norm')
        return norm
    except (ValueError, FloatingPointError) as error:
        raise NumericalTrialRejection('training_diagnostics', str(error)) from error


def propose(circuit: Circuit, snap: CircuitSnapshot, directions: list[Array], eta: float,
            state: JsonObject) -> StepResult:
    """Pure simultaneous A_i-eta*m_i*F_i; reject invalid endpoints explicitly.

    A successful proposal owns advanced state; the caller decides acceptance.
    No objective, gradient, RNG or caller-owned state is touched.
    """
    eta = _eta(eta)
    numerics = state.get('numerics') if isinstance(state, dict) else None
    _policy(numerics); state = _state(state, numerics); _snapshot(circuit, snap)
    if len(directions) != len(circuit.factors):
        raise ValueError('one direction is required per factor')
    fields = [_matrix(F, 'direction', snap.W.shape) for F in directions]
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            factors = [A-eta*m*F for A, m, F in zip(circuit.factors, circuit.masses, fields)]
            updated, endpoint = _factor_endpoint(circuit, factors, circuit.masses, numerics, additive=True)
    except NumericalTrialRejection:
        raise
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        raise NumericalTrialRejection('factor_endpoint', str(error)) from error
    initial = _initial_norm(state, snap.global_grad)
    return StepResult(updated, _committed(state, initial), dict(status='proposed', eta=eta, endpoint=endpoint))


def _point(W, batch, point, numerics, clocks):
    _batch(batch)
    if W.shape != (batch.X.shape[0], batch.X.shape[0]):
        raise ValueError('parameter dimension does not match batch')
    if point is None:
        start = perf_counter_ns()
        try:
            return training_point(W, batch), 1, 1, 0.
        finally:
            clocks['gradient'] += perf_counter_ns()-start
    if not isinstance(point, TrainingPoint) or point.batch_hash != batch_hash(batch) or point.W.shape != W.shape:
        raise ValueError('training point is not bound to this batch/parameter shape')
    residual = float(np.linalg.norm(W-point.W))/max(1., float(np.linalg.norm(W)), float(np.linalg.norm(point.W)))
    # A valid product-preserving rewrite can change floating product bits. The
    # ordinary pre-rewrite gradient is retained, within the admitted split error.
    if not math.isfinite(residual) or residual > numerics['rewrite']['max_scaled_product_error']:
        raise ValueError('training point W differs beyond the rewrite product policy')
    return point, 0, 0, residual


def _base_diagnostics(W, batch, state, numerics, point, clocks):
    point, gradients, objectives, residual = _point(W, batch, point, numerics, clocks)
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            Lx = float(np.linalg.eigvalsh(batch.X @ batch.X.T/batch.X.shape[1])[-1])
            norm = float(np.linalg.norm(point.G))
        if not math.isfinite(norm):
            raise ValueError('nonfinite training gradient norm')
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        raise NumericalTrialRejection('training_diagnostics', str(error)) from error
    if not math.isfinite(Lx) or Lx <= 0:
        raise ValueError('training batch must have positive finite Lx')
    initial = state.get('initial_gradient_norm', norm)
    tolerance = numerics['convergence']['relative_gradient_tolerance']*max(1., initial)
    d = dict(schema_version=1, status=None, accepted=False, eta=None, trial_count=0,
             rejected_trials=0, trials=[], gradient_evaluations=gradients,
             objective_evaluations=objectives, loss_before=point.loss, loss_after=point.loss,
             initial_gradient_norm=initial, gradient_norm=norm, convergence_tolerance=tolerance,
             Lx=Lx, eta_min=numerics['armijo']['eta_min_multiplier']/Lx,
             point_product_scaled_error=residual, directional_derivative=None, velocity=None)
    return point, d


def _initial_failure(error, state, point):
    return dict(schema_version=1, status='numerical_unresolved', accepted=False,
                message=str(error), termination_reason=error.reason, eta=None,
                trial_count=0, rejected_trials=0, trials=[],
                gradient_evaluations=int(point is None), objective_evaluations=int(point is None),
                loss_before=None if point is None else point.loss,
                loss_after=None if point is None else point.loss,
                initial_gradient_norm=state.get('initial_gradient_norm'), gradient_norm=None,
                convergence_tolerance=None, Lx=None, eta_min=None,
                point_product_scaled_error=None, directional_derivative=None, velocity=None)


def _timed(result, start, clocks):
    """Disjoint observational windows, excluding only this final attachment.

    Gradient covers the entire combined ordinary loss/gradient TrainingPoint
    construction (including its validation/copy/hash), and is zero for reuse.
    Objective_trial covers only calls to objective-only training loss. Context
    is the residual: policy/setup, Lx, snapshots, directions, proposals, endpoint
    checks and diagnostic/result construction. Do not add total to its parts.
    """
    total = perf_counter_ns()-start
    result.diagnostics['timing_ns'] = dict(clocks, context=total-sum(clocks.values()), total=total)
    return result


def _timed_rewrite(circuit, diagnostics, start):
    # Rebuilds/directions/solve/endpoint diagnostics are all charged once here.
    total = perf_counter_ns()-start
    diagnostics['timing_ns'] = dict(rewrite=total, total=total)
    return circuit, diagnostics


def _control_proposal(circuit, snap, mid, eta, state, numerics):
    with np.errstate(over='raise', invalid='raise', divide='raise'):
        if mid == 'collapse':
            factors, masses = [snap.W-eta*snap.global_grad], np.array([1.])
        elif mid == 'anchor':
            index = len(circuit.factors)-1
            records = []
            correction = _solve(snap.suffix[index+1],
                                _solve(snap.prefix[index], snap.global_grad, records), records, right=True)
            factors = list(circuit.factors)
            factors[index] = factors[index]-eta*correction
            masses = circuit.masses
        else:
            factors = [A @ expm(-eta*m*trace_K(A.T @ g)[0])
                       for A, m, g in zip(circuit.factors, circuit.masses, snap.local_grads)]
            masses = circuit.masses
        updated, endpoint = _factor_endpoint(circuit, factors, masses, numerics, additive=mid != 'trace_exponential')
        if mid in ('anchor', 'collapse'):
            target = snap.W-eta*snap.global_grad
            if not np.allclose(_product(updated), target, rtol=numerics['fixture_rtol'], atol=numerics['fixture_atol']):
                raise NumericalTrialRejection('context_solve', 'finite control product residual failed')
    initial = _initial_norm(state, snap.global_grad)
    return StepResult(updated, _committed(state, initial), dict(endpoint=endpoint))


def _line_search(old_W, point, d, numerics, eta0, proposal, result_W, no_motion, batch, clocks):
    policy = numerics['armijo']
    eta = eta0
    for _ in range(policy['max_trials']):
        if eta < d['eta_min']:
            break
        trial = dict(eta=eta, accepted=False, reason=None, loss=None, armijo_rhs=None, loss_tolerance=None)
        d['trials'].append(trial); d['trial_count'] += 1
        try:
            candidate = proposal(eta)
            W = result_W(candidate)
            if np.array_equal(W, old_W):
                if no_motion(candidate):
                    trial['reason'] = 'numerical_plateau'
                    d['status'] = 'numerical_plateau'
                    break
                # Finite factor motion can return the same product (e.g. two
                # sign flips). Reject that trial and try a smaller step.
                raise NumericalTrialRejection('product_return', 'finite factor motion returned the old product')
            rhs = point.loss+policy['c1']*eta*d['directional_derivative']
            if not math.isfinite(rhs):
                raise NumericalTrialRejection('nonfinite', 'nonfinite Armijo right hand side')
            # Objective-only trial: never refresh the ordinary old gradient.
            d['objective_evaluations'] += 1
            objective_start = perf_counter_ns()
            try:
                with np.errstate(over='raise', invalid='raise', divide='raise'):
                    loss = regression_loss(W, batch.X, batch.Y)
            finally:
                clocks['objective_trial'] += perf_counter_ns()-objective_start
            tolerance = policy['loss_tolerance_eps_multiplier']*_EPS*max(1., abs(point.loss), abs(rhs))
            trial.update(loss=loss, armijo_rhs=rhs, loss_tolerance=tolerance)
            if loss <= rhs+tolerance:
                trial.update(accepted=True, reason='armijo')
                d.update(status='accepted', accepted=True, eta=eta, loss_after=loss,
                         endpoint=candidate.diagnostics['endpoint'])
                d['rejected_trials'] = d['trial_count']-1
                return candidate, d
            trial['reason'] = 'armijo'
        except NumericalTrialRejection as error:
            trial.update(reason=error.reason, message=str(error))
        except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
            trial.update(reason='numerical_unresolved', message=str(error))
        eta *= policy['contraction']
    d['rejected_trials'] = d['trial_count']
    if d['status'] is None:
        d['status'] = 'line_search_failed'
    d['termination_reason'] = ('eta_min' if eta < d['eta_min'] else
                               'numerical_plateau' if d['status'] == 'numerical_plateau' else 'max_trials')
    return None, d


def field_step(circuit: Circuit, batch: BatchView, method: JsonObject, eta0: float,
               state: JsonObject, numerics: JsonObject, *, point: TrainingPoint | None = None) -> StepResult:
    """Armijo factor transaction; eta0 is the actual rate after external Lx scaling."""
    start = perf_counter_ns(); clocks = dict(gradient=0, objective_trial=0)
    _policy(numerics); state = _state(state, numerics); eta0 = _eta(eta0)
    mid = _method(method, _FIELD_IDS); _batch(batch)
    try:
        W = _product(circuit)
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        failure = _initial_failure(NumericalTrialRejection('parameter_product', str(error)), state, point)
        failure.update(gradient_evaluations=0, objective_evaluations=0)
        return _timed(StepResult(circuit, state, failure), start, clocks)
    try:
        point, d = _base_diagnostics(W, batch, state, numerics, point, clocks)
    except NumericalTrialRejection as error:
        return _timed(StepResult(circuit, state, _initial_failure(error, state, point)), start, clocks)
    unchanged = lambda: _timed(StepResult(circuit, copy.deepcopy(state), _finite_json(d)), start, clocks)
    if d['gradient_norm'] <= d['convergence_tolerance']:
        d['status'] = 'converged'; return unchanged()
    try:
        snap = snapshot(circuit, point.G)
        fields, metadata = field_directions(circuit, snap, method)
        velocity = _velocity(circuit, snap, fields, mid)
        derivative = float(np.sum(point.G*velocity))
        if not np.isfinite(velocity).all() or not math.isfinite(derivative):
            raise ValueError('nonfinite represented field')
        d.update(direction_metadata=metadata, velocity=velocity.tolist(), directional_derivative=derivative)
        if derivative >= 0:
            d['status'] = 'control_stall' if mid == 'trace_exponential' and derivative == 0 else 'non_descent'
            return unchanged()
        # Preflight anchor context once, before entering objective-only trials.
        if mid == 'anchor':
            _solve(snap.prefix[-2], point.G, [])
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        d.update(status='numerical_unresolved', message=str(error)); return unchanged()
    proposal = (lambda eta: _control_proposal(circuit, snap, mid, eta, state, numerics)) if mid in (
        'anchor', 'collapse', 'trace_exponential') else (lambda eta: propose(circuit, snap, fields, eta, state))
    def no_motion(candidate):
        # Collapse's parameter is its dense product, even when its representation
        # discards identities. Other factor updates must leave every factor fixed.
        return mid == 'collapse' or (len(candidate.circuit.factors) == len(circuit.factors) and
            all(np.array_equal(A, B) for A, B in zip(circuit.factors, candidate.circuit.factors)))
    candidate, d = _line_search(W, point, d, numerics, eta0, proposal,
                                lambda c: _product(c.circuit), no_motion, batch, clocks)
    if candidate is None:
        if mid == 'trace_exponential' and d['status'] == 'numerical_plateau':
            d['status'] = 'control_stall'
        return unchanged()
    return _timed(StepResult(candidate.circuit, candidate.state, _finite_json(d)), start, clocks)


def dense_gd_step(W: Array, batch: BatchView, method: JsonObject, eta0: float,
                  state: JsonObject, numerics: JsonObject, *, point: TrainingPoint | None = None) -> DenseStepResult:
    """Dense Armijo GD with finite unrestricted (possibly singular) endpoints."""
    start = perf_counter_ns(); clocks = dict(gradient=0, objective_trial=0)
    _policy(numerics); state = _state(state, numerics); eta0 = _eta(eta0)
    _method(method, {'dense_gd'}); _batch(batch); W = _matrix(W, 'W')
    try:
        point, d = _base_diagnostics(W, batch, state, numerics, point, clocks)
    except NumericalTrialRejection as error:
        return _timed(DenseStepResult(W, state, _initial_failure(error, state, point)), start, clocks)
    if d['gradient_norm'] <= d['convergence_tolerance']:
        d['status'] = 'converged'
        return _timed(DenseStepResult(W, state, _finite_json(d)), start, clocks)
    d.update(velocity=(-point.G).tolist(), directional_derivative=-float(np.sum(point.G*point.G)))
    def proposal(eta):
        with np.errstate(over='raise', invalid='raise'):
            updated = W-eta*point.G
        return DenseStepResult(updated, _committed(state, d['initial_gradient_norm']),
                               dict(endpoint=_dense_endpoint(updated)))
    candidate, d = _line_search(W, point, d, numerics, eta0, proposal, lambda c: c.W,
                                lambda c: np.array_equal(c.W, W), batch, clocks)
    return _timed(DenseStepResult(W if candidate is None else candidate.W,
                           state if candidate is None else candidate.state, _finite_json(d)), start, clocks)


def _ratio(numerator, denominator):
    if not math.isfinite(numerator) or not math.isfinite(denominator):
        raise NumericalTrialRejection('rewrite', 'nonfinite rewrite error normalization')
    if denominator == 0:
        if numerator == 0:
            return 0.
        raise NumericalTrialRejection('rewrite', 'nonzero error over zero denominator')
    return numerator/denominator


def rewrite_with_diagnostics(circuit: Circuit, point: TrainingPoint, method: JsonObject,
                             S: Array, t: float, numerics: JsonObject) -> tuple[Circuit, JsonObject]:
    """Split the rightmost factor, retaining pre/post fields at the ordinary G.

    A numerical rejection returns the original circuit and finite failure JSON;
    malformed invocation raises. The split and later update are separate commits.
    """
    start = perf_counter_ns()
    _policy(numerics); mid = _method(method, _FIELD_IDS)
    if not isinstance(point, TrainingPoint):
        raise ValueError('rewrite requires the next ordinary TrainingPoint')
    if isinstance(t, (bool, np.bool_)) or not isinstance(t, Real) or not 0 < t < 1:
        raise ValueError('split t must lie strictly between zero and one')
    S = _matrix(S, 'S', circuit.factors[0].shape)
    W = _product(circuit)
    if not np.allclose(point.W, W, rtol=numerics['fixture_rtol'], atol=numerics['fixture_atol']):
        raise ValueError('rewrite TrainingPoint is stale')
    d = dict(schema_version=1, status=None, index=len(circuit.factors)-1, t=float(t),
             depth_before=len(circuit.factors), depth_after=len(circuit.factors),
             masses_before=circuit.masses.tolist(), masses_after=circuit.masses.tolist(),
             total_mass_before=math.fsum(circuit.masses), total_mass_after=math.fsum(circuit.masses),
             gradient_evaluations=0, product_error=None, gate_error=None,
             backward_bound=None, velocity_discrepancy=None)
    try:
        before = snapshot(circuit, point.G)
        fields, access = field_directions(circuit, before, method)
        velocity_before = _velocity(circuit, before, fields, mid)
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            records = []; A = circuit.factors[-1]
            C = _solve(S, A, records)
            factors = list(circuit.factors[:-1])+[S, C]
            masses = np.concatenate((circuit.masses[:-1], [circuit.masses[-1]*t, circuit.masses[-1]*(1-t)]))
            refined, endpoint = _factor_endpoint(circuit, factors, masses, numerics, additive=False)
            P, Q = before.prefix[-2], before.suffix[-1]
            local_denominator = float(np.linalg.norm(A)+np.linalg.norm(S)*np.linalg.norm(C))
            denominator = float(np.linalg.norm(P)*local_denominator*np.linalg.norm(Q))
            product_error = float(np.linalg.norm(_product(refined)-W))
            gate_error = float(np.linalg.norm(S@C-A))
            scaled = _ratio(product_error, max(1., float(np.linalg.norm(W)), float(np.linalg.norm(_product(refined)))))
            backward = _ratio(product_error, denominator)
            local_backward = _ratio(gate_error, local_denominator)
            bound = numerics['rewrite']['backward_multiplier']*_EPS*W.shape[0]*(len(circuit.factors)+2)*(1+float(np.linalg.cond(S)))
            d.update(product_error=dict(absolute=product_error, scaled=scaled, backward=backward,
                                        backward_denominator=denominator),
                     gate_error=dict(absolute=gate_error, backward=local_backward, backward_denominator=local_denominator),
                     backward_bound=bound, solve_residuals=records)
            if scaled > numerics['rewrite']['max_scaled_product_error'] or backward > bound or local_backward > bound:
                raise NumericalTrialRejection('rewrite', 'rewrite product preservation policy failed')
            after = snapshot(refined, point.G)
            post_fields, _ = field_directions(refined, after, method)
            velocity_after = _velocity(refined, after, post_fields, mid)
            difference = float(np.linalg.norm(velocity_after-velocity_before))
            relative = _ratio(difference, max(float(np.linalg.norm(velocity_before)), float(np.linalg.norm(velocity_after))))
            d.update(status='rewritten', depth_after=len(refined.factors), masses_after=refined.masses.tolist(),
                     total_mass_after=math.fsum(refined.masses), endpoint=endpoint, direction_metadata=access,
                     velocity_before=velocity_before.tolist(), velocity_after=velocity_after.tolist(),
                     velocity_discrepancy=dict(absolute=difference, relative=relative))
        return _timed_rewrite(refined, _finite_json(d), start)
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        d.update(status='numerical_unresolved', message=str(error))
        return _timed_rewrite(circuit, _finite_json(d), start)


def finite_controls(circuit: Circuit, point: TrainingPoint, method: JsonObject, eta: float,
                     numerics: JsonObject) -> JsonObject:
    """Compare eta/eta2/eta4 and equal-time substeps with fixed ordinary G.

    Substeps rebuild factor context using the same G: this is a frozen-gradient
    finite integrator diagnostic, not additional training or extra gradients.
    Each rejected control is retained explicitly in its row.
    """
    _policy(numerics); mid = _method(method, _FIELD_IDS); eta = _eta(eta)
    if not isinstance(point, TrainingPoint) or not np.allclose(_product(circuit), point.W,
            rtol=numerics['fixture_rtol'], atol=numerics['fixture_atol']):
        raise ValueError('finite control requires a matching TrainingPoint')
    state = dict(schema_version=1, accepted_updates=0, numerics=copy.deepcopy(numerics))
    output = dict(schema_version=1, status='completed', gradient_evaluations=0, eta=eta,
                  gradient_policy='fixed_ordinary_gradient', velocity=None,
                  effective_time_divisors=list(numerics['eta_controls']['effective_time_divisors']),
                  single_steps=[], effective_time_steps=[])
    try:
        initial = snapshot(circuit, point.G)
        fields, _ = field_directions(circuit, initial, method)
        velocity = _velocity(circuit, initial, fields, mid)
        output['velocity'] = velocity.tolist()
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        output.update(status='numerical_unresolved', message=str(error))
        for divisor in output['effective_time_divisors']:
            for kind in ('single_steps', 'effective_time_steps'):
                output[kind].append(dict(divisor=divisor, eta=eta/divisor,
                    status='numerical_unresolved', W=None, linearization_error=None, message=str(error)))
        return _finite_json(output)
    def step(old, old_snap, dt):
        if mid in ('anchor', 'collapse', 'trace_exponential'):
            return _control_proposal(old, old_snap, mid, dt, state, numerics).circuit
        F, _ = field_directions(old, old_snap, method)
        return propose(old, old_snap, F, dt, state).circuit
    for divisor in output['effective_time_divisors']:
        dt = eta/divisor
        for kind in ('single_steps', 'effective_time_steps'):
            item = dict(divisor=divisor, eta=dt, status=None, W=None, linearization_error=None)
            try:
                updated = circuit
                for _ in range(1 if kind == 'single_steps' else divisor):
                    updated = step(updated, snapshot(updated, point.G), dt)
                W = _product(updated)
                item.update(status='accepted', W=W.tolist(),
                            linearization_error=float(np.linalg.norm(W-(initial.W+(dt if kind == 'single_steps' else eta)*velocity))))
            except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
                item.update(status='numerical_unresolved', message=str(error))
                output['status'] = 'numerical_unresolved'
            output[kind].append(item)
    return _finite_json(output)
