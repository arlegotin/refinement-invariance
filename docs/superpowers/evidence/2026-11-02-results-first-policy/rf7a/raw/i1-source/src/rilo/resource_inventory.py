"""Bounded, disposable inventory work state and immutable alias streams.

Only explicit roots/devices and a fixed set of owned files live in Python maps.
Filesystem-sized state lives in indexed SQLite tables. A failed invocation is
never reusable; immutable publications and unreleased holds survive failures.
"""
from contextlib import contextmanager
from functools import wraps
import errno
import hashlib
import io
import json
import os
from pathlib import Path
import resource
import shutil
import sqlite3
import stat
import sys
import tempfile

from .artifacts import _sync_directory


class InventoryResourceError(ValueError):
    """The current operation cannot fit its measured physical allowance."""


def _integer(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f'{name} must be an integer >= {minimum}')
    return value


def _fields(value, names):
    if type(value) is not dict or set(value) != set(names):
        raise ValueError('invalid closed inventory fields')


def _hash(value):
    if type(value) is not str or len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
        raise ValueError('invalid inventory SHA256')
    return value


def _path(value):
    if not isinstance(value, (str, Path)) or not str(value):
        raise ValueError('inventory path required')
    path = Path(value).absolute()
    for ancestor in (path, *path.parents):
        if ancestor.is_symlink():
            raise ValueError('symlink inventory path')
    return path.resolve()


def _canonical_path(value):
    if type(value) is not str or str(_path(value)) != value:
        raise ValueError('noncanonical inventory path')
    return Path(value)


def _roots(roots):
    if type(roots) is not list or not roots:
        raise ValueError('inventory roots required')
    paths = sorted(set(_path(p) for p in roots), key=str)
    if any(not p.is_dir() for p in paths):
        raise ValueError('inventory roots must be directories')
    return [p for p in paths if not any(parent in paths for parent in p.parents) or
            next(parent for parent in p.parents if parent in paths).stat().st_dev != p.stat().st_dev]


def _owner(path, roots):
    owners = [root for root in roots if path.is_relative_to(root)]
    if not owners:
        raise ValueError('inventory path outside declared roots')
    return max(owners, key=lambda root: len(root.parts))


def _key(path):
    return str(path).encode('utf-32-be', 'surrogatepass')


def _name(key):
    return key.decode('utf-32-be', 'surrogatepass')


def _codec(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii') + b'\n'


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate inventory JSON key')
        result[key] = value
    return result


def _constant(value):
    raise ValueError('nonfinite inventory JSON constant')


def _decode(raw):
    return json.loads(raw, object_pairs_hook=_pairs, parse_constant=_constant)


def _peak_rss():
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss *
               (1 if sys.platform == 'darwin' else 1024))


def _identity(s):
    return s.st_dev, s.st_ino


def _observation(s):
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _allocation(s):
    return max(s.st_size, s.st_blocks * 512)


