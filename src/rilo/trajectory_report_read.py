"""Private, explicitly owned historical reads; no authority survives an operation.

Only completed semantic checks produce proofs. Decoded administrative JSON is
an independent LRU optimization, bounded to 64 MiB of recursively measured
Python objects. Arrays and row/curve JSON are never retained by that LRU.
Dependency records are interned once per owner; proofs contain their keys.
"""
from collections import OrderedDict
from contextlib import contextmanager
from dataclasses import dataclass
import copy
import hashlib
import json
from pathlib import Path
import sys

from .artifacts import IntegrityError, _read_from_bytes
from .configuration import fields, strict_object
from .provenance import canonical


def _size(value, seen=None):
    seen = set() if seen is None else seen
    if id(value) in seen:return 0
    seen.add(id(value)); total = sys.getsizeof(value)
    if isinstance(value, dict):total += sum(_size(k,seen)+_size(v,seen) for k,v in value.items())
    elif isinstance(value,(list,tuple)):total += sum(_size(v,seen) for v in value)
    return total


@dataclass(frozen=True)
class _ClosureView:
    references: tuple
    roots: tuple
    # Canonical immutable projections preserve nested admission and FIELD roles.
    record_contexts: tuple
    field_contexts: tuple
    bootstrap_roots: tuple = ()
    resource_inventories: tuple = ()
    resource_provisions: tuple = ()


@dataclass(frozen=True)
class _ReadProof:
    owner: object
    key: tuple
    payload: bytes
    dependencies: frozenset
    guards: frozenset
    completed: bool = True


@dataclass(frozen=True)
class _UnfinishedProof(_ReadProof):
    view: _ClosureView | None = None


@dataclass(frozen=True)
class _UnfinishedRead:
    _payload: bytes
    _view: _ClosureView
    proof: _UnfinishedProof | None

    def payload_copy(self):return json.loads(self._payload)
    def closure_view(self):return self._view


