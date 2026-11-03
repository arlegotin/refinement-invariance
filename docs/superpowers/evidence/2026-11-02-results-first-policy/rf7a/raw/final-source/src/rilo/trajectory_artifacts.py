"""Immutable task/model/curve evidence and bounded paired-trajectory recovery.

References hash whole canonical envelopes. Only explicit curve tails are
followed; replay orphans are never glob-adopted. All evidence arrays live
outside checkpoint GC. SuiteStore supplies the run's single-writer ownership.
"""
from pathlib import Path

import numpy as np

from .artifacts import (IntegrityError, RowKey, SuiteStore, _atomic_write, _canonical, _digest,
    _envelope, _read, _schema, _safe_reference, _mkdir_durable, _publish_arrays, _merge_durability,
    _load_arrays, save_checkpoint, load_checkpoint)
from .trajectory_tasks import RegressionTask, RegressionCase
from .trajectory_state import (ARMS, SUCCESS, FAILURE, fields, integer, scalar,
    trajectory_provenance, trajectory_key, reference, terminal_status, validate_cost,
    validate_records, validate_diagnostics, pack_model_state, restore_model_state, model_product, validate_twin_state)


def _directory(root, name):
    path = Path(root)/name
    if path.is_symlink(): raise IntegrityError('evidence directories must not be symlinks')
    return _mkdir_durable(path)


def _publish(root, directory, kind, payload, arrays):
    root = Path(root)
    durability = _merge_durability(*(_directory(root, name) for name in (directory, directory+'_arrays')))
    refs = _publish_arrays(root, arrays, directory+'_arrays')
    raw = _envelope(kind, payload | {'arrays': refs, 'durability': durability})
    digest = _digest(raw); relative = f'{directory}/{digest}.json'
    _atomic_write(_safe_reference(root, relative, directory), raw, immutable=True)
    return dict(path=relative, sha256=digest)


def _load(root, ref, directory, kind, *, report_read=None):
    try:
        reference(ref, directory)
        path = _safe_reference(Path(root), ref['path'], directory)
        if report_read is None:
            if _digest(path.read_bytes()) != ref['sha256']: raise ValueError('evidence hash mismatch')
            payload = _read(path, kind)
        else:
            payload = report_read.envelope(dict(path=str(path.absolute()), sha256=ref['sha256']), kind)
        SuiteStore._validate_durability(payload['durability'])
        if report_read is not None:
            for info in payload['arrays'].values():report_read.bytes({k:info[k] for k in ('path','sha256')}, root=Path(root))
        arrays = _load_arrays(Path(root), payload['arrays'], directory+'_arrays')
        if report_read is not None:
            for info in payload['arrays'].values():report_read.bytes({k:info[k] for k in ('path','sha256')}, root=Path(root))
        return payload, arrays
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise IntegrityError(f'invalid {kind}: {error}') from error


def _case_key(case, key):
    d = case.descriptor
    if any(d[name] != getattr(key, name) for name in ('run_id', 'replication_id', 'suite_id', 'case_id')):
        raise ValueError('task evidence differs from row identity')


def publish_task_case(root, case, provenance):
    """Publish evaluator-owned RegressionCase once, shared across method rows."""
    if type(case) is not RegressionCase: raise ValueError('requires RegressionCase')
    prov = trajectory_provenance(provenance)
    # Revalidate copied descriptor/data rather than accepting a forged object.
    case = RegressionCase(case.task, case.descriptor)
    return _publish(root, 'trajectory_tasks', 'trajectory_task_v1',
        dict(schema_version=1, provenance=prov, descriptor=case.descriptor, noise_std=case.task.noise_std),
        {name: getattr(case.task, name) for name in ('X', 'Y', 'T', 'covariance')})


def load_task_case(root, ref, expected_key, provenance):
    return _load_task_case(root, ref, expected_key, provenance)


def _load_task_case(root, ref, expected_key, provenance, *, report_read=None):
    """Read immutable evaluator data without drawing or discovering live state."""
    try:
        key = trajectory_key(expected_key); prov = trajectory_provenance(provenance)
        payload, arrays = _load(root, ref, 'trajectory_tasks', 'trajectory_task_v1', report_read=report_read)
        _schema(payload, {'schema_version', 'provenance', 'descriptor', 'noise_std', 'arrays', 'durability'})
        if payload['provenance'] != prov: raise ValueError('task provenance mismatch')
        fields(arrays, {'X', 'Y', 'T', 'covariance'})
        case = RegressionCase(RegressionTask(**arrays, noise_std=payload['noise_std']), payload['descriptor'])
        _case_key(case, key)
        return case
    except (ValueError, TypeError, KeyError) as error:
        raise IntegrityError(f'invalid saved task: {error}') from error