@contextmanager
def _opened(path):
    path = _path(path)
    before = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode):
        raise ValueError('nonregular inventory file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        if _observation(os.fstat(fd)) != _observation(before):
            raise ValueError('inventory changed before open')
        with os.fdopen(fd, 'rb', buffering=0) as stream:
            fd = None
            yield stream, before
            if (_observation(os.fstat(stream.fileno())) != _observation(before) or
                    _observation(path.stat(follow_symlinks=False)) != _observation(before)):
                raise ValueError('inventory changed during read')
        _path(path)
    finally:
        if fd is not None:
            os.close(fd)


def _stream_hash(path: Path, *, buffer_bytes: int) -> str:
    _integer(buffer_bytes, 'hash buffer', 1)
    buffer_bytes = min(buffer_bytes, 1048576)
    hashed = hashlib.sha256()
    with _opened(path) as (stream, _):
        while chunk := stream.read(buffer_bytes):
            hashed.update(chunk)
    return hashed.hexdigest()


def _operation(fn):
    @wraps(fn)
    def run(*args, **kwargs):
        workspace = kwargs.get('workspace')
        if workspace is None:
            workspace = args[0]
        workspace._require()
        try:
            return fn(*args, **kwargs)
        except OSError as error:
            workspace._failed = True
            exception = InventoryResourceError if error.errno in (errno.ENOSPC, errno.EDQUOT, errno.ENOMEM) else ValueError
            raise exception(f'inventory filesystem operation failed: {error}') from error
        except BaseException:
            workspace._failed = True
            raise
    return run


class _InventoryWorkspace:
    """One exclusive workspace, with measured per-device growth guards.

    ``root`` is the existing canonical parent, not a reusable database path.
    ``path`` and ``database_path`` expose the owned locations for private callers.
    The default working-buffer ceiling is further restricted by ``memory_bytes``.
    """
    def __init__(self, root: Path, *, memory_bytes: int, allowance_bytes: int,
                 guards: dict[int, dict], publication_hold: Path | None = None):
        self.root = _path(root)
        self.allowance_bytes = _integer(allowance_bytes, 'RSS allowance', 1)
        requested = _integer(memory_bytes, 'working memory', 1)
        self.memory_bytes = min(requested, 67108864, (allowance_bytes - _peak_rss()) // 2)
        if self.memory_bytes <= 0:
            raise InventoryResourceError('no admitted inventory working memory')
        # At most W/4 cache, W/16 hash buffer, W/16 encoded record. Remaining
        # budget covers decoded records, cursors, Python/SQLite transient state.
        self.cache_bytes = self.memory_bytes // 4 // 4096 * 4096
        self.buffer_bytes = min(1048576, self.memory_bytes // 16)
        self.record_bytes = self.memory_bytes // 16
        if self.cache_bytes < 4096 or self.buffer_bytes < 1:
            raise InventoryResourceError('inventory working memory cannot hold a SQLite page')
        if type(guards) is not dict or not guards:
            raise ValueError('device guards required')
        self.guards = {}
        for device, source in guards.items():
            _integer(device, 'device')
            _fields(source, ('root', 'free_bytes', 'reserve_bytes', 'envelope_bytes',
                             'retained_baseline_bytes', 'planned_growth_bytes'))
            g = dict(source)
            g['root'] = _path(g['root'])
            for key in ('free_bytes', 'reserve_bytes', 'retained_baseline_bytes', 'planned_growth_bytes'):
                _integer(g[key], key)
            if g['envelope_bytes'] is not None:
                _integer(g['envelope_bytes'], 'envelope_bytes')
            if g['planned_growth_bytes'] > g['free_bytes'] * 7 // 10:
                raise InventoryResourceError('planned growth exceeds safe free capacity')
            self.guards[device] = g
        self.device = self.root.stat().st_dev
        if self.device not in self.guards:
            raise ValueError('workspace device is undeclared')
        self.publication_hold = None if publication_hold is None else _path(publication_hold)
        self.path = None
        self.database_path = None
        self.connection = None
        self._directory_identity = None
        self._directory_stamp = None
        self._owned = {}
        self._hold_identity = None
        self._failed = False
        self._entered = False
        self._released = False
        self._retained = {}
        self._summary = None
        self._hashes = False
        self._staged = None
        self.durability = []

    def _require(self):
        if not self._entered or self._failed:
            raise ValueError('inventory workspace is inactive or invalidated')

    def __enter__(self):
        if self._entered or self.path is not None:
            raise ValueError('inventory workspace cannot be reused')
        self._entered = True
        try:
            self.check(retained_bytes={}, next_growth_bytes=4096)
            self.path = Path(tempfile.mkdtemp(prefix='.inventory-work-', dir=self.root))
            self._directory_identity = _identity(self.path.stat(follow_symlinks=False))
            self._remember_directory()
            if self.publication_hold is not None:
                hold = self.publication_hold
                if hold.parent.stat().st_dev != self.device:
                    raise ValueError('publication hold must be on workspace device')
                self.check(retained_bytes={}, next_growth_bytes=4096)
                fd = os.open(hold, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                try:
                    self._hold_identity = _identity(os.fstat(fd))
                    os.fsync(fd)
                finally:
                    os.close(fd)
                self.durability.append(_sync_directory(hold.parent))
            self.database_path = self.path/'inventory.sqlite'
            self._create_owned(self.database_path)
            self.connection = sqlite3.connect(self.database_path, isolation_level=None)
            for pragma in ('page_size=4096', 'mmap_size=0', 'journal_mode=OFF', 'synchronous=OFF',
                           'temp_store=MEMORY', f'cache_size=-{self.cache_bytes // 1024}', 'cache_spill=ON'):
                self.connection.execute('PRAGMA '+pragma).close()
            for statement in (
                'CREATE TABLE aliases (path BLOB PRIMARY KEY, device TEXT, inode TEXT) WITHOUT ROWID',
                'CREATE TABLE inodes (device TEXT, inode TEXT, size TEXT, hash TEXT, stamp TEXT, PRIMARY KEY(device,inode)) WITHOUT ROWID',
                'CREATE TABLE pending (path BLOB PRIMARY KEY, device TEXT, inode TEXT) WITHOUT ROWID',
                'CREATE TABLE history (key BLOB PRIMARY KEY) WITHOUT ROWID'):
                self._mutate(statement)
            return self
        except BaseException:
            self._failed = True
            self.__exit__(*sys.exc_info())
            raise

    def _create_owned(self, path):
        self.check(retained_bytes=self._retained, next_growth_bytes=4096)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        self._owned[path] = (_identity(os.fstat(fd)), None)
        os.close(fd)
        self._remember_directory()

    @contextmanager
    def _owned_writer(self, path):
        """Open an exclusively created empty inode without pathname truncation."""
        identity, published = self._owned[path]
        if published is not None:
            raise ValueError('published inventory file cannot be staged again')
        self._verify_file(path, identity)
        fd = os.open(path, os.O_WRONLY | os.O_NOFOLLOW)
        try:
            opened = os.fstat(fd)
            if (not stat.S_ISREG(opened.st_mode) or _identity(opened) != identity or
                    opened.st_nlink != 1 or opened.st_size != 0):
                raise ValueError('owned staging inode changed before write')
            self._verify_file(path, identity)
            # fdopen wraps this verified descriptor; it does not reopen or
            # truncate the pathname. A later replacement cannot redirect writes.
            with os.fdopen(fd, 'wb', buffering=0) as stream:
                fd = None
                yield stream
            self._verify_file(path, identity)
        finally:
            if fd is not None:
                os.close(fd)

    def _remember_directory(self):
        s = self.path.stat(follow_symlinks=False)
        with os.scandir(self.path) as entries:
            for entry in entries:
                if self.path/entry.name not in self._owned:
                    raise ValueError('unexpected inventory workspace entry')
        after = self.path.stat(follow_symlinks=False)
        if _observation(s) != _observation(after):
            raise ValueError('workspace changed while verifying ownership')
        self._directory_stamp = (s.st_mtime_ns, s.st_ctime_ns)

    def _verify_file(self, path, identity, published=None):
        _path(path)
        s = path.stat(follow_symlinks=False)
        links = 1
        if published is not None:
            final = published.stat(follow_symlinks=False)
            if _identity(final) != identity or not stat.S_ISREG(final.st_mode):
                raise ValueError('published inventory inode changed')
            links += 1
        if not stat.S_ISREG(s.st_mode) or _identity(s) != identity or s.st_nlink != links:
            raise ValueError('owned inventory file identity/link changed')
        return s

    def _transient_bytes(self):
        total = 0
        if self.path is not None:
            _path(self.path)
            s = self.path.stat(follow_symlinks=False)
            if not stat.S_ISDIR(s.st_mode) or _identity(s) != self._directory_identity:
                raise ValueError('owned workspace directory changed')
            total += _allocation(s)
            if (s.st_mtime_ns, s.st_ctime_ns) != self._directory_stamp:
                raise ValueError('unexpected inventory workspace directory mutation')
            for path, (identity, published) in self._owned.items():
                s = self._verify_file(path, identity, published)
                if published is None:
                    total += _allocation(s)
        if self._hold_identity is not None:
            total += _allocation(self._verify_file(self.publication_hold, self._hold_identity))
            # The directory entry itself can consume a filesystem allocation unit.
            total += max(4096, self.publication_hold.parent.stat().st_blksize)
        return total

    @_operation
    def check(self, *, retained_bytes: dict[int, int], next_growth_bytes: int = 0) -> None:
        _integer(next_growth_bytes, 'next transient growth')
        for device, used in retained_bytes.items():
            _integer(device, 'retained device'); _integer(used, 'retained bytes')
        if not set(retained_bytes) <= set(self.guards):
            raise ValueError('retained device has no guard')
        if _peak_rss() > self.allowance_bytes:
            raise InventoryResourceError('inventory RSS exceeds allowance')
        transient = self._transient_bytes()
        self._capacity = {}
        for device, g in self.guards.items():
            used = retained_bytes.get(device, 0)
            remaining = max(0, g['planned_growth_bytes'] - max(0, used - g['retained_baseline_bytes']))
            free = shutil.disk_usage(g['root']).free
            capacity = free - g['reserve_bytes'] - remaining
            owned = transient if device == self.device else 0
            if g['envelope_bytes'] is not None:
                capacity = min(capacity, g['envelope_bytes'] - used - owned)
            else:
                capacity = min(capacity, g['free_bytes'] - g['reserve_bytes'] - owned)
            growth = next_growth_bytes if device == self.device else 0
            if capacity < growth:
                raise InventoryResourceError('inventory storage shortage on declared device')
            self._capacity[device] = capacity

    def _mutate(self, sql, parameters=()):
        self._require()
        if self.connection is None:
            raise ValueError('inventory database is released')
        self.check(retained_bytes=self._retained)
        # Existing allocation is already charged. The ceiling bounds all SQLite
        # B-tree splits, including mutations whose exact page demand is unknown.
        current = self.connection.execute('PRAGMA page_count').fetchone()[0]
        allocated = _allocation(self.database_path.stat())
        cap = min(4294967294, (allocated + self._capacity[self.device]) // 4096)
        if cap < max(1, current):
            raise InventoryResourceError('no admissible SQLite page ceiling')
        actual = self.connection.execute(f'PRAGMA max_page_count={cap}').fetchone()[0]
        if actual > cap:
            raise InventoryResourceError('SQLite page ceiling exceeds physical capacity')
        try:
            self.connection.execute(sql, parameters).close()
        except sqlite3.Error as error:
            self._failed = True
            raise InventoryResourceError('disposable inventory database failed') from error
        self.check(retained_bytes=self._retained)

    @_operation
    def release_database(self) -> None:
        if self.connection is None:
            return
        self._transient_bytes()
        self.connection.close()
        self.connection = None
        identity, published = self._owned[self.database_path]
        self._verify_file(self.database_path, identity, published)
        self.database_path.unlink()
        del self._owned[self.database_path]
        self._remember_directory()

    @_operation
    def release_publication_hold(self) -> None:
        if self._hold_identity is None:
            if self.publication_hold is not None and not self._released:
                raise ValueError('publication hold is not owned')
            return
        self._verify_file(self.publication_hold, self._hold_identity)
        self.publication_hold.unlink()
        self._hold_identity = None
        self._released = True
        # No fsync or resource observation after adoption release.

    def __exit__(self, exc_type, exc, tb):
        # A violated owner or failed cleanup remains an ordinary retained orphan.
        # Never delete a foreign entry, published destination, or unreleased hold.
        try:
            if self.connection is not None:
                self.connection.close()
                self.connection = None
            if self.path is not None and self.path.exists():
                self._transient_bytes()
                for path, (identity, published) in tuple(self._owned.items()):
                    self._verify_file(path, identity, published)
                    path.unlink()
                    del self._owned[path]
                self.path.rmdir()
        except (OSError, ValueError):
            if exc_type is None and not self._failed and not self._released:
                raise
        finally:
            self._entered = False


def _reset(workspace, *, content_hashes):
    workspace._summary = None
    workspace._hashes = content_hashes
    workspace._retained = {}
    for table in ('aliases', 'inodes', 'pending'):
        workspace._mutate('DELETE FROM '+table)


def _insert(workspace, row, stamp=None, *, occupied=None):
    conn = workspace.connection
    device, inode = str(row['device']), str(row['inode'])
    old = conn.execute('SELECT size,hash,stamp FROM inodes WHERE device=? AND inode=?', (device, inode)).fetchone()
    if old is None:
        workspace._mutate('INSERT INTO inodes VALUES (?,?,?,?,?)',
                          (device, inode, str(row['bytes']), row['observed_sha256'], stamp))
        totals = workspace._retained if occupied is None else occupied
        totals[row['device']] = totals.get(row['device'], 0) + row['bytes']
    elif old[:2] != (str(row['bytes']), row['observed_sha256']) or (stamp is not None and old[2] != stamp):
        raise ValueError('inconsistent inode size/hash/observation')
    workspace._mutate('INSERT INTO aliases VALUES (?,?,?)', (_key(row['path']), device, inode))
    return old is None


@contextmanager
def _directory_entries(directory, before):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if _identity(os.fstat(fd)) != _identity(before):
            raise ValueError('inventory directory changed before open')
        with os.scandir(fd) as entries:
            yield entries
        if (_identity(os.fstat(fd)) != _identity(before) or
                _identity(directory.stat(follow_symlinks=False)) != _identity(before)):
            raise ValueError('inventory directory replaced during traversal')
    finally:
        os.close(fd)


@_operation
def _scan_inventory(roots: list[Path], *, workspace: _InventoryWorkspace, content_hashes: bool) -> dict:
    if type(content_hashes) is not bool:
        raise ValueError('content_hashes must be bool')
    roots = _roots(roots)
    _reset(workspace, content_hashes=content_hashes)
    count = files = 0
    for root in roots:
        s = root.stat(follow_symlinks=False)
        workspace._mutate('INSERT INTO pending VALUES (?,?,?)', (_key(root), str(s.st_dev), str(s.st_ino)))
    while item := workspace.connection.execute('SELECT path,device,inode FROM pending ORDER BY path LIMIT 1').fetchone():
        key, device, inode = item
        directory = Path(_name(key))
        _path(directory)
        before = directory.stat(follow_symlinks=False)
        if not stat.S_ISDIR(before.st_mode) or (str(before.st_dev), str(before.st_ino)) != (device, inode):
            raise ValueError('inventory directory changed')
        workspace._mutate('DELETE FROM pending WHERE path=?', (key,))
        with _directory_entries(directory, before) as entries:
            for entry in entries:
                path = directory/entry.name
                s = path.stat(follow_symlinks=False)
                if stat.S_ISLNK(s.st_mode):
                    raise ValueError('symlink retained inventory entry')
                if path == workspace.path or (workspace._hold_identity is not None and path == workspace.publication_hold):
                    workspace.check(retained_bytes=workspace._retained)
                    continue
                if not (stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode)):
                    raise ValueError('nonregular retained inventory entry')
                owner = _owner(path, roots)
                if s.st_dev != owner.stat().st_dev:
                    raise ValueError('undeclared filesystem crossing')
                if stat.S_ISDIR(s.st_mode):
                    # Explicit nested mounts are queued once, from their own root.
                    if path not in roots:
                        workspace._mutate('INSERT INTO pending VALUES (?,?,?)', (_key(path), str(s.st_dev), str(s.st_ino)))
                    continue
                stamp = json.dumps([s.st_size, s.st_mtime_ns, s.st_ctime_ns])
                prior = workspace.connection.execute('SELECT hash FROM inodes WHERE device=? AND inode=?',
                                                       (str(s.st_dev), str(s.st_ino))).fetchone()
                hashed = None
                if content_hashes:
                    hashed = prior[0] if prior else _stream_hash(path, buffer_bytes=workspace.buffer_bytes)
                if _observation(path.stat(follow_symlinks=False)) != _observation(s):
                    raise ValueError('inventory alias changed during scan')
                row = dict(path=str(path),device=s.st_dev,inode=s.st_ino,bytes=s.st_size,observed_sha256=hashed)
                files += _insert(workspace, row, stamp)
                count += 1
        if _identity(directory.stat(follow_symlinks=False)) != _identity(before):
            raise ValueError('inventory directory replaced')
    workspace._remember_directory()
    workspace.check(retained_bytes=workspace._retained)
    workspace._summary = dict(occupied_bytes=dict(workspace._retained), alias_count=count, file_count=files)
    return dict(workspace._summary, occupied_bytes=dict(workspace._retained))


def _iter_aliases(workspace: _InventoryWorkspace):
    workspace._require()
    try:
        if not workspace._hashes or workspace._summary is None or workspace.connection is None:
            raise ValueError('hashed inventory scan is unavailable')
        cursor = workspace.connection.execute('SELECT a.path,a.device,a.inode,i.size,i.hash FROM aliases a '
                    'JOIN inodes i ON i.device=a.device AND i.inode=a.inode ORDER BY a.path')
        try:
            for path, device, inode, size, hashed in cursor:
                yield dict(path=_name(path),device=int(device),inode=int(inode),bytes=int(size),observed_sha256=hashed)
        finally:
            cursor.close()
    except BaseException:
        workspace._failed = True
        raise


def _summary_fields(summary):
    _fields(summary, ('occupied_bytes', 'alias_count', 'file_count'))
    for key in ('alias_count', 'file_count'):
        _integer(summary[key], key)
    if type(summary['occupied_bytes']) is not dict:
        raise ValueError('invalid inventory occupied bytes')
    for device, size in summary['occupied_bytes'].items():
        _integer(device, 'device'); _integer(size, 'occupied bytes')


@_operation
def _stage_inventory(*, workspace: _InventoryWorkspace, summary: dict) -> dict:
    _summary_fields(summary)
    if summary != workspace._summary or workspace._staged is not None:
        raise ValueError('inventory staging summary/state mismatch')
    path = workspace.path/'aliases.jsonl'
    workspace._create_owned(path)
    hashed = hashlib.sha256(); size = 0
    with workspace._owned_writer(path) as stream:
        for row in _iter_aliases(workspace):
            raw = _codec(row)
            if len(raw) > workspace.record_bytes:
                raise InventoryResourceError('inventory row exceeds parser budget')
            workspace.check(retained_bytes=workspace._retained, next_growth_bytes=len(raw)+4096)
            stream.write(raw); hashed.update(raw); size += len(raw)
            workspace.check(retained_bytes=workspace._retained)
        stream.flush(); os.fsync(stream.fileno())
    workspace._staged = dict(path=path,sha256=hashed.hexdigest(),bytes=size,
                             occupied_bytes=dict(summary['occupied_bytes']),alias_count=summary['alias_count'],file_count=summary['file_count'])
    return dict(workspace._staged, occupied_bytes=dict(summary['occupied_bytes']))


def _publish_file(workspace, source, destination, hashed):
    identity, published = workspace._owned[source]
    if published is not None:
        raise ValueError('inventory staging file was already published')
    workspace._verify_file(source, identity)
    if _stream_hash(source, buffer_bytes=workspace.buffer_bytes) != hashed:
        raise ValueError('staged inventory bytes changed')
    parent = _path(destination.parent)
    before = parent.stat(follow_symlinks=False)
    if not stat.S_ISDIR(before.st_mode) or before.st_dev != workspace.device:
        raise ValueError('publication directory must be on workspace device')
    filesystem = os.statvfs(parent)
    # A hardlink transfers payload blocks, but creating its directory entry
    # can still allocate metadata. Reserve a measured conservative unit before
    # the link; only the observed allocation growth becomes retained cost.
    growth_unit = max(4096, before.st_blksize, filesystem.f_frsize, filesystem.f_bsize)
    workspace.check(retained_bytes=workspace._retained, next_growth_bytes=growth_unit)
    try:
        os.link(source, destination)
    except FileExistsError as error:
        # Even equal bytes are not adopted: this invocation owns no existing file.
        _stream_hash(destination, buffer_bytes=workspace.buffer_bytes)
        raise ValueError(f'immutable inventory publication conflicts at {destination}') from error
    workspace._owned[source] = (identity, destination)
    after = parent.stat(follow_symlinks=False)
    if not stat.S_ISDIR(after.st_mode) or _identity(after) != _identity(before):
        raise ValueError('publication directory changed during link')
    metadata_growth = max(0, _allocation(after) - _allocation(before))
    workspace._retained[workspace.device] = (workspace._retained.get(workspace.device, 0) +
                                            _allocation(source.stat()) + metadata_growth)
    workspace.durability.append(_sync_directory(destination.parent))
    workspace._verify_file(source, identity, destination)
    source.unlink()
    del workspace._owned[source]
    workspace._remember_directory()
    workspace.check(retained_bytes=workspace._retained)


@_operation
def _publish_inventory(output: Path, roots: list[Path], *, workspace: _InventoryWorkspace, staged: dict) -> dict:
    _fields(staged, ('path', 'sha256', 'bytes', 'occupied_bytes', 'alias_count', 'file_count'))
    _summary_fields({key: staged[key] for key in ('occupied_bytes', 'alias_count', 'file_count')})
    _integer(staged['bytes'], 'staged bytes'); _hash(staged['sha256'])
    if staged != workspace._staged or workspace.connection is not None:
        raise ValueError('inventory publication requires exact staging and released database')
    output = _path(output); roots = _roots(roots)
    _owner(output, roots)
    if output.parent.stat().st_dev != workspace.device:
        raise ValueError('inventory publication must remain on workspace device')
    stream_path = output.with_suffix('.inventory.aliases.jsonl')
    descriptor_path = output.with_suffix('.inventory.json')
    workspace.check(retained_bytes=workspace._retained)
    _publish_file(workspace, staged['path'], stream_path, staged['sha256'])
    descriptor = dict(schema_version=2,kind='resource_inventory_v2',storage_roots=[str(r) for r in roots],
                      encoding='canonical_jsonl_alias_v1',records=dict(path=str(stream_path),sha256=staged['sha256']),
                      alias_count=staged['alias_count'],file_count=staged['file_count'])
    raw = _codec(descriptor)
    if len(raw) > workspace.record_bytes:
        raise InventoryResourceError('inventory descriptor exceeds parser budget')
    private = workspace.path/'descriptor.json'
    workspace._create_owned(private)
    workspace.check(retained_bytes=workspace._retained,next_growth_bytes=len(raw)+4096)
    with workspace._owned_writer(private) as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    hashed = hashlib.sha256(raw).hexdigest()
    _publish_file(workspace, private, descriptor_path, hashed)
    return dict(path=str(descriptor_path),sha256=hashed)


def _reference(ref):
    _fields(ref, ('path','sha256')); _hash(ref['sha256'])
    return _canonical_path(ref['path'])


@_operation
def _read_inventory(ref: dict, *, roots: list[Path], workspace: _InventoryWorkspace,
                    retain_paths: bool = False) -> dict:
    if type(retain_paths) is not bool:
        raise ValueError('retain_paths must be bool')
    roots = _roots(roots)
    descriptor_path = _reference(ref)
    with _opened(descriptor_path) as (stream, _):
        raw = stream.read(workspace.record_bytes+1)
        if len(raw) > workspace.record_bytes:
            raise InventoryResourceError('inventory descriptor exceeds parser budget')
    if hashlib.sha256(raw).hexdigest() != ref['sha256']:
        raise ValueError('inventory descriptor hash mismatch')
    descriptor = _decode(raw)
    _fields(descriptor, ('schema_version','kind','storage_roots','encoding','records','alias_count','file_count'))
    if (type(descriptor['schema_version']) is not int or descriptor['schema_version'] != 2 or
            descriptor['kind'] != 'resource_inventory_v2' or descriptor['encoding'] != 'canonical_jsonl_alias_v1' or
            descriptor['storage_roots'] != [str(r) for r in roots]):
        raise ValueError('inventory descriptor identity')
    for key in ('alias_count','file_count'):
        _integer(descriptor[key], key)
    records = descriptor['records']; path = _reference(records)
    _reset(workspace, content_hashes=True)
    count = files = 0; previous = None; hashed = hashlib.sha256(); occupied = {}
    with _opened(path) as (stream, _):
        # Buffered readline has an explicit size ceiling; it cannot materialize
        # the backing stream or a path-sized alias group.
        reader = io.BufferedReader(stream, buffer_size=workspace.buffer_bytes)
        try:
            while raw := reader.readline(workspace.record_bytes+1):
                if len(raw) > workspace.record_bytes:
                    raise InventoryResourceError('inventory row exceeds parser budget')
                hashed.update(raw)
                row = _decode(raw)
                _fields(row, ('path','device','inode','bytes','observed_sha256'))
                for key in ('device','inode','bytes'):
                    _integer(row[key], key)
                _hash(row['observed_sha256'])
                observed = _canonical_path(row['path'])
                if raw != _codec(row) or (previous is not None and row['path'] <= previous):
                    raise ValueError('noncanonical/duplicate/unordered inventory row')
                if row['device'] != _owner(observed, roots).stat().st_dev:
                    raise ValueError('inventory device lacks declared root coverage')
                if retain_paths:
                    # Current inode/content may differ from the historical row.
                    with _opened(observed):
                        pass
                previous = row['path']
                files += _insert(workspace, row, occupied=occupied)
                count += 1
        finally:
            reader.detach()
    if hashed.hexdigest() != records['sha256']:
        raise ValueError('inventory backing hash mismatch')
    if count != descriptor['alias_count'] or files != descriptor['file_count']:
        raise ValueError('inventory counts mismatch')
    workspace._remember_directory()
    workspace.check(retained_bytes=workspace._retained)
    workspace._summary = dict(occupied_bytes=occupied,alias_count=count,file_count=files)
    return dict(workspace._summary, occupied_bytes=dict(occupied))
