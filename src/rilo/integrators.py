"""Exact-arithmetic finite controls with explicit numerical rejection.

Reference cost boundary includes update arithmetic; endpoint validation (finite
checks, slogdet, condition SVD) is additional diagnostic overhead. Snapshot setup
is charged separately. No finite-step decrease is asserted.
"""
from numbers import Real
import math

import numpy as np
from scipy.linalg import expm

from .circuits import Array, Circuit, CircuitSnapshot, _index, _matrix
from .context import _check_snapshot, _resolved_matrix, _solve
from .rules import trace_K


def _eta(eta: float) -> float:
    if isinstance(eta, (bool, np.bool_)) or not isinstance(eta, Real) or not math.isfinite(eta) or eta < 0:
        raise ValueError('eta must be finite and nonnegative')
    return float(eta)


def _endpoint(factors: list[Array], masses: Array) -> Circuit:
    for A in factors:
        _resolved_matrix(A, 'updated factor')
    return Circuit(factors, masses)


def trace_exponential(circuit: Circuit, snap: CircuitSnapshot, eta: float) -> Circuit:
    """A_i exp(-eta*m_i*K(A_i.T G_i)), using only the immutable old snap.

    Per factor: n+2 dense products and one expm, excluding snapshot and validation.
    Real exponentials preserve determinant sign in exact arithmetic.
    """
    eta = _eta(eta)
    _check_snapshot(circuit, snap)
    if eta == 0:
        return Circuit(list(circuit.factors), circuit.masses)
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            factors = [A @ expm(-eta*m*trace_K(A.T @ g)[0])
                       for A, m, g in zip(circuit.factors, circuit.masses, snap.local_grads)]
        return _endpoint(factors, circuit.masses)
    except (FloatingPointError, np.linalg.LinAlgError, ValueError) as error:
        raise ValueError(f'NUMERICAL_UNRESOLVED: exponential step failed: {error}') from error


def anchor_step(circuit: Circuit, snap: CircuitSnapshot, eta: float, index: int) -> Circuit:
    """Full eta correction at one anchor, with two solves and no mass multiplier."""
    eta = _eta(eta)
    _check_snapshot(circuit, snap)
    index = _index(index, len(circuit.factors))
    if eta == 0:
        return Circuit(list(circuit.factors), circuit.masses)
    records = []
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            correction = _solve(snap.suffix[index+1],
                                _solve(snap.prefix[index], snap.global_grad, records), records, right=True)
            factors = list(circuit.factors)
            factors[index] = factors[index]-eta*correction
        updated = _endpoint(factors, circuit.masses)
        # Independent product residual is diagnostic overhead, not lift arithmetic.
        W = np.eye(snap.W.shape[0])
        for A in updated.factors:
            W = W @ A
        if not np.allclose(W, snap.W-eta*snap.global_grad, rtol=1e-11, atol=1e-13):
            raise ValueError('NUMERICAL_UNRESOLVED: anchor product residual exceeds policy')
        return updated
    except (FloatingPointError, np.linalg.LinAlgError) as error:
        raise ValueError('NUMERICAL_UNRESOLVED: anchor arithmetic failed') from error


def collapse_step(circuit: Circuit, snap: CircuitSnapshot, eta: float, keep_depth: bool = False) -> Circuit:
    """Use W-eta*G directly, or (W-eta*G,I,...,I); no forced refactorization.

    Update arithmetic is O(n^2), excluding snapshot setup, identity allocation,
    and endpoint validation. Depth-preserving mode retains positional masses.
    """
    eta = _eta(eta)
    _check_snapshot(circuit, snap)
    if type(keep_depth) is not bool:
        raise ValueError('keep_depth must be bool')
    try:
        with np.errstate(over='raise', invalid='raise'):
            W = snap.W-eta*snap.global_grad
        factors = [W]+[np.eye(W.shape[0]) for _ in circuit.factors[1:]] if keep_depth else [W]
        return _endpoint(factors, circuit.masses if keep_depth else np.array([1.]))
    except FloatingPointError as error:
        raise ValueError('NUMERICAL_UNRESOLVED: collapse arithmetic failed') from error


def cayley(X: Array) -> Array:
    """(I-X/2)^-1 (I+X/2), one solve; deliberately lacks a semigroup law."""
    X = _matrix(X, 'X')
    try:
        with np.errstate(over='raise', invalid='raise'):
            identity = np.eye(X.shape[0])
            result = _solve(identity-X/2, identity+X/2, [])
        return _resolved_matrix(result, 'Cayley endpoint')
    except FloatingPointError as error:
        raise ValueError('NUMERICAL_UNRESOLVED: Cayley arithmetic failed') from error


_TRAJECTORY_EXPORTS = frozenset(('StepResult', 'DenseStepResult', 'TrainingPoint',
    'NumericalTrialRejection', 'batch_hash', 'training_point', 'field_directions',
    'propose', 'field_step', 'dense_gd_step', 'rewrite_with_diagnostics', 'finite_controls'))


def __getattr__(name):
    """Keep legacy integrators independent from optional trajectory adapters."""
    if name in _TRAJECTORY_EXPORTS:
        from . import trajectory_steps
        return getattr(trajectory_steps, name)
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
