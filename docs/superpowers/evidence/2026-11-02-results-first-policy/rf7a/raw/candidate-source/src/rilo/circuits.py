"""Real float64 circuit algebra with immutable old-gradient snapshots.

Factors are ordered left to right. Local directions are unweighted positive F;
only ``represented_velocity`` applies the negative sign and positional mass.
"""

from dataclasses import dataclass
import math
from numbers import Integral

import numpy as np
from numpy.typing import NDArray

Array = NDArray[np.float64]
JsonObject = dict[str, object]

# Permit floating-point summation roundoff, never repair or normalize masses.
_MASS_RTOL, _MASS_ATOL = 1e-12, 1e-15
# merge_gates has no policy arguments: use the specified small-fixture policy.
_MERGE_RTOL, _MERGE_ATOL = 1e-11, 1e-13


def _copy_array(value: Array, name: str) -> Array:
    if np.iscomplexobj(value):
        raise ValueError(f"{name} must be real")
    try:
        result = np.array(value, dtype=np.float64, copy=True)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{name} must be a float64 array") from error
    if not np.all(np.isfinite(result)):
        raise ValueError(f"{name} must be finite")
    result.setflags(write=False)
    return result


def _matrix(value: Array, name: str, shape: tuple[int, int] | None = None,
            *, invertible: bool = False) -> Array:
    result = _copy_array(value, name)
    if result.ndim != 2 or result.shape[0] == 0 or result.shape[0] != result.shape[1]:
        raise ValueError(f"{name} must be a nonempty square matrix")
    if shape is not None and result.shape != shape:
        raise ValueError(f"{name} has incompatible shape")
    # slogdet avoids determinant underflow and imposes no condition-number cutoff.
    if invertible and np.linalg.slogdet(result)[0] == 0:
        raise ValueError(f"{name} must be invertible")
    return result


@dataclass(frozen=True, eq=False)
class Circuit:
    """Copied factors and positive masses, stored as read-only owned arrays.

    The input factor list is stored as a tuple so later list edits cannot alter
    a validated circuit. Unit mass is checked with rtol=1e-12, atol=1e-15.
    """

    factors: list[Array]
    masses: Array

    def __post_init__(self) -> None:
        if not self.factors:
            raise ValueError("a circuit must contain at least one factor")
        factors = tuple(_matrix(A, f"factor {i}", invertible=True)
                        for i, A in enumerate(self.factors))
        if any(A.shape != factors[0].shape for A in factors):
            raise ValueError("all factors must have the same shape")
        masses = _copy_array(self.masses, "masses")
        if masses.shape != (len(factors),) or np.any(masses <= 0):
            raise ValueError("one strictly positive mass is required per factor")
        try:
            total_mass = math.fsum(masses)
        except OverflowError as error:
            raise ValueError("masses must sum to one") from error
        if not math.isclose(total_mass, 1., rel_tol=_MASS_RTOL, abs_tol=_MASS_ATOL):
            raise ValueError("masses must sum to one")
        object.__setattr__(self, "factors", factors)
        object.__setattr__(self, "masses", masses)


@dataclass(frozen=True, eq=False)
class CircuitSnapshot:
    """Isolated, read-only copies used by all simultaneous trial updates."""

    W: Array
    prefix: tuple[Array, ...]
    suffix: tuple[Array, ...]
    global_grad: Array
    local_grads: tuple[Array, ...]

    def __post_init__(self) -> None:
        W = _matrix(self.W, "W")
        object.__setattr__(self, "W", W)
        object.__setattr__(self, "global_grad", _matrix(self.global_grad, "G", W.shape))
        for name in ("prefix", "suffix", "local_grads"):
            arrays = tuple(_matrix(A, name, W.shape) for A in getattr(self, name))
            object.__setattr__(self, name, arrays)
        depth = len(self.local_grads)
        if depth == 0 or len(self.prefix) != depth+1 or len(self.suffix) != depth+1:
            raise ValueError("snapshot cache lengths must match the circuit depth")


def snapshot(circuit: Circuit, G: Array) -> CircuitSnapshot:
    """Build each prefix/suffix once and evaluate P_i.T @ G @ Q_i.T."""
    G = _matrix(G, "G", circuit.factors[0].shape)
    depth = len(circuit.factors)
    prefix = [np.eye(G.shape[0], dtype=np.float64)]
    suffix = [None] * depth + [np.eye(G.shape[0], dtype=np.float64)]
    try:
        with np.errstate(over="raise", invalid="raise"):
            for A in circuit.factors:
                prefix.append(prefix[-1] @ A)
            for i in range(depth-1, -1, -1):
                suffix[i] = circuit.factors[i] @ suffix[i+1]
            local_grads = [prefix[i].T @ G @ suffix[i+1].T for i in range(depth)]
    except FloatingPointError as error:
        raise ValueError("snapshot arithmetic produced a nonfinite result") from error
    return CircuitSnapshot(prefix[-1], tuple(prefix), tuple(suffix), G, tuple(local_grads))


