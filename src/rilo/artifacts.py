"""Immutable suite observations and fail-closed, single-writer recovery.

Use ``with SuiteStore(root, provenance) as store`` (or explicitly ``close``)
for one run. The nonblocking OS lock lives for that object's lifetime and is
released by the OS after process death; lock files are never unlinked.

JSON uses canonical UTF-8 bytes and a SHA-256 envelope. Arrays are finite
float64 .npy files, published before their references. Filesystem durability
limits are recorded, not confused with atomic visibility. Checkpoint payloads
are caller-owned state: restore RNG/iterator positions, recompute W and derived
caches, and validate that product before taking another accepted training step.
"""
from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields
import errno
import fcntl
from functools import wraps
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import tempfile
import threading

import numpy as np

from .circuits import Array, JsonObject
from .generators import _seed_word
from .metrics import Measurement, ROW_KEY_FIELDS, aggregate_suite

_PROVENANCE_HASHES = ('source_tree_hash', 'configuration_hash', 'generator_hash',
                      'dependencies_hash', 'environment_hash')
_HASH = re.compile(r'[0-9a-f]{64}\Z')


class IntegrityError(ValueError):
    """Persisted scientific data cannot be reconciled without changing evidence."""


class WriterBusyError(RuntimeError):
    """Another writer owns the run or registry."""


@dataclass(frozen=True, order=True)
class SuiteKey:
    run_id: int
    replication_id: int
    phase: str
    suite_id: int

    def __post_init__(self):
        for name in ('run_id', 'replication_id', 'suite_id'):
            _seed_word(getattr(self, name), name)
        if not isinstance(self.phase, str) or not self.phase:
            raise ValueError('phase must be nonempty text')

    def to_json(self) -> JsonObject:
        return dict(schema_version=1, **asdict(self))

    @classmethod
    def from_json(cls, value: JsonObject):
        _schema(value, {f.name for f in fields(cls)} | {'schema_version'})
        return cls(**{f.name: value[f.name] for f in fields(cls)})


@dataclass(frozen=True, order=True)
class RowKey(SuiteKey):
    case_id: str
    method_id: str
    mass_id: int

    def __post_init__(self):
        super().__post_init__()
        _seed_word(self.mass_id, 'mass_id')
        if any(not isinstance(v, str) or not v for v in (self.case_id, self.method_id)):
            raise ValueError('case_id and method_id must be nonempty text')


def _schema(value, expected):
    if (not isinstance(value, dict) or set(value) != expected
            or type(value.get('schema_version')) is not int or value['schema_version'] != 1):
        raise ValueError('requires exactly schema-version-one fields')


def _json_value(value):
    if value is None or type(value) in (bool, int, str):
        return
    if type(value) is float and math.isfinite(value):
        return
    if type(value) is list:
        for v in value: _json_value(v)
        return
    if type(value) is dict and all(type(k) is str for k in value):
        for v in value.values(): _json_value(v)
        return
    raise ValueError('only finite JSON values with text object keys are permitted')


def _canonical(value):
    _json_value(value)
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _provenance(value):
    _canonical(value)
    if (not isinstance(value, dict) or type(value.get('schema_version')) is not int
            or value['schema_version'] != 1
            or any(not isinstance(value.get(k), str) or not _HASH.fullmatch(value[k]) for k in _PROVENANCE_HASHES)):
        raise ValueError('provenance requires schema_version=1 and five SHA-256 hashes')
    # Own the nested JSON so caller mutation cannot relabel an open store.
    return json.loads(_canonical(value))


def _envelope(kind, payload):
    return _canonical(dict(schema_version=1, kind=kind, payload=payload, sha256=_digest(_canonical(payload))))


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result: raise ValueError('duplicate JSON object field')
        result[key] = value
    return result


def _read(path, kind):
    try:
        return _read_from_bytes(path.read_bytes(), kind, path=path)
    except OSError as error:
        raise IntegrityError(f'invalid {kind} at {path}: {error}') from error


def _read_from_bytes(raw, kind, *, path=None):
    """The same canonical envelope parser for cold and owned reads."""
    try:
        record = json.loads(raw, object_pairs_hook=_unique_object,
                            parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))
        _schema(record, {'schema_version', 'kind', 'payload', 'sha256'})
        if record['kind'] != kind or record['sha256'] != _digest(_canonical(record['payload'])):
            raise ValueError('kind or payload hash mismatch')
        if raw != _canonical(record):
            raise ValueError('record is not canonical JSON')
        return record['payload']
    except (OSError, ValueError, TypeError, KeyError, UnicodeError) as error:
        raise IntegrityError(f'invalid {kind} at {path}: {error}') from error


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        try:
            os.fsync(fd)
        except OSError as error:
            if error.errno not in (errno.EINVAL, errno.ENOTSUP, errno.EBADF): raise
            return False
    finally:
        os.close(fd)
    return True


