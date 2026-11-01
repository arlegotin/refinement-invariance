"""Version-one frozen population and stateless PCG64 streams.

Each suite draws one independent case per stratum. Masses, methods, and timing
repeat that case; they never select new base data or reject inconvenient cases.
"""
from dataclasses import dataclass, fields
import copy
import json
import math

import numpy as np

from .circuits import Array, JsonObject, _matrix

MASTER_SEED = 20261031
SEED_NAMESPACE = {'development': 1, 'pilot': 2, 'confirmatory': 3, 'robustness': 4,
                  'timing_order': 5, 'trajectories': 6, 'bootstrap': 7}
DIMENSIONS = (2, 8, 32)
REGIMES = ('independent_factors', 'independent_product_split')
CONDITIONS = (1., 2., 10.)
GRADIENT_FAMILIES = ('dense', 'symmetric', 'skew', 'trace', 'nilpotent_rank_one')
MASS_FRACTIONS = (.1, .5, .9)
# Zero is the base-data stream. Extra streams must be prospectively allocated.
STREAM_IDS = {'base_data': 0}


def _seed_word(value: object, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value < 2**32:
        raise ValueError(f'{name}: seed words must be integers in [0, 2**32)')
    return value


def _phase(value: str) -> str:
    value = 'robustness' if value == 'stress' else value
    if not isinstance(value, str) or value not in SEED_NAMESPACE:
        raise ValueError('unknown seed namespace or phase')
    return value


def child_rng(namespace: str, *, run_id: int, replication_id: int, phase: str,
              suite_id: int = 0, stratum_id: int = 0, data_repetition_id: int = 0,
              repetition_id: int = 0, mass_id: int | None = None,
              stream_id: int = 0) -> tuple[np.random.Generator, list[int]]:
    """Blueprint §10.1 word order; None is the mass-independent base slot."""
    namespace, phase = _phase(namespace), _phase(phase)
    if mass_id is not None:
        _seed_word(mass_id, 'mass_id')
    mass_slot = 0 if mass_id is None else 1+mass_id
    words = [MASTER_SEED, SEED_NAMESPACE[namespace], run_id, replication_id,
             SEED_NAMESPACE[phase], suite_id, stratum_id, data_repetition_id,
             repetition_id, mass_slot, stream_id]
    for value in words:
        _seed_word(value, 'seed word')
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(words))), words


def main_strata() -> tuple[JsonObject, ...]:
    """Fresh JSON objects, ordered dimension/regime/condition pair/family."""
    strata = []
    for n in DIMENSIONS:
        for regime in REGIMES:
            for first in CONDITIONS:
                for second in CONDITIONS:
                    for family in GRADIENT_FAMILIES:
                        strata.append(dict(schema_version=1, stratum_id=len(strata), n=n,
                                           regime=regime, prescribed_condition_pair=[first, second],
                                           gradient_family=family, weight=1/270))
    return tuple(strata)


def population_manifest() -> JsonObject:
    """Explicit frozen enumeration and weights, persisted alongside configs."""
    return dict(schema_version=1, name='main_v1', generator_version=1,
                seed_derivation_version=1, master_seed=MASTER_SEED,
                rng_bit_generator='PCG64', namespace_map=dict(SEED_NAMESPACE),
                dimension_map={str(i): n for i, n in enumerate(DIMENSIONS)},
                regime_map={str(i): r for i, r in enumerate(REGIMES)},
                condition_map={str(i): k for i, k in enumerate(CONDITIONS)},
                gradient_family_map={str(i): f for i, f in enumerate(GRADIENT_FAMILIES)},
                mass_map={str(i): t for i, t in enumerate(MASS_FRACTIONS)},
                mass_weights=[1/3]*3, stream_map=dict(STREAM_IDS), strata=list(main_strata()),
                base_case_count=270, case_mass_count=810, independent_unit='suite_id',
                aggregation='equal mass means within case, equal case means within stratum, equal strata',
                rejection_policy='zero gradient norms redraw with count; no method or derived-condition rejection')