def publish_terminal_state(root, key, arm, provenance, model, optimizer_state=None):
    """Publish accepted factor/native/dense state; direct references use arm='direct'."""
    key = trajectory_key(key); prov = trajectory_provenance(provenance)
    if arm not in (*ARMS, 'direct'): raise ValueError('invalid terminal arm')
    if (arm == 'direct') != key.method_id.startswith('least_squares_'):
        raise ValueError('direct/paired terminal identity mismatch')
    metadata, vector = pack_model_state(model, optimizer_state)
    _model_method(metadata, key, direct=arm == 'direct')
    return _publish(root, 'trajectory_terminals', 'trajectory_terminal_v1',
        dict(schema_version=1, key=key.to_json(), arm=arm, provenance=prov, model=metadata),
        dict(model=vector, W=model_product(model)))


def _model_method(metadata, key, *, direct=False):
    kind = metadata['kind']
    if key.method_id in ('dense_adam', 'dense_lbfgs'):
        if kind != 'native' or metadata['native']['method_id'] != key.method_id:
            raise ValueError('native terminal method mismatch')
    elif key.method_id == 'dense_gd' or direct:
        if kind != 'dense' or (metadata['optimizer_state'] is None) != direct:
            raise ValueError('dense terminal state mismatch')
    elif kind != 'factor': raise ValueError('factor terminal requires factor state')


def load_terminal_state(root, ref, expected_key, arm, provenance):
    return _load_terminal_state(root, ref, expected_key, arm, provenance)


def _load_terminal_state(root, ref, expected_key, arm, provenance, *, report_read=None):
    """Return (typed model, optimizer JSON/None), checking its saved accepted W."""
    try:
        key = trajectory_key(expected_key); prov = trajectory_provenance(provenance)
        payload, arrays = _load(root, ref, 'trajectory_terminals', 'trajectory_terminal_v1', report_read=report_read)
        _schema(payload, {'schema_version', 'key', 'arm', 'provenance', 'model', 'arrays', 'durability'})
        if payload['key'] != key.to_json() or payload['arm'] != arm or payload['provenance'] != prov:
            raise ValueError('terminal key/arm/provenance mismatch')
        if arm not in (*ARMS, 'direct') or (arm == 'direct') != key.method_id.startswith('least_squares_'):
            raise ValueError('terminal discriminator mismatch')
        fields(arrays, {'model', 'W'}); _model_method(payload['model'], key, direct=arm == 'direct')
        model, optimizer = restore_model_state(payload['model'], arrays['model'])
        if not np.array_equal(model_product(model), arrays['W']): raise ValueError('terminal product mismatch')
        return model, optimizer
    except (ValueError, TypeError, KeyError, FloatingPointError) as error:
        raise IntegrityError(f'invalid terminal state: {error}') from error


def load_curve_chunk(root, ref, expected_key):
    return _load_curve_chunk(root, ref, expected_key)


def _load_curve_chunk(root, ref, expected_key, *, report_read=None):
    """Return (payload, owned products [points,n,n]) after content/key checks."""
    try:
        key = trajectory_key(expected_key)
        payload, arrays = _load(root, ref, 'trajectory_curves', 'trajectory_curve_v1', report_read=report_read)
        _schema(payload, {'schema_version', 'key', 'sequence', 'previous_ref', 'records', 'arrays', 'durability'})
        if payload['key'] != key.to_json(): raise ValueError('curve key mismatch')
        integer(payload['sequence'], 'sequence')
        if payload['previous_ref'] is not None: reference(payload['previous_ref'], 'trajectory_curves')
        fields(arrays, {'products'}); validate_records(payload['records'], arrays['products'])
        if not payload['records']: raise ValueError('published chunks cannot be empty')
        return payload, arrays['products']
    except (ValueError, TypeError, KeyError) as error:
        raise IntegrityError(f'invalid curve chunk: {error}') from error


def validate_curve_chain(root, tail, expected_key):
    return _validate_curve_chain(root, tail, expected_key)


