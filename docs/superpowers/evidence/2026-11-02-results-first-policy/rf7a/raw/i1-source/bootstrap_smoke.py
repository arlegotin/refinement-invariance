#!/usr/bin/env python3
"""Independent verbatim blueprint sections 5.3–5.4; no rilo imports.

The source mathematics/notebook attribution is in THIRD_PARTY_NOTICES.md.
Run with the pinned CPU environment before the package diagnostics.
"""

import numpy as np
from scipy.linalg import expm, solve

def gd(A, G):
    return G.copy()

def left_metric(A, G):
    return A @ (A.T @ G)

def right_metric(A, G):
    return (G @ A.T) @ A

def symmetric_metric(A, G):
    return 0.5 * (left_metric(A, G) + right_metric(A, G))

def mixed_metric(A, G, weights):
    alpha, beta, gamma = np.asarray(weights, dtype=float)
    assert min(alpha, beta, gamma) >= 0
    assert np.isclose(alpha + beta + gamma, 1.0)
    return alpha * G + beta * left_metric(A, G) + gamma * right_metric(A, G)

def scalar_normalized(rule, A, G):
    scale = np.sum(A * A) / A.shape[0]
    if not np.isfinite(scale) or scale <= 0:
        raise FloatingPointError("Invalid scale; do not silently damp.")
    return rule(A, G) / scale

def trace_K(H):
    n = H.shape[0]
    previous = np.eye(n, dtype=H.dtype)
    answer = np.zeros_like(H)
    traces = []
    for k in range(1, n + 1):
        current = previous @ H
        p = np.trace(current)
        answer += p * previous.T
        traces.append(p)
        previous = current
    if not np.isfinite(answer).all():
        raise FloatingPointError("Trace polynomial overflow.")
    return answer, np.asarray(traces)

def trace_rule(A, G):
    return A @ trace_K(A.T @ G)[0]

def refinement_residual(rule, B, C, G, t=0.5):
    parent = rule(B @ C, G)
    split = t * rule(B, G @ C.T) @ C
    split += (1 - t) * B @ rule(C, B.T @ G)
    return parent - split

def right_solve(X, Q):
    # Returns X @ inv(Q), without explicitly constructing inv(Q).
    return solve(Q.T, X.T, assume_a="gen").T

def contextual_dense_direction(P, G, Q):
    return right_solve(solve(P, G, assume_a="gen"), Q)

def compatible_exponential_step(A, local_G, mass, eta):
    # All inputs must come from the same OLD circuit snapshot.
    return A @ expm(-eta * mass * trace_K(A.T @ local_G)[0])


def smoke():
    I = np.eye(2)
    N = np.array([[0., 1.], [0., 0.]])
    assert np.array_equal(trace_rule(I, N), np.zeros((2, 2)))

    eta = 0.1
    T = I - N
    old_loss = 0.5 * np.sum((I - T) ** 2)
    new_loss = 0.5 * np.sum((I - eta * N - T) ** 2)
    assert old_loss == 0.5
    assert abs(new_loss - 0.405) < 1e-14

    for kappa in (1., 2., 10., 100.):
        A = np.diag([1., 1. / kappa])
        bound = (1. - kappa ** -2) / 4.
        gaps = [
            np.linalg.norm(refinement_residual(symmetric_metric, A, I, N)),
            np.linalg.norm(refinement_residual(symmetric_metric, I, A, N)),
        ]
        assert abs(max(gaps) - bound) < 1e-13

    B = np.diag([1., 2.])
    C = np.diag([2., 1.])
    assert np.linalg.norm(refinement_residual(gd, B, C, N)) == 0.
    assert abs(np.linalg.norm(
        refinement_residual(symmetric_metric, B, C, N)) - 1.5) < 1e-14

    rng = np.random.default_rng(20261031)
    for n in (2, 3, 5):
        A = np.eye(n) + 0.1 * rng.normal(size=(n, n))
        B = np.eye(n) + 0.1 * rng.normal(size=(n, n))
        G = 0.1 * rng.normal(size=(n, n))
        W = A @ B
        H = W.T @ G
        K, p = trace_K(H)
        assert np.allclose(np.sum(G * (W @ K)), np.sum(p*p),
                           rtol=1e-11, atol=1e-13)
        Ap = compatible_exponential_step(A, G @ B.T, .3, .07)
        Bp = compatible_exponential_step(B, A.T @ G, .7, .07)
        assert np.allclose(Ap @ Bp, W @ expm(-.07 * K),
                           rtol=1e-11, atol=1e-13)
        Fa = contextual_dense_direction(np.eye(n), G, B)
        Fb = contextual_dense_direction(A, G, np.eye(n))
        assert np.allclose(.3 * Fa @ B + .7 * A @ Fb, G,
                           rtol=1e-11, atol=1e-13)
    return {"smoke": "passed"}


if __name__ == "__main__":
    import json

    print(json.dumps(smoke(), allow_nan=False))
