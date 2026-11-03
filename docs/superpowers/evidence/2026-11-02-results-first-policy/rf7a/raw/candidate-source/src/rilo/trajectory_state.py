"""Bounded trajectory checkpoint schemas and scientific model packing.

Native arrays are encoded only by trajectory_native. RNG words and all counters
remain JSON integers. This module has no filesystem or trajectory driver logic.
"""
import json
import math

import numpy as np

from .artifacts import RowKey, _canonical, _provenance, _schema, _HASH, _digest
from .circuits import Circuit, _matrix
from .trajectory_native import NativeState, pack_native_state, restore_native_state
from .trajectory_steps import _state, _policy
from .trajectory_tasks import _validate_rng_state

ARMS = ('rewritten', 'unrewritten')
SUCCESS = {'completed', 'converged', 'budget_exhausted'}
FAILURE = {'numerical_unresolved', 'numerical_plateau', 'control_stall',
           'wolfe_failure', 'non_descent_direction', 'non_descent', 'line_search_failed',
           'rewrite_failure', 'resource_blocked', 'implementation_invalid'}
COST_FIELDS = {'elapsed_ns', 'gradient_evaluations', 'combined_evaluations',
               'objective_only_evaluations', 'objective_evaluations',
               'rejected_trials', 'recovery_elapsed_ns', 'replayed_gradient_evaluations'}


def fields(value, expected):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise ValueError('requires exactly the declared fields')


def integer(value, name, maximum=None):
    if type(value) is not int or value < 0 or (maximum is not None and value > maximum):
        raise ValueError(f'{name} must be a nonnegative integer within its bound')


def scalar(value, name, *, nullable=False):
    if nullable and value is None:
        return
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f'{name} must be finite and nonnegative')


def trajectory_provenance(value):
    result = _provenance(value)
    if result.get('row_schema') != 'trajectory_v1':
        raise ValueError('trajectory provenance requires row_schema=trajectory_v1')
    return result


def trajectory_key(value):
    key = value if type(value) is RowKey else RowKey.from_json(value)
    if key.phase != 'trajectories' or key.mass_id != 0:
        raise ValueError('trajectory keys require phase trajectories and mass_id zero')
    from .trajectory_config import ALL_METHOD_IDS
    if key.method_id not in ALL_METHOD_IDS:
        raise ValueError('unknown trajectory method')
    return key


def reference(value, directory):
    fields(value, {'path', 'sha256'})
    if (not isinstance(value['sha256'], str) or not _HASH.fullmatch(value['sha256'])
            or value['path'] != f"{directory}/{value['sha256']}.json"):
        raise ValueError('invalid content-addressed reference')


def terminal_status(status, reason, *, running=False):
    if status in SUCCESS or (running and status == 'running'):
        if reason is not None: raise ValueError('nonfailure status must have null failure_reason')
    elif status in FAILURE:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('failure requires explicit nonblank failure_reason')
    else:
        raise ValueError('unknown trajectory status')


def validate_cost(value):
    fields(value, COST_FIELDS)
    for name, count in value.items(): integer(count, name)
    if value['objective_evaluations'] != value['combined_evaluations'] + value['objective_only_evaluations']:
        raise ValueError('objective counters do not reconcile')
    if value['combined_evaluations'] != value['gradient_evaluations'] + value['replayed_gradient_evaluations']:
        raise ValueError('physical combined evaluations must reconcile canonical and replay gradients')
    if value['recovery_elapsed_ns'] > value['elapsed_ns']:
        raise ValueError('recovery time exceeds total elapsed time')


def validate_records(records, products):
    if not isinstance(records, list) or len(records) > 64:
        raise ValueError('at most one 64-point buffer is allowed')
    if (not isinstance(products, np.ndarray) or products.dtype != np.dtype('float64')
            or products.ndim != 3 or products.shape[0] != len(records)
            or products.shape[1] == 0 or products.shape[1] != products.shape[2]
            or not np.isfinite(products).all()):
        raise ValueError('products must be finite float64 [points,n,n] arrays')
    for point in records:
        fields(point, {'arm', 'budget', 'loss', 'total_risk', 'excess_risk',
                       'gradient_norm', 'metrics_failure_reason', 'diagnostics', 'elapsed_ns'})
        if point['arm'] not in ARMS: raise ValueError('unknown curve arm')
        integer(point['budget'], 'budget')
        if point['budget'] < 1: raise ValueError('curves start at gradient budget one')
        for name in ('loss', 'total_risk', 'excess_risk'):
            scalar(point[name], name, nullable=True)
        missing = any(point[name] is None for name in ('loss', 'total_risk', 'excess_risk'))
        reason = point['metrics_failure_reason']
        if missing:
            if not isinstance(reason, str) or not reason.strip(): raise ValueError('unavailable curve metrics require an explicit reason')
        elif reason is not None: raise ValueError('available curve metrics require null failure reason')
        scalar(point['gradient_norm'], 'gradient_norm', nullable=True)
        integer(point['elapsed_ns'], 'elapsed_ns')
        validate_diagnostics(point['diagnostics'])


