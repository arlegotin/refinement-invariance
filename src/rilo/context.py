"""Contextual reference lifts, separate from the strict local rule interface.

All directions are positive and unweighted. The small-fixture numerical policy
rejects cond(A)*eps > 1e-8 rather than claiming unresolved solves are exact.
This conservative policy is explicit, not a calibrated experiment threshold.
"""
import math

import numpy as np

from .circuits import Array, Circuit, CircuitSnapshot, JsonObject, _matrix

_CONDITION_BUDGET = 1e-8
_RESIDUAL_BUDGET = 1e-11


def _check_snapshot(circuit: Circuit, snap: CircuitSnapshot) -> None:
    if (len(snap.local_grads) != len(circuit.factors)
            or snap.W.shape != circuit.factors[0].shape):
        raise ValueError('snapshot must match circuit shape and depth')


def _resolved_matrix(A: Array, name: str) -> Array:
    """Reject nonfinite, singular and numerically unresolved square endpoints."""
    try:
        A = _matrix(A, name, invertible=True)
        condition = float(np.linalg.cond(A))
    except (ValueError, np.linalg.LinAlgError) as error:
        raise ValueError(f'NUMERICAL_UNRESOLVED: {name}: {error}') from error
    if not math.isfinite(condition) or condition*np.finfo(float).eps > _CONDITION_BUDGET:
        raise ValueError(f'NUMERICAL_UNRESOLVED: {name} condition exceeds reference policy')
    return A


def _solve(A: Array, B: Array, records: list[JsonObject], *, right: bool = False) -> Array:
    A = _resolved_matrix(A, 'solve coefficient')
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            X = np.linalg.solve(A.T, B.T).T if right else np.linalg.solve(A, B)
            residual = X @ A-B if right else A @ X-B
            scale = np.linalg.norm(A)*np.linalg.norm(X)+np.linalg.norm(B)
            if not np.isfinite(scale):
                raise ValueError('NUMERICAL_UNRESOLVED: nonfinite solve diagnostic scale')
            relative = float(np.linalg.norm(residual)/scale) if scale else 0.
    except (np.linalg.LinAlgError, FloatingPointError) as error:
        raise ValueError('NUMERICAL_UNRESOLVED: solve failed') from error
    if not np.all(np.isfinite(X)) or not math.isfinite(relative) or relative > _RESIDUAL_BUDGET:
        raise ValueError('NUMERICAL_UNRESOLVED: solve backward residual exceeds policy')
    records.append({'side': 'right' if right else 'left',
                    'condition': float(np.linalg.cond(A)), 'relative_residual': relative})
    return X