def _validate_curve_chain(root, tail, expected_key, *, report_read=None):
    """Validate only tail's chain; return JSON refs/counts, never a horizon array.

    chunks are oldest first; point_counts count each arm's consecutive budgets.
    Empty tails are valid and have zero counts. Products are loaded one chunk at
    a time. No directory scan is used, including after an interrupted publish.
    """
    key = trajectory_key(expected_key)
    refs = []; visited = set(); current = tail; expected_sequence = None; dimension = None
    while current is not None:
        try: reference(current, 'trajectory_curves')
        except ValueError as error: raise IntegrityError(str(error)) from error
        if current['sha256'] in visited: raise IntegrityError('curve chain cycle')
        visited.add(current['sha256'])
        payload, products = (load_curve_chunk(root, current, key) if report_read is None else _load_curve_chunk(root, current, key, report_read=report_read))
        if expected_sequence is not None and payload['sequence'] != expected_sequence:
            raise IntegrityError('curve sequence gap')
        if dimension is None: dimension = products.shape[1]
        elif dimension != products.shape[1]: raise IntegrityError('curve dimension mismatch')
        expected_sequence = payload['sequence']-1
        refs.append(current); current = payload['previous_ref']
    if expected_sequence is not None and expected_sequence != -1:
        raise IntegrityError('curve chain must begin at sequence zero')
    refs.reverse(); counts = dict.fromkeys(ARMS, 0)
    for ref in refs:
        payload, _ = (load_curve_chunk(root, ref, key) if report_read is None else _load_curve_chunk(root, ref, key, report_read=report_read))
        for point in payload['records']:
            arm = point['arm']; counts[arm] += 1
            if point['budget'] != counts[arm]: raise IntegrityError('curve budget gap or duplicate')
    return dict(schema_version=1, chunks=refs, point_counts=counts,
                next_sequence=len(refs), dimension=dimension)


def publish_curve_chunk(root, key, sequence, previous_ref, records, products):
    key = trajectory_key(key); integer(sequence, 'sequence'); validate_records(records, products)
    if not records: raise ValueError('published chunks cannot be empty')
    chain = validate_curve_chain(root, previous_ref, key)
    if sequence != chain['next_sequence']: raise ValueError('curve sequence must extend previous tail')
    if chain['dimension'] is not None and chain['dimension'] != products.shape[1]:
        raise ValueError('curve dimension mismatch')
    counts = chain['point_counts'].copy()
    for point in records:
        counts[point['arm']] += 1
        if point['budget'] != counts[point['arm']]: raise ValueError('curve budgets must be consecutive per arm')
    return _publish(root, 'trajectory_curves', 'trajectory_curve_v1',
        dict(schema_version=1, key=key.to_json(), sequence=sequence, previous_ref=previous_ref, records=records),
        dict(products=products))


def _checkpoint_evidence(root, state, arrays):
    key = trajectory_key(state['key'])
    task = load_task_case(root, state['task_ref'], key, state['provenance'])
    chain = validate_curve_chain(root, state['curve_tail'], key)
    if chain['next_sequence'] != state['next_sequence']: raise ValueError('checkpoint sequence differs from tail')
    if chain['dimension'] not in (None, task.task.X.shape[0]): raise ValueError('curve/task dimension mismatch')
    counts = chain['point_counts'].copy()
    for point in state['pending_records']:
        counts[point['arm']] += 1
        if point['budget'] != counts[point['arm']]: raise ValueError('pending curve gap')
    for arm in ARMS:
        model, _ = restore_model_state(state['models'][arm], arrays[arm])
        if model_product(model).shape != task.task.T.shape: raise ValueError('model/task dimension mismatch')
        if counts[arm] != state['progress'][arm]['curve_points']: raise ValueError('checkpoint curve progress mismatch')


def save_twin_state(path, state, arrays):
    """Publish a validated bounded checkpoint; evidence root is path.parent."""
    validate_twin_state(state, arrays)
    _checkpoint_evidence(Path(path).parent, state, arrays)
    save_checkpoint(Path(path), state, arrays)


def restore_twin_state(path, provenance, config):
    """Load only the requested checkpoint (including explicit .previous paths)."""
    try:
        prov = trajectory_provenance(provenance)
        state, arrays = load_checkpoint(Path(path), prov)
        validate_twin_state(state, arrays, config)
        _checkpoint_evidence(Path(path).parent, state, arrays)
        case = load_task_case(Path(path).parent, state['task_ref'], state['key'], prov)
        if case.descriptor['stage'] != config['stage']: raise ValueError('task/config stage mismatch')
        return state, arrays
    except (ValueError, TypeError, KeyError) as error:
        raise IntegrityError(f'invalid twin checkpoint: {error}') from error