def represented_velocity(circuit: Circuit, snap: CircuitSnapshot, directions: list[Array]) -> Array:
    """Return -sum_i m_i P_i F_i Q_i from one old-gradient snapshot."""
    depth = len(circuit.factors)
    shape = circuit.factors[0].shape
    if len(directions) != depth or len(snap.local_grads) != depth or snap.W.shape != shape:
        raise ValueError("directions and snapshot must match the circuit")
    velocity = np.zeros(shape, dtype=np.float64)
    try:
        with np.errstate(over="raise", invalid="raise"):
            for i, direction in enumerate(directions):
                F = _matrix(direction, f"direction {i}", shape)
                velocity -= circuit.masses[i] * (snap.prefix[i] @ F @ snap.suffix[i+1])
    except FloatingPointError as error:
        raise ValueError("velocity arithmetic produced a nonfinite result") from error
    return velocity


def _index(index: int, limit: int) -> int:
    if isinstance(index, (bool, np.bool_)) or not isinstance(index, Integral) or not 0 <= index < limit:
        raise ValueError("rewrite index is outside the admissible range")
    return int(index)


def _tolerance(value: float, name: str) -> float:
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{name} must be finite and nonnegative") from error
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and nonnegative")
    return value


def _product(circuit: Circuit) -> Array:
    W = np.eye(circuit.factors[0].shape[0], dtype=np.float64)
    try:
        with np.errstate(over="raise", invalid="raise"):
            for A in circuit.factors:
                W = W @ A
    except FloatingPointError as error:
        raise ValueError("rewrite product arithmetic produced a nonfinite result") from error
    return W


def _errors(before: Array, after: Array) -> JsonObject:
    absolute = float(np.linalg.norm(after-before))
    scaled = absolute / max(1., float(np.linalg.norm(before)), float(np.linalg.norm(after)))
    if not math.isfinite(absolute) or not math.isfinite(scaled):
        raise ValueError("rewrite error diagnostics are nonfinite")
    return {"absolute": absolute, "scaled": scaled}


def _event(operation: str, before: Circuit, after: Circuit, index: int,
           rtol: float, atol: float) -> JsonObject:
    old_W, new_W = _product(before), _product(after)
    if not np.allclose(new_W, old_W, rtol=rtol, atol=atol):
        raise ValueError("rewrite does not preserve the global product under the numerical policy")
    return {
        "schema_version": 1, "operation": operation, "index": index,
        "depth_before": len(before.factors), "depth_after": len(after.factors),
        "masses_before": before.masses.tolist(), "masses_after": after.masses.tolist(),
        "total_mass_before": math.fsum(before.masses),
        "total_mass_after": math.fsum(after.masses),
        "rtol": rtol, "atol": atol, "product_error": _errors(old_W, new_W),
    }


def split_gate(circuit: Circuit, index: int, B: Array, C: Array, t: float, *,
               rtol: float, atol: float) -> tuple[Circuit, JsonObject]:
    """Replace A by B,C with masses m*t,m*(1-t), preserving the source."""
    index = _index(index, len(circuit.factors))
    rtol, atol = _tolerance(rtol, "rtol"), _tolerance(atol, "atol")
    try:
        t = float(t)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("t must lie strictly between zero and one") from error
    if not 0 < t < 1:
        raise ValueError("t must lie strictly between zero and one")
    old = circuit.factors[index]
    B, C = _matrix(B, "B", old.shape, invertible=True), _matrix(C, "C", old.shape, invertible=True)
    try:
        with np.errstate(over="raise", invalid="raise"):
            product = B @ C
    except FloatingPointError as error:
        raise ValueError("split product arithmetic produced a nonfinite result") from error
    if not np.allclose(product, old, rtol=rtol, atol=atol):
        raise ValueError("B @ C must equal the old gate under the supplied numerical policy")
    mass = circuit.masses[index]
    factors = list(circuit.factors[:index]) + [B, C] + list(circuit.factors[index+1:])
    masses = np.concatenate((circuit.masses[:index], [mass*t, mass*(1-t)], circuit.masses[index+1:]))
    refined = Circuit(factors, masses)
    event = _event("split", circuit, refined, index, rtol, atol)
    event.update({"t": t, "gate_error": _errors(old, product)})
    return refined, event


def merge_gates(circuit: Circuit, index: int) -> tuple[Circuit, JsonObject]:
    """Merge adjacent factors and add masses under the small-fixture policy."""
    index = _index(index, len(circuit.factors)-1)
    try:
        with np.errstate(over="raise", invalid="raise"):
            merged_factor = circuit.factors[index] @ circuit.factors[index+1]
    except FloatingPointError as error:
        raise ValueError("merge arithmetic produced a nonfinite result") from error
    factors = list(circuit.factors[:index]) + [merged_factor] + list(circuit.factors[index+2:])
    masses = np.concatenate((circuit.masses[:index], [sum(circuit.masses[index:index+2])], circuit.masses[index+2:]))
    merged = Circuit(factors, masses)
    return merged, _event("merge", circuit, merged, index, _MERGE_RTOL, _MERGE_ATOL)
