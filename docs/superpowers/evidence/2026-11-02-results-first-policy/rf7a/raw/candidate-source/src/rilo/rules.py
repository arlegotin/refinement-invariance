"""Unweighted positive local directions and algebraic diagnostic residuals.

All arithmetic uses CPU float64. Nonfinite arithmetic raises ValueError; there
is no damping, clipping, pseudoinverse, or repair of invalid configuration.
"""

from collections.abc import Callable
from dataclasses import dataclass
import math
from numbers import Real

import numpy as np

from .circuits import Array, JsonObject, _copy_array, _matrix

_CALIBRATED = frozenset(('gd', 'left', 'right', 'symmetric', 'mixed'))
_WITNESSES = frozenset(('trace', 'central'))
_INVALID = frozenset(('bad', 'zero'))
FIXED_COMPONENT_WEIGHTS = {'gd': (1.,0.,0.), 'left': (0.,1.,0.),
                           'right': (0.,0.,1.), 'symmetric': (0.,.5,.5)}


@dataclass(frozen=True)
class MethodConfig:
    """Fixed local method configuration; schema version belongs to the codec.

    Normalization is available for the calibrated metric families only. Raw
    compatible witnesses/invalid controls keep their distinct identity response.
    Weights are copied to a tuple, checked, and never silently renormalized.
    """

    method_id: str
    family: str
    weights: tuple[float, float, float] | None
    normalized: bool

    def __post_init__(self) -> None:
        if not isinstance(self.method_id, str) or not self.method_id.strip():
            raise ValueError('method_id must be a nonempty string')
        if not isinstance(self.family, str) or self.family not in _CALIBRATED | _WITNESSES | _INVALID:
            raise ValueError('unknown local rule family')
        if type(self.normalized) is not bool:
            raise ValueError('normalized must be a bool')
        if self.normalized and self.family not in _CALIBRATED:
            raise ValueError('normalization is only defined for calibrated families')
        if self.family != 'mixed':
            if self.weights is not None:
                raise ValueError('weights are only defined for mixed rules')
            return
        try:
            weights = tuple(self.weights)
        except TypeError as error:
            raise ValueError('mixed rules require three simplex weights') from error
        if len(weights) != 3 or any(isinstance(w, (bool, np.bool_)) or not isinstance(w, Real)
                                    or not math.isfinite(w) or w < 0 or w > 1 for w in weights):
            raise ValueError('mixed weights must be finite nonnegative simplex coordinates')
        if not math.isclose(math.fsum(weights), 1., rel_tol=0., abs_tol=1e-12):
            raise ValueError('mixed weights must sum to one (absolute tolerance 1e-12)')
        object.__setattr__(self, 'weights', tuple(float(w) for w in weights))

    def to_json(self) -> JsonObject:
        return {'schema_version': 1, 'method_id': self.method_id, 'family': self.family,
                'weights': None if self.weights is None else list(self.weights),
                'normalized': self.normalized}

    @classmethod
    def from_json(cls, value: JsonObject) -> 'MethodConfig':
        expected = {'schema_version', 'method_id', 'family', 'weights', 'normalized'}
        if not isinstance(value, dict) or set(value) != expected:
            raise ValueError('method config fields do not match schema')
        if type(value['schema_version']) is not int or value['schema_version'] != 1:
            raise ValueError('unsupported method config schema_version')
        if value['weights'] is not None and not isinstance(value['weights'], list):
            raise ValueError('JSON weights must be an array or null')
        return cls(value['method_id'], value['family'], value['weights'], value['normalized'])


def _finite(result: Array, name: str) -> Array:
    if not np.all(np.isfinite(result)):
        raise ValueError(f'{name} arithmetic produced a nonfinite result')
    return result


def trace_K(H: Array) -> tuple[Array, Array]:
    """Return sum_k tr(H**k) (H**(k-1)).T and its n power traces.

    Direct streaming algorithm: n dense products, O(n^4) work, O(n^2)
    workspace. Analytic log-pairings must be recorded separately in underflow
    diagnostics; this routine does not rescale the polynomial.
    """
    H = _matrix(H, 'H')
    n = H.shape[0]
    previous, answer, traces = np.eye(n), np.zeros_like(H), np.empty(n)
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            for k in range(n):
                current = previous @ H
                traces[k] = np.trace(current)
                answer += traces[k]*previous.T
                previous = current
    except FloatingPointError as error:
        raise ValueError('trace polynomial arithmetic produced a nonfinite result') from error
    return _finite(answer, 'trace polynomial'), _finite(traces, 'power traces')


def companion_from_power_traces(p: Array) -> Array:
    """Newton recursion companion, with superdiagonal ones and reversed last row."""
    p = _copy_array(p, 'p')
    if p.ndim != 1 or p.size == 0:
        raise ValueError('p must be a nonempty vector')
    n = p.size
    c = np.empty(n+1); c[0] = 1.
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            for k in range(1, n+1):
                c[k] = -sum(c[k-i]*p[i-1] for i in range(1, k+1))/k
            C = np.diag(np.ones(n-1), 1)
            C[-1, :] = -c[:0:-1]
    except FloatingPointError as error:
        raise ValueError('companion recursion arithmetic produced a nonfinite result') from error
    return _finite(C, 'companion')