def validate_diagnostics(value):
    if not isinstance(value, dict): raise ValueError('diagnostics must be an object')
    _canonical(value)
    _no_pending(value)


def _no_pending(value):
    if isinstance(value, dict):
        if value.get('status') == 'pending': raise ValueError('pending diagnostics are not completed evidence')
        for child in value.values(): _no_pending(child)
    elif isinstance(value, list):
        for child in value: _no_pending(child)


def _vector(value):
    if (not isinstance(value, np.ndarray) or value.dtype != np.dtype('float64')
            or value.ndim != 1 or not value.flags.c_contiguous or not np.isfinite(value).all()):
        raise ValueError('packed model requires a finite contiguous float64 vector')


def pack_model_state(model, optimizer_state=None):
    """Return (finite metadata, one owned float64 vector) for a live model.

    Circuit/dense arrays require field optimizer JSON; direct dense evidence
    permits None. NativeState requires None and delegates to its native codec.
    """
    if type(model) is NativeState:
        if optimizer_state is not None: raise ValueError('native state owns its optimizer')
        native, vector = pack_native_state(model)
        return dict(schema_version=1, kind='native', native=native), vector
    state = None
    if optimizer_state is not None:
        _policy(optimizer_state.get('numerics'))
        state = _state(optimizer_state, optimizer_state['numerics'])
        if not set(state) <= {'schema_version', 'accepted_updates', 'numerics', 'initial_gradient_norm'}:
            raise ValueError('unsupported optimizer state field')
    if type(model) is Circuit:
        if state is None: raise ValueError('factor state requires optimizer state')
        integer(len(model.factors), 'depth', 5)
        n = model.factors[0].shape[0]
        vector = np.concatenate([*(a.ravel() for a in model.factors), model.masses])
        meta = dict(schema_version=1, kind='factor', dimension=n, depth=len(model.factors), optimizer_state=state)
    else:
        if not isinstance(model, np.ndarray) or model.dtype != np.dtype('float64'):
            raise ValueError('dense model must be float64 array')
        W = _matrix(model, 'W'); vector = W.ravel().copy()
        meta = dict(schema_version=1, kind='dense', dimension=W.shape[0], optimizer_state=state)
    vector.setflags(write=False)
    return meta, vector


def restore_model_state(metadata, vector):
    """Invert pack_model_state; return (Circuit/ndarray/NativeState, optimizer JSON/None)."""
    _canonical(metadata); _vector(vector)
    if not isinstance(metadata, dict): raise ValueError('invalid model metadata')
    kind = metadata.get('kind')
    if kind == 'native':
        _schema(metadata, {'schema_version', 'kind', 'native'})
        return restore_native_state(metadata['native'], vector), None
    expected = {'schema_version', 'kind', 'dimension', 'optimizer_state'}
    if kind == 'factor': expected.add('depth')
    elif kind != 'dense': raise ValueError('unknown model kind')
    _schema(metadata, expected)
    n = metadata['dimension']; integer(n, 'dimension')
    if n < 1: raise ValueError('dimension must be positive')
    if kind == 'factor':
        depth = metadata['depth']; integer(depth, 'depth', 5)
        if depth < 1 or vector.size != depth*(n*n+1): raise ValueError('invalid factor vector size')
        model = Circuit([vector[i*n*n:(i+1)*n*n].reshape(n, n) for i in range(depth)], vector[depth*n*n:])
    else:
        if vector.size != n*n: raise ValueError('invalid dense vector size')
        model = _matrix(vector.reshape(n, n), 'W')
    checked, _ = pack_model_state(model, metadata['optimizer_state'])
    if checked != metadata: raise ValueError('model metadata is not canonical')
    return model, checked['optimizer_state']


def model_product(model):
    if type(model) is NativeState: return model.W
    if type(model) is Circuit:
        W = np.eye(model.factors[0].shape[0])
        with np.errstate(over='raise', invalid='raise'):
            for factor in model.factors: W = W @ factor
        return _matrix(W, 'product')
    return _matrix(model, 'W')