def _orientation(rng: np.random.Generator, n: int) -> Array:
    q, r = np.linalg.qr(rng.normal(size=(n, n)))
    signs = np.sign(np.diag(r))
    signs[signs == 0] = 1.
    return q*signs


def _conditioned(rng: np.random.Generator, n: int, kappa: float) -> Array:
    # Draw order is part of generator version 1: U, V, interior logs,
    # permutation (kappa>1 only), log scale. No determinant sign restriction.
    u, v = _orientation(rng, n), _orientation(rng, n)
    if kappa == 1:
        logs = np.zeros(n)
    else:
        endpoint = math.log(kappa)/2
        logs = np.concatenate(([-endpoint, endpoint], rng.uniform(-endpoint, endpoint, n-2)))
        logs = rng.permutation(logs)
    scale = math.exp(rng.uniform(math.log(.5), math.log(2.)))
    return (u*(scale*np.exp(logs))) @ v.T


def _gradient(rng: np.random.Generator, n: int, family: str) -> tuple[Array, int]:
    redraws = 0
    while True:
        if family == 'trace':
            g = np.eye(n)/math.sqrt(n)
        elif family == 'nilpotent_rank_one':
            q = _orientation(rng, n)
            g = np.outer(q[:, 0], q[:, 1])
        else:
            z = rng.normal(size=(n, n))
            g = (z+z.T)/2 if family == 'symmetric' else (z-z.T)/2 if family == 'skew' else z
        norm = float(np.linalg.norm(g))
        if norm > 0 and math.isfinite(norm):
            return g/norm, redraws
        redraws += 1


@dataclass(frozen=True, eq=False)
class Case:
    case_id: str
    stratum_id: int
    data_repetition_id: int
    n: int
    regime: str
    gradient_family: str
    B: Array
    C: Array
    G: Array
    seed_material: tuple[int, ...]
    prescribed_condition_pair: tuple[float, float]
    realized_conditions: JsonObject
    singular_values: JsonObject
    norms: JsonObject
    gradient_zero_norm_redraws: int

    def __post_init__(self) -> None:
        _seed_word(self.stratum_id, 'stratum_id')
        _seed_word(self.data_repetition_id, 'data_repetition_id')
        _seed_word(self.n, 'n')
        _seed_word(self.gradient_zero_norm_redraws, 'gradient_zero_norm_redraws')
        if self.stratum_id >= 270:
            raise ValueError('stratum_id must identify a main stratum')
        stratum = main_strata()[self.stratum_id]
        if (self.n != stratum['n'] or self.regime != stratum['regime']
                or self.gradient_family != stratum['gradient_family']):
            raise ValueError('case metadata differs from its frozen stratum')
        if self.case_id != f's{self.stratum_id:03d}-d{self.data_repetition_id}':
            raise ValueError('case_id must identify stratum and data repetition')
        for name in ('B', 'C', 'G'):
            object.__setattr__(self, name, _matrix(getattr(self, name), name, (self.n, self.n),
                                                invertible=name != 'G'))
        words = tuple(self.seed_material)
        if len(words) != 11:
            raise ValueError('eleven seed words are required')
        for word in words:
            _seed_word(word, 'seed_material')
        if (words[1] != words[4] or words[1] not in (1, 2, 3, 4)):
            raise ValueError('case seeds require the same data namespace and phase')
        if words[0] != MASTER_SEED or words[6:10] != (self.stratum_id, self.data_repetition_id, 0, 0) or words[10] != 0:
            raise ValueError('case seed must be mass/method/timing independent')
        object.__setattr__(self, 'seed_material', words)
        pair = tuple(self.prescribed_condition_pair)
        if len(pair) != 2 or list(pair) != stratum['prescribed_condition_pair'] or any(isinstance(k, bool) for k in pair):
            raise ValueError('invalid prescribed conditions')
        object.__setattr__(self, 'prescribed_condition_pair', pair)
        for name in ('realized_conditions', 'singular_values', 'norms'):
            value = copy.deepcopy(getattr(self, name))
            if set(value) != {'B', 'C', 'W'}:
                raise ValueError(f'{name} must record B, C, W')
            json.dumps(value, allow_nan=False)
            for v in value.values():
                numbers = v if name == 'singular_values' else [v]
                if not isinstance(numbers, list) or (name == 'singular_values' and len(numbers) != self.n):
                    raise ValueError('one singular value per dimension is required')
                if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)
                       or x <= 0 for x in numbers):
                    raise ValueError('condition, singular-value and norm metadata must be finite and positive')
                if name == 'realized_conditions' and v < 1:
                    raise ValueError('condition numbers must be at least one')
                if name == 'singular_values' and numbers != sorted(numbers, reverse=True):
                    raise ValueError('singular values must be in descending order')
            object.__setattr__(self, name, value)

    def to_json(self) -> JsonObject:
        result = {f.name: copy.deepcopy(getattr(self, f.name)) for f in fields(self)
                  if f.name not in ('B', 'C', 'G')}
        for name in ('B', 'C', 'G'):
            result[name] = getattr(self, name).tolist()
        result['seed_material'] = list(self.seed_material)
        result['prescribed_condition_pair'] = list(self.prescribed_condition_pair)
        return dict(schema_version=1, **result)

    @classmethod
    def from_json(cls, value: JsonObject) -> 'Case':
        expected = {f.name for f in fields(cls)} | {'schema_version'}
        if not isinstance(value, dict) or set(value) != expected or type(value['schema_version']) is not int or value['schema_version'] != 1:
            raise ValueError('Case requires exactly schema-version-one fields')
        return cls(**{name: value[name] for name in expected-{'schema_version'}})