def direction(A: Array, G: Array, config: MethodConfig) -> Array:
    """Compute F(A,G), without a negative sign or learning mass."""
    if not isinstance(config, MethodConfig):
        raise ValueError('config must be a MethodConfig')
    A = _matrix(A, 'A', invertible=True)
    G = _matrix(G, 'G', A.shape)
    family = config.family
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            if family == 'gd':
                F = G.copy()
            elif family == 'left':
                F = A @ (A.T @ G)
            elif family == 'right':
                F = (G @ A.T) @ A
            elif family == 'symmetric':
                F = .5*(A @ (A.T @ G) + (G @ A.T) @ A)
            elif family == 'mixed':
                w0, wL, wR = config.weights
                F = w0*G
                if wL > 0:
                    F += wL*(A @ (A.T @ G))
                if wR > 0:
                    F += wR*((G @ A.T) @ A)
            elif family == 'trace':
                F = A @ trace_K(A.T @ G)[0]
            elif family == 'central':
                F = np.trace(A.T @ G)*A
            elif family == 'bad':
                F = (A @ G.T) @ A
            else:  # Validated zero control.
                F = np.zeros_like(G)
            if config.normalized:
                scale = np.sum(A*A)/A.shape[0]
                if not np.isfinite(scale) or scale <= 0:
                    raise ValueError('scalar normalization scale must be finite and positive')
                F = F/scale
    except FloatingPointError as error:
        raise ValueError('local direction arithmetic produced a nonfinite result') from error
    return _finite(F, 'direction')


def _split_inputs(B: Array, C: Array, G: Array, t: float) -> tuple[Array, Array, Array, float]:
    if isinstance(t, (bool, np.bool_)) or not isinstance(t, Real) or not 0 < t < 1:
        raise ValueError('t must lie strictly between zero and one')
    B = _matrix(B, 'B', invertible=True)
    return B, _matrix(C, 'C', B.shape, invertible=True), _matrix(G, 'G', B.shape), float(t)


def refinement_residual(rule: Callable[[Array, Array], Array], B: Array, C: Array,
                        G: Array, t: float) -> Array:
    """Positive parent minus split; positional t belongs to B, not C."""
    B, C, G, t = _split_inputs(B, C, G, t)
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            parent = _matrix(rule(B @ C, G), 'parent direction', B.shape)
            left = _matrix(rule(B, G @ C.T), 'left direction', B.shape)
            right = _matrix(rule(C, B.T @ G), 'right direction', B.shape)
            result = parent - t*(left @ C) - (1-t)*(B @ right)
    except FloatingPointError as error:
        raise ValueError('residual arithmetic produced a nonfinite result') from error
    return _finite(result, 'residual')


def symmetric_residual(B: Array, C: Array, G: Array, t: float) -> Array:
    """Independent closed formula; no call to direction or refinement_residual."""
    B, C, G, t = _split_inputs(B, C, G, t)
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            W = B @ C
            result = .5*(t*(W @ W.T @ G)+(1-t)*(G @ W.T @ W)-B @ B.T @ G @ C.T @ C)
    except FloatingPointError as error:
        raise ValueError('symmetric residual arithmetic produced a nonfinite result') from error
    return _finite(result, 'symmetric residual')


def rule_metadata(config: MethodConfig) -> JsonObject:
    """Information/category and reference direction costs, excluding validation.

    Dense products count square matrix multiplications in direction (zero-weight
    blend terms are skipped). The trace formula uses n+2. Validation additionally
    copies/checks inputs and uses slogdet to reject singular factors; timing must
    charge that work. Scalar normalization adds n^2 squares and a reduction.
    """
    if not isinstance(config, MethodConfig):
        raise ValueError('config must be a MethodConfig')
    family = config.family
    products = {'gd': 0, 'left': 2, 'right': 2, 'symmetric': 4, 'trace': 'n+2',
                'central': 1, 'bad': 2, 'zero': 0}
    count = 2*sum(w > 0 for w in config.weights[1:]) if family == 'mixed' else products[family]
    category = 'calibrated' if family in _CALIBRATED else 'witness' if family in _WITNESSES else 'invalid'
    components = config.weights if family == 'mixed' else FIXED_COMPONENT_WEIGHTS.get(family)
    return {**config.to_json(), 'category': category,
            'candidate_eligible': category == 'calibrated',
            'fixed_comparator_eligible': family in FIXED_COMPONENT_WEIGHTS,
            'component_weights': None if components is None else list(components),
            'support_size': None if components is None else sum(w > 0 for w in components),
            'selection_family': ('scalar_normalized' if config.normalized else 'raw') if components is not None else None,
            'identity_calibrated': category == 'calibrated',
            'exact_refinement_compatible': family in _WITNESSES | _INVALID,
            'universally_strict_descent': category == 'calibrated',
            'universal_descent': family != 'bad',
            'information_access': ['factor', 'local_gradient', 'fixed_config'],
            'direction_convention': 'unweighted_positive',
            'normalization': 'frobenius_squared_over_n' if config.normalized else None,
            'damping': None, 'dense_products': count,
            'dense_solves': 0, 'matrix_exponentials': 0,
            'trace_reductions': 'n' if family == 'trace' else 1 if family == 'central' else 0,
            'normalization_reductions': int(config.normalized),
            'workspace_order': 'n^2',
            'arithmetic_order': 'n^4' if family == 'trace' else 'n^3' if count else 'n^2',
            'cost_boundary': 'direction arithmetic; validation copies, finite checks and slogdet are additional',
            'failure_reason': {'bad': 'can ascend', 'zero': 'stalls at every gradient'}.get(family)}