class _ReportReadScope:
    _JSON_LIMIT = 64 * 2**20

    def __init__(self):
        self._active=False; self._closed=False; self._identity=object()
        self._dependencies={}; self._dependency_keys={}; self._paths={}; self._guards=set()
        self._bootstrap_roots={}
        self._resource_inventories={};self._resource_provisions={}
        self._proofs={}; self._pending=set(); self._frames=[]; self._locations={}
        self._json=OrderedDict(); self._json_size=0

    def __enter__(self):
        if self._active or self._closed:raise IntegrityError('report read owner cannot be reopened')
        self._active=True
        return self

    def __exit__(self, exc_type, exc, tb):
        self._active=False; self._closed=True
        self._bootstrap_roots.clear()
        self._resource_inventories.clear();self._resource_provisions.clear()
        self._proofs.clear(); self._json.clear(); self._json_size=0
        self._dependencies.clear(); self._dependency_keys.clear(); self._paths.clear(); self._guards.clear()
        self._frames.clear(); self._pending.clear(); self._locations.clear()

    def _check(self):
        if not self._active or self._closed:raise IntegrityError('closed or inactive report read owner')

    @staticmethod
    def _path(ref,root=None):
        path=Path(ref['path'])
        if not path.is_absolute():
            if root is None or '..' in path.parts:raise IntegrityError('unanchored relative evidence')
            path=Path(root).absolute()/path
        if '..' in path.parts:raise IntegrityError('unsafe evidence path')
        return path.absolute()

    @staticmethod
    def _stat(path):
        if any(p.is_symlink() for p in (path,*path.parents)) or not path.is_file():
            raise IntegrityError('missing or symlinked report evidence')
        stat=path.stat()
        return stat.st_dev,stat.st_ino,stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns

    def _raw(self,path,expected=None):
        path=Path(path).absolute()
        if any(str(path)==json.loads(entry[2])['records']['path'] for entry in self._resource_inventories.values()):
            raise IntegrityError('typed inventory backing requires streamed validation')
        from .resource_provision import _provision_member
        for key,(_,memory,_) in self._resource_provisions.items():
            if _provision_member(dict(path=key[0],sha256=key[1]),dict(path=str(path)),memory_bytes=memory)=='records':
                raise IntegrityError('typed ancestor inventory backing requires streamed validation')
        before=self._stat(path)
        with path.open('rb') as stream:
            import os
            stat=os.fstat(stream.fileno())
            if (stat.st_dev,stat.st_ino)!=before[:2]:raise IntegrityError('evidence replaced during open')
            raw=stream.read()
        after=self._stat(path)
        if before!=after:raise IntegrityError('evidence changed during read')
        sha=hashlib.sha256(raw).hexdigest()
        if expected is not None and sha!=expected:raise IntegrityError('immutable evidence hash/path mismatch')
        return raw,sha,after[:2]

    def _record(self,path,sha,inode):
        key=(str(path),sha)
        key=self._dependency_keys.setdefault(key,key)
        previous=self._paths.get(str(path))
        if previous is not None and previous!=(sha,inode):raise IntegrityError('report evidence changed after pinning')
        self._paths[str(path)]=(sha,inode); self._dependencies[key]=inode
        for frame in self._frames:frame['dependencies'].add(key)
        return key

    def bytes(self,ref,*,root=None):
        self._check();fields(ref,{'path','sha256'},'immutable reference')
        if root is not None and not Path(ref['path']).is_absolute():root=self.location(root)
        path=self._path(ref,root)
        owner=self._resource_reference(dict(path=str(path),sha256=ref['sha256']))
        if owner and owner[2]=='records':raise IntegrityError('typed inventory backing requires streamed validation')
        raw,sha,inode=self._raw(path,ref['sha256']);self._record(path,sha,inode)
        return raw

    def pin(self,path):
        """Pin derived seal/index bytes before parsing; never refresh an expectation."""
        self._check();original=Path(path).absolute()
        if original.is_symlink():raise IntegrityError('symlinked input or derived evidence')
        path=original.parent.resolve()/original.name
        location=self._locations.setdefault(str(original),str(path))
        if location!=str(path):raise IntegrityError('input or derived evidence location changed')
        self._guard(('location',str(original),location))
        previous=self._paths.get(str(path))
        raw,sha,inode=self._raw(path,None if previous is None else previous[0])
        self._record(path,sha,inode)
        return dict(path=str(path),sha256=sha)

    def location(self,path):
        """Bind a cold validator's path-resolution observation, without reading
        origin content or requiring a path that the cold check does not require.
        """
        self._check();original=Path(path).absolute();resolved=str(original.resolve())
        expected=self._locations.setdefault(str(original),resolved)
        self._guard(('resolution',str(original),expected))
        return Path(expected)

    def _guard(self,guard):
        self._check()
        if guard[0]=='absent':
            path=Path(guard[1])
            if path.exists() or path.is_symlink():raise IntegrityError('forbidden report evidence marker present')
        elif guard[0] in ('location','resolution'):
            path=Path(guard[1])
            if (guard[0]=='location' and path.is_symlink()) or str(path.resolve())!=guard[2]:
                raise IntegrityError('pinned evidence location changed')
        else:raise IntegrityError('unknown report read guard')
        self._guards.add(guard)
        for frame in self._frames:frame['guards'].add(guard)

    def absent(self,path):
        self._guard(('absent',str(Path(path).absolute())))

    def read_input(self,path):return self.json(self.pin(path),retain=True)

    def json(self,ref,*,root=None,retain=False):
        if root is not None and not Path(ref['path']).is_absolute():root=self.location(root)
        raw=self.bytes(ref,root=root)
        key=(str(self._path(ref,root)),ref['sha256'],'strict-json')
        if key in self._json:
            value,size=self._json.pop(key);self._json[key]=(value,size)
            return copy.deepcopy(value)
        value=json.loads(raw.decode('utf-8'),object_pairs_hook=strict_object,
            parse_constant=lambda v:(_ for _ in ()).throw(ValueError(f'nonfinite JSON {v}')))
        if retain:
            size=_size(value)+_size(key)
            if size<=self._JSON_LIMIT:
                while self._json and self._json_size+size>self._JSON_LIMIT:
                    _,(_,old)=self._json.popitem(last=False);self._json_size-=old
                self._json[key]=(copy.deepcopy(value),size);self._json_size+=size
        return value

    def envelope(self,ref,kind):
        fields(ref,{'path','sha256'}|({'kind'} if 'kind' in ref else set()),'envelope reference')
        if ref.get('kind',kind)!=kind:raise IntegrityError('envelope expected kind mismatch')
        plain={k:ref[k] for k in ('path','sha256')}
        return _read_from_bytes(self.bytes(plain),kind,path=ref['path'])

    def mark_nonreusable(self,reason):
        self._check()
        for frame in self._frames:frame['nonreusable'].add(reason)

    def recheck(self,proof):
        self._check()
        if proof.owner is not self._identity or not proof.completed or self._proofs.get(proof.key) is not proof:
            raise IntegrityError('foreign or incomplete report proof')
        for path,sha in proof.dependencies:self.bytes(dict(path=path,sha256=sha))
        for guard in proof.guards:self._guard(guard)

    def bootstrap_samples(self,ref,*,memory_bytes=67108864):
        from .bootstrap_samples import read_bootstrap_samples
        self._check();self.mark_nonreusable('streamed bootstrap sample closure')
        result=read_bootstrap_samples(ref,memory_bytes=memory_bytes)
        key=(ref['path'],ref['sha256'])
        self._bootstrap_roots[key]=(dict(ref),memory_bytes)
        return result

    def resource_inventory(self,ref,*,memory_bytes=67108864):
        return self._resource_inventory(ref,memory_bytes=memory_bytes)

    def _resource_inventory(self,ref,*,memory_bytes=67108864,expected=None):
        from .resource_provision import _read_inventory_evidence
        self._check()
        descriptor,result,fingerprint=_read_inventory_evidence(ref,memory_bytes=memory_bytes)
        if expected is not None and fingerprint!=expected:raise IntegrityError('merged resource inventory identity changed')
        key=(ref['path'],ref['sha256']);entry=(memory_bytes,fingerprint,canonical(descriptor))
        prior=self._resource_inventories.get(key)
        if prior is not None and prior[1:]!=entry[1:]:raise IntegrityError('resource inventory identity changed')
        self._pin_resource(ref)
        self._resource_inventories[key]=entry
        self.mark_nonreusable('streamed resource inventory')
        return result

    def resource_provision(self,ref,*,config,memory_bytes=67108864):
        return self._resource_provision(ref,config=config,memory_bytes=memory_bytes)

    def _resource_provision(self,ref,*,config,memory_bytes=67108864,expected=None):
        from .resource_provision import _read_reference,_read_resource_provision,_read_provision_evidence,_config
        self._check()
        header=_read_reference(ref)
        if isinstance(header,dict) and header.get('kind')=='resource_provision_v1':
            if expected is not None:raise IntegrityError('typed resource chain requires provision v2')
            self.mark_nonreusable('historical resource provision')
            return _read_resource_provision(ref,config=config)
        config=_config(config)
        result,fingerprint,_=_read_provision_evidence(ref,config=config,memory_bytes=memory_bytes)
        if expected is not None and fingerprint!=expected:raise IntegrityError('merged resource provision identity changed')
        encoded=canonical(config);key=(ref['path'],ref['sha256'],hashlib.sha256(encoded).hexdigest())
        entry=(encoded,memory_bytes,fingerprint)
        prior=self._resource_provisions.get(key)
        if prior is not None and prior[2]!=fingerprint:raise IntegrityError('resource provision identity changed')
        # Full chain success precedes installing any root/child stream authority.
        with self._resource_registration():
            self.resource_inventory(result['inventory'],memory_bytes=memory_bytes)
            self._pin_resource(ref)
            self._resource_provisions[key]=entry
        self.mark_nonreusable('streamed resource provision chain')
        return result

    @contextmanager
    def _resource_registration(self):
        """Rollback only tentative typed roots and their pins, including nested admission."""
        self._check()
        inventories=dict(self._resource_inventories);provisions=dict(self._resource_provisions)
        frame=dict(dependencies=set(),guards=set(),nonreusable=set(),resource_paths={})
        self._frames.append(frame)
        try:yield
        except BaseException:
            self._resource_inventories=inventories;self._resource_provisions=provisions
            for path,prior in frame['resource_paths'].items():
                if prior is None and path in self._paths:
                    sha,_=self._paths.pop(path);dependency=(path,sha)
                    self._dependencies.pop(dependency,None);self._dependency_keys.pop(dependency,None)
                    for parent in self._frames:parent['dependencies'].discard(dependency)
            raise
        finally:self._frames.pop()

    def _pin_resource(self,ref):
        for frame in self._frames:
            frame['resource_paths'].setdefault(ref['path'],self._paths.get(ref['path']))
        self.bytes(ref)

    def _resource_reference(self,ref):
        """Intercept only children of successfully validated exact typed roots."""
        self._check()
        from .resource_provision import _read_provision_evidence,_provision_member
        for key,(memory,_,raw) in tuple(self._resource_inventories.items()):
            descriptor=json.loads(raw)
            if ref['path']==descriptor['records']['path']:
                if ref!=descriptor['records']:raise IntegrityError('resource backing owner hash mismatch')
                self.resource_inventory(dict(path=key[0],sha256=key[1]),memory_bytes=memory)
                return 'inventory',key,'records'
        # Root declarations stay ordinary flat references. Chain children are
        # looked up by a bounded pass, never expanded into a path/hash cache.
        if any(ref['path']==k[0] for k in self._resource_inventories) or any(ref['path']==k[0] for k in self._resource_provisions):return False
        for key,(config,memory,expected) in self._resource_provisions.items():
            role=_provision_member(dict(path=key[0],sha256=key[1]),ref,memory_bytes=memory)
            if role is None:continue
            _,fingerprint,matched=_read_provision_evidence(dict(path=key[0],sha256=key[1]),
                config=json.loads(config),memory_bytes=memory,member=ref)
            if fingerprint!=expected:raise IntegrityError('resource provision identity changed')
            if matched:return 'provision',key,role
        return False

    def verify_reference(self,ref):
        if not self._resource_reference(ref):self.bytes(ref)

    def barrier(self,references):
        self._check()
        for key,(config,memory,_) in tuple(self._resource_provisions.items()):
            self.resource_provision(dict(path=key[0],sha256=key[1]),config=json.loads(config),memory_bytes=memory)
        for key,(memory,_,_) in tuple(self._resource_inventories.items()):
            self.resource_inventory(dict(path=key[0],sha256=key[1]),memory_bytes=memory)
        for ref in references:self.verify_reference(ref)
        for path,sha in tuple(self._dependencies):self.bytes(dict(path=path,sha256=sha))
        for guard in tuple(self._guards):self._guard(guard)
        for ref,memory in self._bootstrap_roots.values():
            from .bootstrap_samples import read_bootstrap_samples
            read_bootstrap_samples(ref,memory_bytes=memory)

    def _validated(self, key, loader, *, unfinished=False):
        self._check()
        if key in self._pending:raise IntegrityError('cyclic in-progress report validation')
        if key in self._proofs:
            proof=self._proofs[key];self.recheck(proof)
            return (_UnfinishedRead(proof.payload,proof.view,proof) if unfinished else json.loads(proof.payload))
        frame=dict(dependencies=set(),guards=set(),nonreusable=set(),resource_paths={},
            resource_inventories=dict(self._resource_inventories),resource_provisions=dict(self._resource_provisions))
        self._pending.add(key);self._frames.append(frame)
        try:
            result=loader()
            payload,view=result if unfinished else (result,None)
            raw=canonical(payload)
            proof=None
            if not frame['nonreusable']:
                cls=_UnfinishedProof if unfinished else _ReadProof
                args=(self._identity,key,raw,frozenset(frame['dependencies']),frozenset(frame['guards']))
                proof=cls(*args,view=view) if unfinished else cls(*args)
                self._proofs[key]=proof
                # Validate the completed dependency set before granting authority.
                self.recheck(proof)
            return _UnfinishedRead(raw,view,proof) if unfinished else json.loads(raw)
        except BaseException:
            self._proofs.pop(key,None)
            self._resource_inventories=frame['resource_inventories']
            self._resource_provisions=frame['resource_provisions']
            for path,prior in frame['resource_paths'].items():
                if prior is None and path in self._paths:
                    sha,_=self._paths.pop(path);dependency=(path,sha)
                    self._dependencies.pop(dependency,None);self._dependency_keys.pop(dependency,None)
                    for parent in self._frames:parent['dependencies'].discard(dependency)
            raise
        finally:
            self._frames.pop();self._pending.remove(key)

    def _key(self,ref,role,mode=None):
        # Full declarations bind shape/expected kind as well as namespace and mode.
        # An added field must undergo the cold schema check, even on a hit.
        return (role,str(self._path(ref)),canonical(ref),mode)

    def unfinished(self,ref):
        from .trajectory_unfinished import _read_unfinished_stage
        # Plain and correctly typed refs request the same semantic contract.
        from .trajectory_unfinished import KIND
        if ref.get('kind',KIND)!=KIND:raise IntegrityError('unfinished reference kind changed')
        typed=dict(ref,kind=KIND)
        return self._validated(self._key(typed,'unfinished'),
            lambda:_read_unfinished_stage(ref,report_read=self),unfinished=True)

    def protocol(self,ref,*,sealed=False):
        from .trajectory_protocol import _validate_protocol
        if 'path' in ref and 'sha256' in ref:
            key=self._key(ref,'protocol',sealed)
            load=lambda:self.json(ref,retain=True)
        else:
            key=('protocol-inline',canonical(ref),sealed);load=lambda:copy.deepcopy(ref)
        return self._validated(key,lambda:_validate_protocol(load(),sealed=sealed,report_read=self))

    def stage_payload(self,ref,*,kind=None):
        # New physical provisions perform their own cold hash validation. Their
        # validators mark this read nonreusable until all dependencies are owned.
        from .trajectory_evidence import _read_stage_payload
        return self._validated(self._key(ref,'stage',kind),lambda:_read_stage_payload(ref,kind,report_read=self))

    def receipt_payload(self,ref,*,kind=None):
        from .trajectory_evidence import _read_receipt_payload
        return self._validated(self._key(ref,'receipt',kind),lambda:_read_receipt_payload(ref,kind,report_read=self))

    def recovery(self,ref):
        from .trajectory_recovery import _read_execution_recovery
        return self._validated(self._key(ref,'recovery'),lambda:_read_execution_recovery(ref,report_read=self))

    def oracle_operation(self,ref):
        from .trajectory_oracle_operations import read_oracle_operation
        return self._validated(self._key(ref,'oracle-operation'),
            lambda:read_oracle_operation(ref,report_read=self))

    def operation(self,ref):
        from .trajectory_unfinished import _read_operation_accounting,OPERATION_KIND
        return self._validated(self._key(dict(ref,kind=ref.get('kind',OPERATION_KIND)),'operation'),
            lambda:_read_operation_accounting(ref,report_read=self))