def _durability(*paths):
    limitations = []
    for i, path in enumerate(paths, 1):
        if not _sync_directory(path):
            limitations.append(f'Directory fsync is unsupported for publication directory {i}; power-loss durability is not guaranteed.')
    return dict(directory_fsync='unsupported' if limitations else 'supported', limitations=limitations)


def _merge_durability(*records):
    limitations = list(dict.fromkeys(note for record in records for note in record['limitations']))
    return dict(directory_fsync='unsupported' if limitations else 'supported', limitations=limitations)


def _mkdir_durable(path):
    """Create a directory chain, syncing each entry's parent before proceeding.

    Re-sync the nearest existing directory and its parent too: an interrupted
    earlier attempt may have created that entry without completing its sync.
    """
    missing = []
    existing = path
    while not existing.exists():
        missing.append(existing)
        existing = existing.parent
    records = [_durability(existing, existing.parent)]
    for directory in reversed(missing):
        directory.mkdir(exist_ok=True)
        records.append(_durability(directory, directory.parent))
    return _merge_durability(*records)


def _atomic_write(path, raw, *, immutable=False) -> bool:
    """Flush a same-directory temporary, then atomically publish or replace.

    Hard-link publication gives immutable files atomic no-clobber semantics;
    mutable manifests/checkpoint pointers use atomic replacement. A failed
    temporary is deliberately left unreferenced and never counted by recovery.
    Return whether the final parent-directory synchronization is supported.
    """
    fd, name = tempfile.mkstemp(prefix='.'+path.name+'.', suffix='.tmp', dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if immutable:
            try:
                os.link(temporary, path)
            except FileExistsError:
                if path.read_bytes() != raw:
                    raise IntegrityError(f'immutable publication conflicts at {path}')
        else:
            os.replace(temporary, path)
        if temporary.exists(): temporary.unlink()
        return _sync_directory(path.parent)
    except BaseException:
        # No rollback after publication: recovery validates/adopts the final.
        raise


class _WriterLock:
    def __init__(self, path):
        self.fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            os.close(self.fd)
            self.fd = None
            if error.errno in (errno.EACCES, errno.EAGAIN):
                raise WriterBusyError(f'writer already owns {path}') from error
            raise

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


@contextmanager
def _locked(path):
    lock = _WriterLock(path)
    try: yield
    finally: lock.close()


def _safe_reference(root, relative, directory):
    if (not isinstance(relative, str) or Path(relative).is_absolute()
            or len(Path(relative).parts) != 2 or Path(relative).parts[0] != directory
            or '..' in Path(relative).parts):
        raise IntegrityError('unsafe artifact reference')
    path = root/relative
    if path.is_symlink() or path.parent.is_symlink():
        raise IntegrityError('artifact references must not be symbolic links')
    return path


def _publish_arrays(root, arrays, directory):
    if not isinstance(arrays, dict): raise ValueError('arrays must be a dictionary')
    result = {}
    for name, array in sorted(arrays.items()):
        if not isinstance(name, str) or not name:
            raise ValueError('array names must be nonempty text')
        if not isinstance(array, np.ndarray) or array.dtype != np.dtype('float64') or not np.isfinite(array).all():
            raise ValueError('arrays must be finite float64 numpy arrays')
        stream = io.BytesIO()
        np.save(stream, array, allow_pickle=False)
        raw = stream.getvalue()
        digest = _digest(raw)
        relative = f'{directory}/{digest}.npy'
        path = _safe_reference(root, relative, directory)
        _atomic_write(path, raw, immutable=True)
        result[name] = dict(path=relative, dtype=array.dtype.str, shape=list(array.shape), sha256=digest)
    return result


def _load_arrays(root, references, directory):
    if not isinstance(references, dict): raise IntegrityError('invalid array index')
    result = {}
    for name, info in references.items():
        try:
            if not isinstance(name, str) or not name or not isinstance(info, dict) or set(info) != {'path', 'dtype', 'shape', 'sha256'}:
                raise ValueError('invalid array metadata')
            digest = info['sha256']
            if (not isinstance(digest, str) or not _HASH.fullmatch(digest) or info['dtype'] != '<f8'
                    or not isinstance(info['shape'], list)
                    or any(type(n) is not int or n < 0 for n in info['shape'])
                    or info['path'] != f'{directory}/{digest}.npy'):
                raise ValueError('invalid array dtype, shape, path or hash')
            path = _safe_reference(root, info['path'], directory)
            raw = path.read_bytes()
            if _digest(raw) != digest: raise ValueError('array hash mismatch')
            stream = io.BytesIO(raw)
            array = np.load(stream, allow_pickle=False)
            if (not isinstance(array, np.ndarray) or array.dtype.str != info['dtype']
                    or list(array.shape) != info['shape'] or not np.isfinite(array).all()
                    or stream.tell() != len(raw)):
                raise ValueError('array dtype/shape/content mismatch')
            result[name] = array
        except (OSError, ValueError, TypeError, KeyError) as error:
            raise IntegrityError(f'invalid array {name}: {error}') from error
    return result


def _rows(key, rows, expected_keys):
    _canonical(rows)
    if not isinstance(expected_keys, set) or not expected_keys or any(type(k) is not RowKey for k in expected_keys):
        raise ValueError('expected_keys must be a nonempty set of RowKey records')
    if any(SuiteKey(k.run_id, k.replication_id, k.phase, k.suite_id) != key for k in expected_keys):
        raise ValueError('expected keys must belong to the requested suite')
    # Reuse the planned-population checks, never its summaries as stored data.
    aggregate_suite(rows, expected_keys={tuple(getattr(k, n) for n in ROW_KEY_FIELDS) for k in expected_keys})
    measurement_names = {f.name for f in fields(Measurement)}
    for row in rows:
        if 'schema_version' in row and (type(row['schema_version']) is not int or row['schema_version'] != 1):
            raise ValueError('invalid row schema_version')
        Measurement(**{name: row[name] for name in measurement_names if name in row})
        if row['status'] != 'ok' and (not isinstance(row.get('failure_reason'), str) or not row['failure_reason'].strip()):
            raise ValueError('non-ok terminal rows require an explicit nonblank reason')
        if row['status'] in ('implementation_invalid', 'resource_blocked', 'solve_failure', 'failure'):
            if not row.get('failure_code') or not isinstance(row.get('failure_reason'), str) or not row['failure_reason'].strip():
                raise ValueError('terminal failures require a code and reason')
        def no_pending(value):
            if isinstance(value, dict):
                if value.get('status') == 'pending': raise ValueError('pending nested records cannot be completed')
                for v in value.values(): no_pending(v)
            elif isinstance(value, list):
                for v in value: no_pending(v)
        no_pending(row)


def _suite_name(key):
    return 'suite-'+_digest(_canonical(key.to_json()))+'.json'


def _owned_operation(method):
    @wraps(method)
    def operation(self, *args, **kwargs):
        if os.getpid() != self._owner_pid:
            raise WriterBusyError('forked processes must acquire their own store ownership')
        if not self._operation_lock.acquire(blocking=False):
            raise WriterBusyError('another thread is operating on this store')
        try:
            return method(self, *args, **kwargs)
        finally:
            self._operation_lock.release()
    return operation


class SuiteStore:
    """One run's immutable completed observations; construction validates resume."""
    def __init__(self, root: Path, provenance: JsonObject, *, row_schema="field_v1"):
        if row_schema not in ("field_v1", "trajectory_v1"):
            raise ValueError("unknown row schema mode")
        if (provenance.get("row_schema") if isinstance(provenance, dict) else None) != (
                "trajectory_v1" if row_schema == "trajectory_v1" else None):
            raise ValueError("row schema mode/provenance mismatch")
        self._row_schema = row_schema
        self._provenance = _provenance(provenance)
        self.root = Path(root)
        root_durability = _mkdir_durable(self.root)
        self.manifest_path = self.root/'manifest.json'
        self._lock = _WriterLock(self.root/'.writer.lock')
        self._closed = False
        self._owner_pid = os.getpid()
        self._operation_lock = threading.RLock()
        try:
            records = [root_durability]
            for name in ('suites', 'arrays'):
                records.append(_mkdir_durable(self.root/name))
                if (self.root/name).is_symlink(): raise IntegrityError('artifact directories must not be symlinks')
            self._durability = _merge_durability(*records)
            self.recover()
        except BaseException:
            self.close()
            raise

    @property
    def row_schema(self):
        return self._row_schema

    @property
    def provenance(self):
        return json.loads(_canonical(self._provenance))

    def __enter__(self):
        self._check_open()
        return self

    def __exit__(self, *args):
        self.close()

    @_owned_operation
    def close(self):
        self._lock.close()
        self._closed = True

    def _check_open(self):
        if self._closed: raise RuntimeError('SuiteStore is closed')

    def _mode_schema(self, payload, names):
        if self.row_schema == 'trajectory_v1':
            names = names | {'row_schema'}
        _schema(payload, names)
        if self.row_schema == 'trajectory_v1' and payload['row_schema'] != self.row_schema:
            raise ValueError('persisted row schema mode mismatch')

    def _validate_rows(self, key, rows, expected):
        if self.row_schema == 'field_v1':
            return _rows(key, rows, expected)
        from .trajectory_artifacts import validate_trajectory_rows, validate_trajectory_evidence
        validate_trajectory_rows(rows, expected, self._provenance)
        if any(SuiteKey(k.run_id, k.replication_id, k.phase, k.suite_id) != key for k in expected):
            raise ValueError('expected keys must belong to the requested suite')
        validate_trajectory_evidence(self.root, rows, self._provenance)

    def _read_suite(self, path):
        try:
            payload = _read(path, 'suite')
            self._mode_schema(payload, {'schema_version', 'key', 'provenance', 'expected_keys', 'rows', 'arrays', 'durability'})
            key = SuiteKey.from_json(payload['key'])
            if path.name != _suite_name(key): raise ValueError('suite filename/key mismatch')
            if _provenance(payload['provenance']) != self._provenance:
                raise ValueError('suite provenance differs from resume provenance')
            if not isinstance(payload['expected_keys'], list): raise ValueError('invalid expected keys')
            expected = [RowKey.from_json(k) for k in payload['expected_keys']]
            if len(expected) != len(set(expected)): raise ValueError('duplicate expected key')
            self._validate_rows(key, payload['rows'], set(expected))
            _load_arrays(self.root, payload['arrays'], 'arrays')
            self._validate_durability(payload['durability'])
            return key, payload
        except (ValueError, TypeError, KeyError) as error:
            raise IntegrityError(f'invalid completed suite {path}: {error}') from error

    @staticmethod
    def _validate_durability(value):
        if (not isinstance(value, dict) or set(value) != {'directory_fsync', 'limitations'}
                or value['directory_fsync'] not in ('supported', 'unsupported')
                or not isinstance(value['limitations'], list)
                or any(not isinstance(v, str) or not v for v in value['limitations'])
                or (value['directory_fsync'] == 'unsupported' and not value['limitations'])):
            raise ValueError('invalid durability record')

    def _entry(self, path, key, payload):
        return dict(key=key.to_json(), path='suites/'+path.name,
                    sha256=_digest(path.read_bytes()), row_count=len(payload['rows']),
                    provenance_hash=_digest(_canonical(payload['provenance'])))

    def _write_manifest(self, payload):
        _atomic_write(self.manifest_path, _envelope('manifest', payload))

    @_owned_operation
    def recover(self) -> JsonObject:
        self._check_open()
        previous = None
        if self.manifest_path.exists():
            previous = _read(self.manifest_path, 'manifest')
            try:
                self._mode_schema(previous, {'schema_version', 'provenance', 'run_id', 'completed_suites', 'suites', 'durability'})
                if _provenance(previous['provenance']) != self._provenance: raise ValueError('manifest provenance mismatch')
                self._validate_durability(previous['durability'])
                if previous['run_id'] is not None: _seed_word(previous['run_id'], 'run_id')
                if (type(previous['completed_suites']) is not int or not isinstance(previous['suites'], list)
                        or previous['completed_suites'] != len(previous['suites'])):
                    raise ValueError('invalid completed-suite count')
                seen = set()
                for entry in previous['suites']:
                    if not isinstance(entry, dict) or set(entry) != {'key', 'path', 'sha256', 'row_count', 'provenance_hash'}:
                        raise ValueError('invalid manifest entry')
                    key = SuiteKey.from_json(entry['key'])
                    if key in seen: raise ValueError('duplicate manifest suite key')
                    seen.add(key)
                    path = _safe_reference(self.root, entry['path'], 'suites')
                    actual_key, payload = self._read_suite(path)
                    if (key != actual_key or key.run_id != previous['run_id']
                            or type(entry['row_count']) is not int or self._entry(path, key, payload) != entry):
                        raise ValueError('manifest reference disagrees with canonical suite')
            except (ValueError, TypeError, KeyError) as error:
                raise IntegrityError(f'invalid manifest: {error}') from error
        finals = []
        run_ids = set()
        seen = set()
        for path in sorted((self.root/'suites').glob('*.json')):
            if path.is_symlink(): raise IntegrityError('canonical suites must not be symlinks')
            key, payload = self._read_suite(path)
            if key in seen: raise IntegrityError('conflicting completed suite key')
            seen.add(key)
            run_ids.add(key.run_id)
            finals.append(self._entry(path, key, payload))
        if previous is not None and previous['run_id'] is not None:
            run_ids.add(previous['run_id'])
        if len(run_ids) > 1: raise IntegrityError('SuiteStore root must contain exactly one run')
        result = dict(schema_version=1, provenance=self.provenance,
                      run_id=next(iter(run_ids)) if run_ids else None,
                      completed_suites=len(finals), suites=finals,
                      durability=_merge_durability(previous['durability'], self._durability) if previous else self._durability)
        if self.row_schema == 'trajectory_v1': result['row_schema'] = self.row_schema
        if previous != result: self._write_manifest(result)
        return result

    @_owned_operation
    def commit_suite(self, key: SuiteKey, rows: list[JsonObject], expected_keys: set[RowKey],
                     arrays: dict[str, Array] | None = None) -> Path:
        self._check_open()
        if type(key) is not SuiteKey: raise ValueError('key must be a SuiteKey')
        self._validate_rows(key, rows, expected_keys)
        manifest = self.recover()
        if manifest['run_id'] is not None and manifest['run_id'] != key.run_id:
            raise IntegrityError('a new run needs a separate SuiteStore root')
        references = _publish_arrays(self.root, arrays if arrays is not None else {}, 'arrays')
        path = self.root/'suites'/_suite_name(key)
        payload = dict(schema_version=1, key=key.to_json(), provenance=self.provenance,
                       expected_keys=[k.to_json() for k in sorted(expected_keys)],
                       rows=rows, arrays=references, durability=self._durability)
        if self.row_schema == 'trajectory_v1': payload['row_schema'] = self.row_schema
        if path.exists():
            _, existing = self._read_suite(path)
            if existing != payload: raise IntegrityError('completed suite content conflicts; never overwrite')
        else:
            _atomic_write(path, _envelope('suite', payload), immutable=True)
        self.recover()
        return path

    @_owned_operation
    def load_suite(self, key: SuiteKey) -> list[JsonObject]:
        self._check_open()
        if type(key) is not SuiteKey: raise ValueError('key must be a SuiteKey')
        manifest = self.recover()
        if not any(entry['key'] == key.to_json() for entry in manifest['suites']):
            raise KeyError(key)
        return self._read_suite(self.root/'suites'/_suite_name(key))[1]['rows']


def _registry(value):
    _schema(value, {'schema_version', 'next_run_id', 'runs', 'durability'})
    SuiteStore._validate_durability(value['durability'])
    _seed_word(value['next_run_id'], 'next_run_id')
    if not isinstance(value['runs'], list): raise ValueError('invalid registry runs')
    if len(value['runs']) != value['next_run_id']: raise ValueError('registry run sequence is inconsistent')
    for i, run in enumerate(value['runs']):
        if not isinstance(run, dict) or set(run) != {'run_id', 'next_replication_id'}:
            raise ValueError('invalid registry run')
        _seed_word(run['run_id'], 'run_id')
        _seed_word(run['next_replication_id'], 'next_replication_id')
        if run['run_id'] != i or run['next_replication_id'] < 1:
            raise ValueError('invalid registry sequence')
    return value


def allocate_ids(registry: Path, *, new_run: bool, run_id: int | None = None) -> tuple[int, int]:
    """Allocate before data draws; resume reuses recorded IDs without allocating.

    ``new_run=True`` allocates (next run, 0); otherwise a fresh replication is
    allocated within an existing run. Allocations persist even if work aborts.
    """
    if type(new_run) is not bool or (new_run and run_id is not None) or (not new_run and run_id is None):
        raise ValueError('new runs omit run_id; fresh replications require it')
    if run_id is not None: _seed_word(run_id, 'run_id')
    registry = Path(registry)
    parent_durability = _mkdir_durable(registry.parent)
    with _locked(registry.with_name(registry.name+'.lock')):
        if registry.exists():
            try: value = _registry(_read(registry, 'registry'))
            except (ValueError, TypeError, KeyError) as error: raise IntegrityError(f'invalid registry: {error}') from error
        else:
            value = dict(schema_version=1, next_run_id=0, runs=[], durability=parent_durability)
        value['durability'] = _merge_durability(parent_durability, _durability(registry.parent))
        if new_run:
            run_id = value['next_run_id']
            _seed_word(run_id+1, 'next_run_id')
            replication_id = 0
            value['runs'].append(dict(run_id=run_id, next_replication_id=1))
            value['next_run_id'] += 1
        else:
            if run_id >= len(value['runs']): raise ValueError('unknown run_id')
            replication_id = value['runs'][run_id]['next_replication_id']
            _seed_word(replication_id+1, 'next_replication_id')
            value['runs'][run_id]['next_replication_id'] += 1
        if not _atomic_write(registry, _envelope('registry', value)):
            # A directory-sync limitation may first appear after replacement.
            # Re-publish metadata for the same allocation, never allocate twice.
            value['durability'] = _merge_durability(value['durability'], dict(
                directory_fsync='unsupported',
                limitations=['Directory fsync is unsupported after registry publication; power-loss durability is not guaranteed.']))
            _atomic_write(registry, _envelope('registry', value))
        return run_id, replication_id


def _checkpoint_base(path):
    # The reserved .previous suffix always resolves to the same owner/lock.
    return path.with_name(path.name[:-9]) if path.name.endswith('.previous') else path


def _checkpoint_directory(path):
    return 'checkpoint_arrays-'+_digest(_checkpoint_base(path).name.encode('utf-8'))


def _collect_checkpoint_arrays(path, provenance):
    directory = _checkpoint_directory(path)
    retained = set()
    for pointer in (path, path.with_name(path.name+'.previous')):
        if pointer.exists():
            _load_checkpoint(pointer, provenance)
            record = _read(pointer, 'checkpoint')
            retained.update(info['path'] for info in record['arrays'].values())
    for array_path in (path.parent/directory).glob('*.npy'):
        if array_path.is_symlink(): raise IntegrityError('checkpoint arrays must not be symlinks')
        if str(array_path.relative_to(path.parent)) not in retained:
            array_path.unlink()
    _sync_directory(path.parent/directory)


def save_checkpoint(path: Path, payload: JsonObject, arrays: dict[str, Array]) -> None:
    """Save caller state separately from observations; retain the prior version."""
    _canonical(payload)
    if not isinstance(payload, dict) or type(payload.get('schema_version')) is not int or payload['schema_version'] != 1:
        raise ValueError('checkpoint payload requires schema_version=1')
    provenance = _provenance(payload.get('provenance'))
    path = Path(path)
    if path.name.endswith('.previous'):
        raise ValueError('.previous is reserved for the retained checkpoint')
    parent_durability = _mkdir_durable(path.parent)
    with _locked(path.with_name(path.name+'.lock')):
        directory = _checkpoint_directory(path)
        array_durability = _mkdir_durable(path.parent/directory)
        if (path.parent/directory).is_symlink(): raise IntegrityError('checkpoint arrays must not be symlinks')
        durability = _merge_durability(parent_durability, array_durability)
        if path.exists():
            _load_checkpoint(path, provenance)
        refs = _publish_arrays(path.parent, arrays, directory)
        record = dict(schema_version=1, state=payload, arrays=refs, durability=durability)
        if path.exists():
            _atomic_write(path.with_name(path.name+'.previous'), path.read_bytes())
        _atomic_write(path, _envelope('checkpoint', record))
        _collect_checkpoint_arrays(path, provenance)


def _load_checkpoint(path, expected_provenance):
    try:
        record = _read(path, 'checkpoint')
        _schema(record, {'schema_version', 'state', 'arrays', 'durability'})
        state = record['state']
        if (not isinstance(state, dict) or type(state.get('schema_version')) is not int
                or state['schema_version'] != 1 or _provenance(state.get('provenance')) != expected_provenance):
            raise ValueError('checkpoint provenance/schema mismatch')
        SuiteStore._validate_durability(record['durability'])
        return state, _load_arrays(path.parent, record['arrays'], _checkpoint_directory(path))
    except (ValueError, TypeError, KeyError) as error:
        raise IntegrityError(f'invalid checkpoint: {error}') from error


def load_checkpoint(path: Path, expected_provenance: JsonObject) -> tuple[JsonObject, dict[str, Array]]:
    provenance = _provenance(expected_provenance)
    path = Path(path)
    base = _checkpoint_base(path)
    with _locked(base.with_name(base.name+'.lock')):
        return _load_checkpoint(path, provenance)