def validate_twin_state(state, arrays, config=None):
    """Validate bounded live metadata/arrays; chain/evidence checks belong to I/O."""
    _canonical(state)
    _schema(state, {'schema_version', 'kind', 'row_schema', 'provenance', 'key', 'task_ref',
                    'models', 'progress', 'costs', 'active_arm', 'rng_states', 'curve_tail',
                    'next_sequence', 'pending_records'})
    if state['kind'] != 'twin_state_v1' or state['row_schema'] != 'trajectory_v1':
        raise ValueError('wrong checkpoint kind/schema mode')
    prov = trajectory_provenance(state['provenance']); key = trajectory_key(state['key'])
    if key.method_id.startswith('least_squares_'): raise ValueError('direct solvers have no live twin state')
    reference(state['task_ref'], 'trajectory_tasks')
    if state['curve_tail'] is not None: reference(state['curve_tail'], 'trajectory_curves')
    integer(state['next_sequence'], 'next_sequence')
    if state['active_arm'] not in ARMS: raise ValueError('invalid active arm')
    if not isinstance(state['rng_states'], dict): raise ValueError('RNG states must be an object')
    for name, rng in state['rng_states'].items():
        if not isinstance(name, str) or not name: raise ValueError('RNG stream requires a name')
        _validate_rng_state(rng)
    for name in ('models', 'progress', 'costs'): fields(state[name], ARMS)
    fields(arrays, {*ARMS, 'pending_products'})
    validate_records(state['pending_records'], arrays['pending_products'])
    dimensions = []
    for arm in ARMS:
        model, optimizer = restore_model_state(state['models'][arm], arrays[arm])
        W = model_product(model); dimensions.append(W.shape[0])
        mid = key.method_id
        if mid in ('dense_adam', 'dense_lbfgs'):
            if type(model) is not NativeState or model.method_id != mid: raise ValueError('native method/model mismatch')
        elif mid == 'dense_gd':
            if not isinstance(model, np.ndarray) or optimizer is None: raise ValueError('dense GD requires field state')
        elif type(model) is not Circuit: raise ValueError('factor method requires Circuit')
        progress = state['progress'][arm]
        fields(progress, {'gradient_evaluations', 'curve_points', 'event_index', 'status', 'failure_reason', 'diagnostics'})
        for name in ('gradient_evaluations', 'curve_points', 'event_index'): integer(progress[name], name, 128)
        if progress['event_index'] > 3: raise ValueError('too many rewrite events')
        terminal_status(progress['status'], progress['failure_reason'], running=True)
        validate_diagnostics(progress['diagnostics'])
        spent = progress['gradient_evaluations']
        accepted = model.accepted_updates if type(model) is NativeState else optimizer['accepted_updates']
        if accepted > spent or progress['event_index'] > spent:
            raise ValueError('accepted updates/rewrite events exceed spent gradient budget')
        if progress['status'] != 'converged' and progress['curve_points'] > spent:
            raise ValueError('only convergence permits unspent carried-forward curve points')
        if progress['status'] in SUCCESS and (spent == 0 or progress['curve_points'] == 0):
            raise ValueError('successful terminal state requires observed gradient work')
        validate_cost(state['costs'][arm])
        if state['costs'][arm]['gradient_evaluations'] != progress['gradient_evaluations']:
            raise ValueError('gradient counters disagree')
    if len(set(dimensions)) != 1 or arrays['pending_products'].shape[1] != dimensions[0]:
        raise ValueError('checkpoint model/product dimensions disagree')
    if config is not None:
        from .trajectory_config import validate_trajectory_config
        validate_trajectory_config(config)
        if _digest(_canonical(config)) != prov['configuration_hash']:
            raise ValueError('checkpoint configuration hash mismatch')
        if (key.run_id != config['run_id'] or key.replication_id != config['replication_id']
                or key.suite_id not in config['suite_ids']
                or key.method_id not in {m['method_id'] for m in config['method_configs']}
                or key.case_id not in {f'tr-s{s:03d}-d0' for s in config['stratum_ids']}):
            raise ValueError('checkpoint key not in configuration')
        method = next(m for m in config['method_configs'] if m['method_id'] == key.method_id)
        for arm in ARMS:
            progress = state['progress'][arm]
            for name in ('gradient_evaluations', 'curve_points'):
                integer(progress[name], name, config['horizon']['gradient_evaluations'])
            horizon = config['horizon']['gradient_evaluations']
            if progress['status'] in SUCCESS and progress['curve_points'] != horizon:
                raise ValueError('successful checkpoint requires complete curve')
            if progress['status'] in {'completed', 'budget_exhausted'} and progress['gradient_evaluations'] != horizon:
                raise ValueError('nonconverged completion requires spent horizon')
            if progress['event_index'] > sum(m <= progress['gradient_evaluations'] for m in config['rewrites']['milestones']):
                raise ValueError('rewrite event precedes milestone')
            meta = state['models'][arm]
            if meta['kind'] == 'native' and meta['native']['method_hash'] != _digest(_canonical(method)):
                raise ValueError('checkpoint native method hash mismatch')
    return json.loads(_canonical(state))