def generate_case(stratum: JsonObject, *, run_id: int, replication_id: int, phase: str,
                  suite_id: int, data_repetition_id: int = 0) -> Case:
    """Draw once in the data phase; second regime samples W then S, solves C."""
    if not isinstance(stratum, dict):
        raise ValueError('stratum must be a frozen main stratum')
    sid = _seed_word(stratum.get('stratum_id'), 'stratum_id')
    if sid >= 270 or stratum != main_strata()[sid]:
        raise ValueError('stratum differs from frozen main population')
    phase = _phase(phase)
    if phase not in ('development', 'pilot', 'confirmatory', 'robustness'):
        raise ValueError('base cases require a data phase')
    rng, words = child_rng(phase, run_id=run_id, replication_id=replication_id, phase=phase,
                           suite_id=suite_id, stratum_id=sid, data_repetition_id=data_repetition_id)
    n, family = stratum['n'], stratum['gradient_family']
    first, second = [_conditioned(rng, n, k) for k in stratum['prescribed_condition_pair']]
    if stratum['regime'] == 'independent_factors':
        B, C = first, second
        W = B @ C
    else:
        W, B = first, second
        C = np.linalg.solve(B, W)
    G, redraws = _gradient(rng, n, family)
    matrices = dict(B=B, C=C, W=B @ C)
    singular = {name: np.linalg.svd(a, compute_uv=False).tolist() for name, a in matrices.items()}
    realized = {name: values[0]/values[-1] for name, values in singular.items()}
    norms = {name: float(np.linalg.norm(a)) for name, a in matrices.items()}
    return Case(f's{sid:03d}-d{data_repetition_id}', sid, data_repetition_id, n,
                stratum['regime'], family, B, C, G, tuple(words),
                tuple(stratum['prescribed_condition_pair']), realized, singular, norms, redraws)


# Task12 public names are lazy: trajectory configuration imports the legacy
# seed constants above, while legacy case generation remains independent.
_TRAJECTORY_EXPORTS = frozenset({
    'RegressionTask','BatchView','RegressionCase','trajectory_population_manifest',
    'trajectory_seed_manifest','trajectory_rng','generate_regression_task',
    'generate_regression_case','regression_loss','regression_loss_grad',
    'population_risk','population_excess_risk','target_signal',
})


def __getattr__(name):
    if name in _TRAJECTORY_EXPORTS:
        from . import trajectory_tasks
        return getattr(trajectory_tasks,name)
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