def _direct_metadata(value, key):
    expected = {'schema_version', 'driver', 'cond', 'rank', 'loss', 'gradient_evaluations',
        'combined_evaluations', 'objective_only_evaluations', 'objective_evaluations', 'endpoint', 'timing_ns'}
    _schema(value, expected)
    driver = 'gelsy' if key.method_id == 'least_squares_qr' else 'gelsd'
    if value['driver'] != driver or value['cond'] != 1e-12: raise ValueError('direct driver/cutoff mismatch')
    integer(value['rank'], 'rank'); scalar(value['loss'], 'loss')
    for name, want in [('gradient_evaluations', 0), ('combined_evaluations', 0),
                       ('objective_only_evaluations', 1), ('objective_evaluations', 1)]:
        integer(value[name], name)
        if value[name] != want: raise ValueError('direct counters mismatch')
    endpoint = value['endpoint']; fields(endpoint, {'singular', 'sigma_min', 'sigma_max', 'determinant_sign'})
    if type(endpoint['singular']) is not bool: raise ValueError('singular flag must be boolean')
    for name in ('sigma_min', 'sigma_max'): scalar(endpoint[name], name)
    if endpoint['determinant_sign'] not in (-1., 0., 1.): raise ValueError('invalid determinant sign')
    timing = value['timing_ns']; fields(timing, {'gradient', 'objective_trial', 'context', 'total'})
    for name, count in timing.items(): integer(count, name)
    if timing['gradient'] != 0 or timing['total'] != timing['objective_trial']+timing['context']:
        raise ValueError('direct timing does not reconcile')


def validate_trajectory_rows(rows, expected, provenance):
    """Validate closed discriminated rows and the complete planned key set.

    This shape-only API performs no I/O. SuiteStore additionally calls
    validate_trajectory_evidence before publication and on every recovery.
    """
    prov = trajectory_provenance(provenance); _canonical(rows)
    if not isinstance(expected, set) or not expected or any(type(k) is not RowKey for k in expected):
        raise ValueError('expected must be a nonempty set of RowKey records')
    for key in expected: trajectory_key(key)
    if not isinstance(rows, list): raise ValueError('rows must be a list')
    seen = set()
    common = {'schema_version', 'run_id', 'replication_id', 'phase', 'suite_id', 'case_id',
        'method_id', 'mass_id', 'row_schema', 'provenance', 'task_ref', 'horizon', 'status', 'failure_reason', 'kind'}
    for row in rows:
        if not isinstance(row, dict): raise ValueError('row must be an object')
        kind = row.get('kind')
        extra = {'arms', 'curve_tail'} if kind == 'pair' else {
            'attempts', 'outer_elapsed_ns', 'gradient_evaluations', 'terminal_ref', 'metrics', 'solver_metadata'}
        _schema(row, common | extra)
        key = trajectory_key({name: row[name] for name in RowKey.__dataclass_fields__} | {'schema_version': 1})
        if key in seen or key not in expected: raise ValueError('duplicate or unplanned row')
        seen.add(key)
        if row['row_schema'] != 'trajectory_v1' or row['provenance'] != prov:
            raise ValueError('row schema/provenance mismatch')
        reference(row['task_ref'], 'trajectory_tasks'); integer(row['horizon'], 'horizon', 128)
        if row['horizon'] < 1: raise ValueError('horizon must be positive')
        if row['status'] not in ('ok', 'failure'): raise ValueError('row is not terminal')
        if row['status'] == 'ok':
            if row['failure_reason'] is not None: raise ValueError('success reason must be null')
        elif not isinstance(row['failure_reason'], str) or not row['failure_reason'].strip():
            raise ValueError('failure row requires explicit reason')
        direct = key.method_id.startswith('least_squares_')
        if kind not in ('pair', 'direct') or (kind == 'direct') != direct:
            raise ValueError('row/method discriminator mismatch')
        if direct:
            integer(row['attempts'], 'attempts'); integer(row['outer_elapsed_ns'], 'outer_elapsed_ns')
            integer(row['gradient_evaluations'], 'gradient_evaluations')
            if row['attempts'] != 1 or row['gradient_evaluations'] != 0:
                raise ValueError('one-shot requires one attempt and zero gradients')
            if row['status'] == 'failure':
                if any(row[name] is not None for name in ('terminal_ref', 'metrics', 'solver_metadata')):
                    raise ValueError('failed direct solve must not invent unavailable results')
            else:
                reference(row['terminal_ref'], 'trajectory_terminals')
                fields(row['metrics'], {'loss', 'total_risk', 'excess_risk', 'rank'})
                for name in ('loss', 'total_risk', 'excess_risk'): scalar(row['metrics'][name], name)
                integer(row['metrics']['rank'], 'rank'); _direct_metadata(row['solver_metadata'], key)
                if any(row['metrics'][n] != row['solver_metadata'][n] for n in ('rank', 'loss')):
                    raise ValueError('direct metrics/metadata conflict')
                if row['solver_metadata']['timing_ns']['total'] > row['outer_elapsed_ns']:
                    raise ValueError('inner time exceeds outer elapsed cost')
        else:
            fields(row['arms'], ARMS)
            if row['curve_tail'] is not None: reference(row['curve_tail'], 'trajectory_curves')
            failed = False
            for arm in ARMS:
                value = row['arms'][arm]
                fields(value, {'status', 'failure_reason', 'gradient_evaluations', 'curve_points', 'terminal_ref', 'cost', 'diagnostics'})
                terminal_status(value['status'], value['failure_reason'])
                validate_diagnostics(value['diagnostics'])
                failed |= value['status'] in FAILURE
                for name in ('gradient_evaluations', 'curve_points'): integer(value[name], name, row['horizon'])
                if value['status'] in SUCCESS and value['curve_points'] != row['horizon']:
                    raise ValueError('successful terminal arm requires complete horizon')
                if value['status'] in FAILURE and value['curve_points'] > value['gradient_evaluations']:
                    raise ValueError('failure cannot invent carried-forward observations')
                if value['status'] in {'completed', 'budget_exhausted'} and value['gradient_evaluations'] != row['horizon']:
                    raise ValueError('budget exhaustion requires spent horizon')
                if value['status'] == 'converged' and value['gradient_evaluations'] < 1:
                    raise ValueError('convergence requires an observed gradient')
                reference(value['terminal_ref'], 'trajectory_terminals'); validate_cost(value['cost'])
                if value['cost']['gradient_evaluations'] != value['gradient_evaluations']:
                    raise ValueError('arm/cost gradient counters disagree')
            if (row['status'] == 'failure') != failed: raise ValueError('row and arm statuses conflict')
    if seen != expected: raise ValueError('missing planned terminal rows')


