"""Failure-aware positive-direction measurements and one-suite summaries.

Null metrics retain their status/reason. Suite aggregation never promotes a
method's successful subset to an unconditional primary observation.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, fields
import json
import math

import numpy as np

from .circuits import Array, JsonObject
from .generators import _seed_word

FAILURE_CODES = ('IMPLEMENTATION_INVALID', 'NUMERICAL_UNRESOLVED', 'PROXY_INADEQUATE',
                 'RESOURCE_BLOCKED', 'HYPOTHESIS_REJECTED', 'NO_ADVANTAGE',
                 'INCONCLUSIVE', 'SUCCESS_NARROW')
STATUSES = ('ok', 'stall', 'partial_stall', 'zero_gradient', 'ascent',
            'numerical_unresolved', 'implementation_invalid', 'resource_blocked',
            'solve_failure', 'failure')
ROW_KEY_FIELDS = ('run_id', 'replication_id', 'phase', 'suite_id', 'case_id', 'method_id', 'mass_id')
DIAGNOSTIC_FIELDS = ('residual_absolute', 'residual_gradient_scaled', 'parent_norm', 'split_norm',
                     'parent_pairing', 'split_pairing', 'parent_cosine', 'split_cosine',
                     'parent_gain', 'split_gain', 'parent_speed', 'split_speed', 'angle',
                     'dissipation_difference')


@dataclass(frozen=True)
class Measurement:
    status: str
    gradient_norm: float | None = None
    parent_norm: float | None = None
    split_norm: float | None = None
    residual_absolute: float | None = None
    residual_gradient_scaled: float | None = None
    residual_relative: float | None = None
    parent_pairing: float | None = None
    split_pairing: float | None = None
    parent_cosine: float | None = None
    split_cosine: float | None = None
    parent_gain: float | None = None
    split_gain: float | None = None
    parent_speed: float | None = None
    split_speed: float | None = None
    angle: float | None = None
    dissipation_difference: float | None = None
    parent_pairing_uncertainty: float | None = None
    split_pairing_uncertainty: float | None = None
    failure_code: str | None = None
    failure_reason: str | None = None

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError('unknown measurement status')
        if self.failure_code is not None and self.failure_code not in FAILURE_CODES:
            raise ValueError('unknown failure code')
        if self.failure_reason is not None and not isinstance(self.failure_reason, str):
            raise ValueError('failure_reason must be text or null')
        for f in fields(self):
            if f.name not in ('status', 'failure_code', 'failure_reason'):
                v = getattr(self, f.name)
                if v is not None and (isinstance(v, bool) or not isinstance(v, (float, int)) or not math.isfinite(v)):
                    raise ValueError(f'{f.name} must be a finite number or null')
        if self.residual_relative is not None and not 0 <= self.residual_relative <= 2:
            raise ValueError('relative residual must lie in [0,2]')
        if self.status == 'stall' and self.residual_relative is not None:
            raise ValueError('stalls cannot have a relative residual')
        for name in ('gradient_norm', 'parent_norm', 'split_norm', 'residual_absolute',
                     'residual_gradient_scaled', 'parent_speed', 'split_speed',
                     'parent_pairing_uncertainty', 'split_pairing_uncertainty'):
            if getattr(self, name) is not None and getattr(self, name) < 0:
                raise ValueError(f'{name} must be nonnegative')
        for name in ('parent_cosine', 'split_cosine'):
            if getattr(self, name) is not None and not -1 <= getattr(self, name) <= 1:
                raise ValueError('cosines must be in [-1,1]')
        if self.angle is not None and not 0 <= self.angle <= math.pi:
            raise ValueError('angle must be in [0,pi] radians')
        if self.status == 'ok' and (self.residual_relative is None or self.gradient_norm is None
                                   or self.gradient_norm <= 0):
            raise ValueError('ok measurements require a relative residual and positive gradient')
        if self.status == 'numerical_unresolved' and (self.failure_code != 'NUMERICAL_UNRESOLVED'
                                                     or not self.failure_reason):
            raise ValueError('unresolved measurements require a code and reason')

    def to_json(self) -> JsonObject:
        return dict(schema_version=1, **{f.name: getattr(self, f.name) for f in fields(self)})

    @classmethod
    def from_json(cls, value: JsonObject) -> 'Measurement':
        expected = {f.name for f in fields(cls)} | {'schema_version'}
        if not isinstance(value, dict) or set(value) != expected or type(value['schema_version']) is not int or value['schema_version'] != 1:
            raise ValueError('Measurement requires exactly schema-version-one fields')
        return cls(**{name: value[name] for name in expected-{'schema_version'}})


def _input(value: Array, name: str, shape: tuple | None = None) -> Array:
    if np.iscomplexobj(value):
        raise ValueError(f'{name} must be real')
    try:
        value = np.asarray(value, dtype=np.float64)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f'{name} must be a real matrix') from error
    if value.ndim != 2 or not value.shape[0] or value.shape[0] != value.shape[1] or (shape is not None and value.shape != shape):
        raise ValueError(f'{name} must have the common nonempty square shape')
    return value


@np.errstate(over='ignore', invalid='ignore', divide='ignore', under='ignore')
def measure(G: Array, parent: Array, split: Array) -> Measurement:
    """Measure unweighted positive output directions; angle is in radians.

    Scaled norms avoid false stalls from squaring tiny float64 directions.
    Ascent is certified only beyond 16*eps*number_of_entries*||G||*||V||;
    record this conservative arithmetic guard rather than clipping pairings.
    This guard is a diagnostic, not the condition-aware equality policy.
    """
    G = _input(G, 'G')
    parent, split = _input(parent, 'parent', G.shape), _input(split, 'split', G.shape)
    values = {}
    unresolved = []

    def number(name, v):
        with np.errstate(over='ignore', under='ignore'):
            x = float(v)
        if not math.isfinite(x) or (x == 0 and v != 0):
            unresolved.append(f'{name} cannot be represented in float64')
            values[name] = None
        else:
            values[name] = x

    def quotient(name, numerator, *denominators, maximum=None):
        # Keep powers of two separate: even a representable final quotient can
        # have an overflowing norm product or an underflowing squared norm.
        if numerator == 0 or not math.isfinite(numerator):
            number(name, numerator)
            return
        mantissa, exponent = math.frexp(numerator)
        for denominator in denominators:
            fraction, power = math.frexp(denominator)
            mantissa /= fraction
            exponent -= power
        try:
            value = math.ldexp(mantissa, exponent)
        except OverflowError:
            number(name, math.inf)
            return
        if value == 0:
            unresolved.append(f'{name} underflowed outside float64 range')
            values[name] = None
            return
        number(name, min(maximum, max(0., value)) if maximum is not None else value)

    def norm(a):
        scale = np.max(np.abs(a))
        return scale*np.sqrt(np.sum((a/scale)**2)) if scale else np.float64(0)

    g = G.astype(np.float64) if np.isfinite(G).all() else None
    gn = norm(g) if g is not None else None
    if gn is not None:
        number('gradient_norm', gn)
        if not math.isfinite(gn):
            gn = None
    else:
        unresolved.append('G contains nonfinite values')
    arrays, norms, pairings = {}, {}, {}
    for name, a in (('parent', parent), ('split', split)):
        if not np.isfinite(a).all():
            unresolved.append(f'{name} contains nonfinite values')
            continue
        a = a.astype(np.float64)
        an = norm(a)
        number(f'{name}_norm', an)
        if not math.isfinite(an):
            continue
        arrays[name], norms[name] = a, an
        if gn is not None:
            try:
                with np.errstate(over='raise', invalid='raise', under='raise'):
                    pairing = np.sum(g*a, dtype=np.float64)
                pairings[name] = pairing
                number(f'{name}_pairing', pairing)
            except FloatingPointError:
                pairing = None
                unresolved.append(f'{name} pairing overflowed or underflowed')
            uncertainty = 16*np.finfo(np.float64).eps*G.size*gn*an
            number(f'{name}_pairing_uncertainty', uncertainty)
            if gn > 0:
                if pairing is not None:
                    quotient(f'{name}_gain', pairing, gn, gn)
                quotient(f'{name}_speed', an, gn)
                if an > 0:
                    number(f'{name}_cosine', np.clip(np.sum((g/gn)*(a/an)), -1, 1))
    if len(arrays) == 2:
        pn, sn = norms['parent'], norms['split']
        defect = norm(arrays['parent']-arrays['split'])
        number('residual_absolute', defect)
        scale = max(pn, sn)
        if scale > 0:
            quotient('residual_relative', defect, scale, .5*(pn/scale+sn/scale), maximum=2.)
        if gn is not None and gn > 0:
            quotient('residual_gradient_scaled', defect, gn)
        if pn > 0 and sn > 0:
            cosine = np.clip(np.sum((arrays['parent']/pn)*(arrays['split']/sn)), -1, 1)
            number('angle', np.arccos(cosine))
        if len(pairings) == 2:
            number('dissipation_difference', pairings['parent']-pairings['split'])
    if unresolved:
        return Measurement('numerical_unresolved', **values, failure_code='NUMERICAL_UNRESOLVED',
                           failure_reason='; '.join(unresolved))
    if gn == 0:
        return Measurement('zero_gradient', **values, failure_reason='zero-gradient fixture excluded from positive-gradient aggregates')
    if norms['parent'] == 0 and norms['split'] == 0:
        return Measurement('stall', **values, failure_reason='both directions zero at nonzero gradient')
    if any(pairings[name] < -16*np.finfo(np.float64).eps*G.size*gn*norms[name] for name in pairings):
        return Measurement('ascent', **values, failure_reason='negative positive-direction pairing beyond arithmetic guard')
    if norms['parent'] == 0 or norms['split'] == 0:
        return Measurement('partial_stall', **values, failure_reason='one direction zero at nonzero gradient')
    return Measurement('ok', **values)


def _row_key(row: JsonObject) -> tuple:
    try:
        key = tuple(row[name] for name in ROW_KEY_FIELDS)
    except KeyError as error:
        raise ValueError('row missing required key') from error
    for i in (0, 1, 3, 6):
        _seed_word(key[i], ROW_KEY_FIELDS[i])
    if any(not isinstance(key[i], str) or not key[i] for i in (2, 4, 5)):
        raise ValueError('phase, case_id, method_id must be nonempty text')
    return key


def _weighted_mean(items):
    # Use the planned weights, returning the observed weight separately.
    weight = math.fsum(w for v, w in items if v is not None)
    mean = math.fsum(v*w for v, w in items if v is not None)/weight if weight else None
    return mean, weight


def aggregate_suite(rows: list[JsonObject], *, expected_keys: set[tuple]) -> JsonObject:
    """One suite observation, with separate method summaries and no row drops.

    Rows are flat JSON records with the seven ROW_KEY_FIELDS, stratum_id,
    data_repetition_id, gradient_norm, status, and residual_relative. Additional
    Measurement diagnostics are summarized separately for parent and split.
    expected_keys is the complete prospective row-key set for this suite.
    """
    if not isinstance(rows, list) or not rows or not isinstance(expected_keys, set) or not expected_keys:
        raise ValueError('a nonempty planned suite is required')
    seen, suites = set(), set()
    by_method = defaultdict(list)
    case_metadata, data_cases = {}, {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('rows must be JSON objects')
        try:
            json.dumps(row, allow_nan=False)
        except (ValueError, TypeError) as error:
            raise ValueError('rows must contain only finite JSON values') from error
        key = _row_key(row)
        if key in seen:
            raise ValueError('duplicate row key')
        seen.add(key)
        suites.add(key[:4])
        sid = _seed_word(row.get('stratum_id'), 'stratum_id')
        did = _seed_word(row.get('data_repetition_id'), 'data_repetition_id')
        metadata = (sid, did)
        if case_metadata.setdefault(key[4], metadata) != metadata:
            raise ValueError('case_id metadata differs between rows')
        if data_cases.setdefault(metadata, key[4]) != key[4]:
            raise ValueError('multiple case_ids identify the same stratum/data repetition')
        status, r = row.get('status'), row.get('residual_relative')
        if status not in STATUSES:
            raise ValueError('unknown or nonterminal row status')
        if row.get('failure_code') is not None and row['failure_code'] not in FAILURE_CODES:
            raise ValueError('unknown failure code')
        gn = row.get('gradient_norm')
        if gn is not None and (isinstance(gn, bool) or not isinstance(gn, (int, float)) or gn < 0):
            raise ValueError('gradient_norm must be nonnegative or null')
        if r is not None and (isinstance(r, bool) or not isinstance(r, (int, float)) or not 0 <= r <= 2):
            raise ValueError('residual_relative must be in [0,2] or null')
        if status == 'ok' and (r is None or gn is None or gn <= 0):
            raise ValueError('ok rows need a defined residual and positive gradient')
        if status == 'stall' and r is not None:
            raise ValueError('stall rows cannot claim zero residual')
        if status == 'zero_gradient' and gn != 0:
            raise ValueError('zero-gradient row must record zero gradient norm')
        by_method[key[5]].append(row)
    if seen != expected_keys:
        raise ValueError('row keys differ from the complete planned key set')
    if len(suites) != 1:
        raise ValueError('aggregate_suite accepts exactly one independent suite')
    # Every method must share the same prospective case/mass population.
    populations = [{(r['case_id'], r['mass_id']) for r in group} for group in by_method.values()]
    if any(pop != populations[0] for pop in populations):
        raise ValueError('method-specific case/mass populations are forbidden')
    joint_valid = set.intersection(*[{(r['case_id'], r['mass_id']) for r in group
                                     if r['status'] == 'ok'} for group in by_method.values()])
    methods = {}
    for method, group in sorted(by_method.items()):
        strata = defaultdict(lambda: defaultdict(list))
        for row in group:
            strata[row['stratum_id']][row['case_id']].append(row)
        weights = {}
        for cases in strata.values():
            for case_rows in cases.values():
                for row in case_rows:
                    weights[(row['case_id'], row['mass_id'])] = 1/(len(strata)*len(cases)*len(case_rows))
        def summarize(field, predicate=lambda r: True):
            items = []
            for row in group:
                value = row.get(field) if predicate(row) else None
                if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))):
                    raise ValueError(f'{field} must be numeric or null')
                items.append((value, weights[(row['case_id'], row['mass_id'])]))
            mean, weight = _weighted_mean(items)
            return dict(mean=mean, valid_weight=weight, defined_rows=sum(v is not None for v, w in items))
        positive = [r for r in group if r['status'] != 'zero_gradient']
        failures = [r for r in positive if r['status'] != 'ok']
        primary = summarize('residual_relative', lambda r: r['status'] == 'ok')
        conditional = summarize('residual_relative', lambda r: (r['case_id'], r['mass_id']) in joint_valid)
        eligible = not failures and bool(positive)
        methods[method] = dict(planned_rows=len(group), planned_cases=len({r['case_id'] for r in group}),
                               strata_count=len(strata), positive_gradient_rows=len(positive),
                               failure_rows=len(failures), failure_rate=len(failures)/len(group),
                               status_counts=dict(sorted(Counter(r['status'] for r in group).items())),
                               failure_code_counts=dict(sorted(Counter(r['failure_code'] for r in group if r.get('failure_code')).items())),
                               unqualified_comparison_eligible=eligible,
                               residual_relative_mean=primary['mean'] if eligible else None,
                               conditional_residual_relative_mean=conditional['mean'], valid_weight=conditional['valid_weight'],
                               diagnostics={name: summarize(name) for name in DIAGNOSTIC_FIELDS})
    run, replication, phase, suite = next(iter(suites))
    return dict(schema_version=1, run_id=run, replication_id=replication, phase=phase,
                suite_id=suite, independent_unit='suite_id', n_observations=1,
                planned_rows=len(rows), jointly_valid_rows_per_method=len(joint_valid), unqualified_comparison_eligible=all(m['unqualified_comparison_eligible'] for m in methods.values()),
                methods=methods)