def directions(circuit: Circuit, snap: CircuitSnapshot, method_id: str) -> tuple[list[Array], JsonObject]:
    """Dense lift P^-1 G Q^-1 or one-metric A Q(W.T G)Q^-1.

    Gram realization uses R=A_suffix A_suffix.T and local H=A.T local_G.
    Solve backward errors and independent P F Q lift errors are diagnostic
    overhead. Context construction in snapshot is additionally charged by callers.
    Numerical failures raise ValueError with code NUMERICAL_UNRESOLVED.
    """
    if method_id not in ('dense_flow', 'one_metric_factor', 'one_metric_gram'):
        raise ValueError('unknown contextual method_id')
    _check_snapshot(circuit, snap)
    records: list[JsonObject] = []
    result, lift_errors = [], []
    dense = method_id == 'dense_flow'
    gram = method_id == 'one_metric_gram'
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            H = None if dense or gram else snap.W.T @ snap.global_grad
            target = snap.global_grad if dense else snap.W @ snap.W.T @ snap.global_grad
            for i, A in enumerate(circuit.factors):
                P, Q = snap.prefix[i], snap.suffix[i+1]
                if dense:
                    F = _solve(Q, _solve(P, snap.global_grad, records), records, right=True)
                elif gram:
                    R = Q @ Q.T
                    F = A @ _solve(R, R @ (A.T @ snap.local_grads[i]), records, right=True)
                else:
                    F = A @ _solve(Q, Q @ H, records, right=True)
                realized = P @ F @ Q
                error = float(np.linalg.norm(realized-target)/max(np.linalg.norm(target), np.finfo(float).tiny))
                if not np.all(np.isfinite(F)) or not math.isfinite(error) or error > _RESIDUAL_BUDGET:
                    raise ValueError('NUMERICAL_UNRESOLVED: independent lift residual exceeds policy')
                result.append(F)
                lift_errors.append(error)
    except (FloatingPointError, np.linalg.LinAlgError) as error:
        raise ValueError('NUMERICAL_UNRESOLVED: context arithmetic failed') from error
    depth = len(result)
    access = (['prefix_factors', 'suffix_factors', 'global_gradient'] if dense else
              ['factor', 'local_gradient', 'suffix_gram'] if gram else
              ['factor', 'suffix_factors', 'global_product', 'global_gradient'])
    return result, {
        'schema_version': 1, 'method_id': method_id, 'status': 'SUCCESS_NARROW',
        'category': 'contextual_exact_control', 'candidate_eligible': False,
        'direction_convention': 'unweighted_positive', 'information_access': access,
        'update_information_access': access,
        'diagnostic_information_access': ['factors', 'prefix_factors', 'suffix_factors', 'global_product', 'global_gradient', 'local_gradients'],
        'solve_residuals': records, 'lift_relative_residuals': lift_errors,
        'numerical_policy': {'condition_times_eps_limit': _CONDITION_BUDGET,
                             'relative_residual_limit': _RESIDUAL_BUDGET},
        'arithmetic_cost': {'dense_products': 0 if dense else 4*depth if gram else 1+2*depth,
                            'dense_solves': 2*depth if dense else depth,
                            'matrix_exponentials': 0, 'workspace_order': 'depth*n^2',
                            'arithmetic_order': 'depth*n^3'},
        'diagnostic_overhead': {
            'dense_products': 2*depth+len(records)+(0 if dense else 2),
            'solve_residual_dense_products': len(records),
            'independent_lift_dense_products': 2*depth,
            'oracle_target_dense_products': 0 if dense else 2,
            'operations': ['finite checks', 'slogdet', 'condition SVDs',
                           'solve backward residuals', 'independent lift residuals'],
            'context_setup': 'snapshot prefix/suffix/global/local-gradient construction charged separately; Gram construction included in arithmetic_cost',
            'metric_maintenance': 'Gram recomputed on each call; rebuild snapshot after every rewrite'},
    }


def update_directions(circuit: Circuit, snap: CircuitSnapshot, method_id: str) -> list[Array]:
    """Update arithmetic only, after ``directions`` admits this immutable snapshot.

    No condition SVD or independent residual oracle is hidden in this boundary.
    The runner separately validates this result against the diagnostic route.
    """
    if method_id not in ('dense_flow', 'one_metric_factor', 'one_metric_gram'):
        raise ValueError('unknown contextual method_id')
    _check_snapshot(circuit, snap)
    result=[]
    with np.errstate(over='raise', invalid='raise', divide='raise'):
        H = snap.W.T @ snap.global_grad if method_id == 'one_metric_factor' else None
        for i,A in enumerate(circuit.factors):
            P,Q=snap.prefix[i],snap.suffix[i+1]
            if method_id == 'dense_flow':
                F=np.linalg.solve(Q.T,np.linalg.solve(P,snap.global_grad).T).T
            elif method_id == 'one_metric_gram':
                R=Q@Q.T
                F=A@np.linalg.solve(R.T,(R@(A.T@snap.local_grads[i])).T).T
            else:
                F=A@np.linalg.solve(Q.T,(Q@H).T).T
            if not np.isfinite(F).all(): raise ValueError('NUMERICAL_UNRESOLVED: nonfinite context update')
            result.append(F)
    return result