def validate_trajectory_evidence(root, rows, provenance):
    return _validate_trajectory_evidence(root, rows, provenance)


def _validate_trajectory_evidence(root, rows, provenance, *, report_read=None):
    """Validate the referenced immutable closure; partial checkpoints are not evidence."""
    for row in rows:
        key = trajectory_key({name: row[name] for name in RowKey.__dataclass_fields__} | {'schema_version': 1})
        case = (load_task_case(root, row['task_ref'], key, provenance) if report_read is None else _load_task_case(root, row['task_ref'], key, provenance, report_read=report_read)); shape = case.task.T.shape
        if row['kind'] == 'direct':
            if row['status'] == 'ok':
                model, _ = (load_terminal_state(root, row['terminal_ref'], key, 'direct', provenance) if report_read is None else _load_terminal_state(root, row['terminal_ref'], key, 'direct', provenance, report_read=report_read))
                if model_product(model).shape != shape or row['metrics']['rank'] > shape[0]:
                    raise IntegrityError('direct task/model/rank dimension mismatch')
            continue
        chain = (validate_curve_chain(root, row['curve_tail'], key) if report_read is None else _validate_curve_chain(root, row['curve_tail'], key, report_read=report_read))
        if chain['dimension'] not in (None, shape[0]): raise IntegrityError('curve/task dimension mismatch')
        last = {}
        for ref in chain['chunks']:
            chunk, products = (load_curve_chunk(root, ref, key) if report_read is None else _load_curve_chunk(root, ref, key, report_read=report_read))
            for point, product in zip(chunk['records'], products):
                if row['arms'][point['arm']]['status'] in SUCCESS and point['metrics_failure_reason'] is not None:
                    raise IntegrityError('successful arm contains unavailable curve metrics')
                last[point['arm']] = product
        for arm in ARMS:
            value = row['arms'][arm]
            if chain['point_counts'][arm] != value['curve_points']:
                raise IntegrityError('terminal curve counts disagree')
            model, _ = (load_terminal_state(root, value['terminal_ref'], key, arm, provenance) if report_read is None else _load_terminal_state(root, value['terminal_ref'], key, arm, provenance, report_read=report_read))
            W = model_product(model)
            if W.shape != shape: raise IntegrityError('terminal/task dimension mismatch')
            if arm in last and not np.array_equal(last[arm], W):
                raise IntegrityError('terminal product differs from final accepted curve product')
