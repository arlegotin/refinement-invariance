"""Immutable bootstrap batches, constant-state journals and external rank selection.

Working buffers are bounded separately from the process RSS enforced by the
operation owner. Sort scratch is retained: no provision inventory path is deleted.
A sealed manifest commits the ordered journal hash chain, not an in-memory list.
"""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct

import numpy as np
from .artifacts import IntegrityError, _atomic_write
from .configuration import fields
from .provenance import canonical, digest

KIND='bootstrap_samples_v1'
IDENTITY_FIELDS={'configuration_hash','source_tree_hash','protocol_hash','endpoint','rng_spec'}
MANIFEST_FIELDS={'schema_version','kind','identity','batches','count','chain','outer_start','percentiles','scratch_policy'}
CHUNK_FIELDS={'path','sha256','dtype','shape','count','repetition_start','repetition_stop','identity_hash'}
BEGIN_FIELDS={'schema_version','identity_hash','batch','repetition_start','count','previous'}
COMMIT_FIELDS={'schema_version','begin','chunk'}
MIN_MEMORY=65536


def _integer(value,label,minimum=0):
    if type(value) is not int or value<minimum:raise ValueError('invalid '+label)
    return value


def _identity(value):
    from .analysis import validate_rng_spec
    fields(value,IDENTITY_FIELDS,'bootstrap identity')
    for key in ('configuration_hash','source_tree_hash','protocol_hash'):
        if not isinstance(value[key],str) or re.fullmatch('[0-9a-f]{64}',value[key]) is None:raise ValueError('invalid '+key)
    if not isinstance(value['endpoint'],str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,63}',value['endpoint']):raise ValueError('invalid endpoint')
    validate_rng_spec(value['rng_spec'])
    return copy.deepcopy(value)


def _path(path):
    path=Path(path)
    if not path.is_absolute() or '..' in path.parts or any(p.is_symlink() for p in (path,*path.parents)):
        raise IntegrityError('unsafe bootstrap evidence path')
    return path


def _hash(path):
    path=_path(path)
    if not path.is_file():raise IntegrityError('missing bootstrap evidence')
    before=path.stat();h=hashlib.sha256()
    with path.open('rb',buffering=0) as stream:
        while block:=stream.read(8192):h.update(block)
    after=path.stat()
    if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns):
        raise IntegrityError('bootstrap evidence changed during read')
    return h.hexdigest()


def _json(path):
    path=_path(path)
    if not path.is_file() or path.stat().st_size>16384:raise IntegrityError('invalid bounded bootstrap record')
    from .configuration import read_json
    return read_json(path)


def _ref(path):return dict(path=str(path),sha256=_hash(path))


def _verify(ref):
    fields(ref,{'path','sha256'},'bootstrap file reference')
    path=_path(ref['path'])
    if _hash(path)!=ref['sha256']:raise IntegrityError('bootstrap evidence hash mismatch')
    return path


class BootstrapSamples:
    def __init__(self,root:Path,*,identity:dict,memory_bytes:int):
        self._initialize(root,identity,memory_bytes)
        # Never adopt orphan chunks or even fully committed units inside an
        # unclosed outer operation. A reader only accepts the sealed manifest.
        if self.root.exists() and any(self.root.iterdir()):raise IntegrityError('unclosed or existing bootstrap operation; no automatic resume')
        self.root.mkdir(parents=True,exist_ok=True)
        self._start=dict(schema_version=1,kind='bootstrap_operation_start_v1',identity=self.identity)
        _atomic_write(self.root/'operation-start.json',canonical(self._start),immutable=True)

    def _initialize(self,root,identity,memory_bytes):
        self.root=_path(Path(root).absolute());self.identity=_identity(identity)
        self.memory_bytes=_integer(memory_bytes,'memory bytes',MIN_MEMORY)
        self.count=0;self.batches=0;self.chain=None;self._pending=None;self._sealed=False
        self._percentiles=None;self.merge_passes=0;self.working_bytes=MIN_MEMORY;self._boundary=None

    def _name(self,prefix,index,suffix='json'):return self.root/f'{prefix}-{index:010d}.{suffix}'

    def begin_batch(self,identity,repetition_start,*,count:int):
        if _identity(identity)!=self.identity:raise IntegrityError('bootstrap identity mismatch')
        _integer(repetition_start,'repetition start');_integer(count,'batch count',1)
        if repetition_start+count>2**32:raise ValueError('whole bootstrap batch exceeds UInt32 repetition capacity')
        if self._sealed or self._pending is not None or repetition_start!=self.count:raise IntegrityError('noncontiguous or unclosed bootstrap batch')
        if 48*count+32768>self.memory_bytes:raise MemoryError('bootstrap batch exceeds working allowance')
        self.working_bytes=max(self.working_bytes,48*count+32768)
        token=dict(schema_version=1,identity_hash=digest(self.identity),batch=self.batches,
                   repetition_start=repetition_start,count=count,previous=self.chain)
        path=self._name('begin',self.batches)
        _atomic_write(path,canonical(token),immutable=True)
        self._pending=token
        return copy.deepcopy(token)

    def append_batch(self,values:np.ndarray,*,repetition_start:int)->dict:
        token=self._pending
        if self._sealed or token is None:raise IntegrityError('bootstrap publication requires durable begin')
        if (not isinstance(values,np.ndarray) or values.dtype!=np.dtype('<f8') or values.ndim!=1 or
                len(values)!=token['count'] or repetition_start!=token['repetition_start'] or not np.isfinite(values).all()):
            raise IntegrityError('bootstrap chunk dtype/count/range invalid')
        path=self._name('chunk',self.batches,'f64')
        _atomic_write(path,values.tobytes(order='C'),immutable=True)
        return dict(_ref(path),dtype='float64_le',shape=[len(values)],count=len(values),
            repetition_start=repetition_start,repetition_stop=repetition_start+len(values),identity_hash=digest(self.identity))

    def _check_chunk(self,ref,token):
        fields(ref,CHUNK_FIELDS,'bootstrap chunk')
        if (ref['path']!=str(self._name('chunk',token['batch'],'f64')) or ref['dtype']!='float64_le' or
                type(ref['count']) is not int or ref['count']!=token['count'] or type(ref['shape']) is not list or len(ref['shape'])!=1 or type(ref['shape'][0]) is not int or ref['shape']!=[token['count']] or
                type(ref['repetition_start']) is not int or type(ref['repetition_stop']) is not int or
                ref['repetition_start']!=token['repetition_start'] or ref['repetition_stop']!=token['repetition_start']+token['count'] or
                ref['identity_hash']!=digest(self.identity)):
            raise IntegrityError('bootstrap chunk identity/count/range changed')
        path=_verify({k:ref[k] for k in ('path','sha256')})
        if path.stat().st_size!=8*ref['count']:raise IntegrityError('bootstrap chunk byte count changed')
        return path

    def commit_batch(self,token,chunk_ref):
        if self._pending is None or token!=self._pending:raise IntegrityError('bootstrap commit token mismatch')
        self._check_chunk(chunk_ref,token)
        receipt=dict(schema_version=1,begin=_ref(self._name('begin',self.batches)),chunk=copy.deepcopy(chunk_ref))
        path=self._name('commit',self.batches)
        _atomic_write(path,canonical(receipt),immutable=True)
        self.chain=_hash(path);self.count+=token['count'];self.batches+=1
        self._pending=None;self._percentiles=None
        return receipt

    def read_committed_batches(self,identity):
        if _identity(identity)!=self.identity:raise IntegrityError('bootstrap journal identity mismatch')
        if self._pending is not None:raise IntegrityError('unclosed bootstrap batch')
        count=0;previous=None
        for index in range(self.batches):
            begin=self._name('begin',index);commit=self._name('commit',index)
            token=_json(begin);fields(token,BEGIN_FIELDS,'bootstrap begin')
            expected=dict(schema_version=1,identity_hash=digest(self.identity),batch=index,repetition_start=count,
                          count=token['count'],previous=previous)
            _integer(token['count'],'batch count',1)
            for key in ('batch','repetition_start'):_integer(token[key],key)
            if token!=expected or type(token['schema_version']) is not int or count+token['count']>2**32:
                raise IntegrityError('bootstrap journal order/identity/range changed')
            receipt=_json(commit);fields(receipt,COMMIT_FIELDS,'bootstrap commit')
            if type(receipt['schema_version']) is not int or receipt['schema_version']!=1 or receipt['begin']!=_ref(begin):raise IntegrityError('bootstrap journal begin changed')
            self._check_chunk(receipt['chunk'],token)
            count+=token['count'];previous=_hash(commit)
            yield receipt
        if count!=self.count or previous!=self.chain:raise IntegrityError('bootstrap journal terminal count/chain changed')

    def iter_batches(self):
        for receipt in self.read_committed_batches(self.identity):
            ref=receipt['chunk']
            if 48*ref['count']+32768>self.memory_bytes:raise MemoryError('retained batch exceeds working allowance')
            self.working_bytes=max(self.working_bytes,48*ref['count']+32768)
            values=np.fromfile(ref['path'],dtype='<f8',count=ref['count'])
            if not np.isfinite(values).all():raise IntegrityError('nonfinite retained bootstrap sample')
            values.setflags(write=False)
            yield values

    def _inventory(self):
        # Count names through scandir, never materialize a growing directory list.
        expected=3*self.batches+1+int(self._sealed);seen=0
        with os.scandir(self.root) as entries:
            for entry in entries:
                if entry.name=='sort-scratch' and entry.is_dir(follow_symlinks=False):continue
                if not entry.is_file(follow_symlinks=False):raise IntegrityError('unexpected bootstrap evidence entry')
                if entry.name in ('operation-start.json','manifest.json'):seen+=1;continue
                match=re.fullmatch(r'(begin|commit|chunk)-(\d{10})\.(json|f64)',entry.name)
                if not match or int(match[2])>=self.batches or match[3]!=('f64' if match[1]=='chunk' else 'json'):
                    raise IntegrityError('orphan or unknown bootstrap evidence')
                seen+=1
        if seen!=expected:raise IntegrityError('incomplete bootstrap evidence directory')

    def percentiles(self,probabilities:tuple[float,...])->list[float]:
        if not isinstance(probabilities,tuple) or not 1<=len(probabilities)<=16 or any(type(p) not in (int,float) or not math.isfinite(p) or not 0<=p<=1 for p in probabilities):raise ValueError('bounded percentile probabilities required')
        if self.count==0:raise ValueError('empty bootstrap samples')
        self._inventory()
        scratch=self.root/'sort-scratch';scratch.mkdir(exist_ok=True)
        # One sorted run per immutable batch. No chunk descriptor list, heap or
        # mmap; merge fan-in is exactly two with three fixed 8 KiB buffers.
        for index,values in enumerate(self.iter_batches()):
            if self._boundary is not None:self._boundary('bootstrap_sort_run')
            target=scratch/f'0-{index:010d}.f64'
            ordered=np.sort(values)
            raw=ordered.tobytes()
            if target.exists():
                if _hash(target)!=hashlib.sha256(raw).hexdigest():raise IntegrityError('sorted scratch changed')
            else:_atomic_write(target,raw,immutable=True)
        runs=self.batches;level=0
        while runs>1:
            for index in range((runs+1)//2):
                if self._boundary is not None:self._boundary('bootstrap_merge_run')
                left=scratch/f'{level}-{2*index:010d}.f64'
                right=scratch/f'{level}-{2*index+1:010d}.f64' if 2*index+1<runs else None
                self._merge(left,right,scratch/f'{level+1}-{index:010d}.f64')
            runs=(runs+1)//2;level+=1
        self.merge_passes=level
        result=[]
        with (scratch/f'{level}-0000000000.f64').open('rb',buffering=0) as stream:
            for p in probabilities:
                rank=(self.count-1)*p;low=math.floor(rank);high=math.ceil(rank)
                stream.seek(8*low);a=struct.unpack('<d',stream.read(8))[0]
                stream.seek(8*high);b=struct.unpack('<d',stream.read(8))[0]
                # Match NumPy's linear _lerp including its upper-half branch.
                weight=rank-low;delta=b-a
                result.append(b-delta*(1-weight) if weight>=.5 else a+delta*weight)
        if not all(math.isfinite(v) for v in result):raise ValueError('NUMERICAL_UNRESOLVED: pooled percentile')
        if probabilities==(.025,.975):self._percentiles=tuple(result)
        return result

    @staticmethod
    def _merge(left,right,target):
        from contextlib import ExitStack
        # Verify an existing run while merging its inputs, without making a
        # duplicate physical file. Retained scratch is never deleted.
        existing=target.exists();temporary=target.with_suffix('.partial')
        if temporary.exists():raise IntegrityError('unclosed external merge')
        def numbers(path):
            if path is not None:
                with _path(path).open('rb',buffering=8192) as stream:
                    while raw:=stream.read(8):yield struct.unpack('<d',raw)[0]
        a=numbers(left);b=numbers(right);x=next(a,None);y=next(b,None)
        with ExitStack() as stack:
            stream=stack.enter_context((_path(target) if existing else temporary).open('rb' if existing else 'xb',buffering=8192))
            while x is not None or y is not None:
                if y is None or x is not None and x<=y:value=x;x=next(a,None)
                else:value=y;y=next(b,None)
                raw=struct.pack('<d',value)
                if existing:
                    if stream.read(8)!=raw:raise IntegrityError('merged scratch changed')
                else:stream.write(raw)
            if existing:
                if stream.read(1):raise IntegrityError('merged scratch has an unknown tail')
            else:stream.flush();os.fsync(stream.fileno())
        if not existing:
            os.rename(temporary,target)
            fd=os.open(target.parent,os.O_RDONLY)
            try:os.fsync(fd)
            finally:os.close(fd)

    def seal(self)->dict:
        if self._sealed: return dict(_ref(self.root/'manifest.json'),kind=KIND)
        if self._pending is not None:raise IntegrityError('unclosed bootstrap batch')
        if not self.batches:raise IntegrityError('cannot seal empty bootstrap evidence')
        self._inventory()
        for _ in self.read_committed_batches(self.identity):pass
        quantiles=self.percentiles((.025,.975)) if self._percentiles is None else list(self._percentiles)
        manifest=dict(schema_version=1,kind=KIND,identity=self.identity,batches=self.batches,count=self.count,
            chain=self.chain,outer_start=_ref(self.root/'operation-start.json'),percentiles=quantiles,
            scratch_policy='retain_all_sort_scratch_v1')
        _atomic_write(self.root/'manifest.json',canonical(manifest),immutable=True);self._sealed=True
        return dict(_ref(self.root/'manifest.json'),kind=KIND)


def read_bootstrap_samples(ref:dict,*,memory_bytes:int)->BootstrapSamples:
    fields(ref,{'path','sha256','kind'},'bootstrap samples reference')
    if ref['kind']!=KIND:raise IntegrityError('bootstrap sample kind changed')
    path=_verify({k:ref[k] for k in ('path','sha256')})
    if path.name!='manifest.json':raise IntegrityError('bootstrap manifest relocated')
    value=_json(path);fields(value,MANIFEST_FIELDS,'bootstrap sample manifest')
    if (type(value['schema_version']) is not int or value['schema_version']!=1 or value['kind']!=KIND or
            value['scratch_policy']!='retain_all_sort_scratch_v1'):raise IntegrityError('bootstrap manifest schema changed')
    result=BootstrapSamples.__new__(BootstrapSamples);result._initialize(path.parent,value['identity'],memory_bytes)
    result.batches=_integer(value['batches'],'batch count',1);result.count=_integer(value['count'],'sample count',1)
    if result.batches>result.count or result.count>2**32:raise IntegrityError('bootstrap manifest counts outside capacity')
    result.chain=value['chain'];result._sealed=True
    if value['outer_start']!=_ref(path.parent/'operation-start.json'):raise IntegrityError('bootstrap outer operation changed')
    if _json(_verify(value['outer_start']))!=dict(schema_version=1,kind='bootstrap_operation_start_v1',identity=result.identity):raise IntegrityError('bootstrap outer identity changed')
    if not isinstance(value['percentiles'],list) or len(value['percentiles'])!=2 or not all(type(x) in (float,int) and math.isfinite(x) for x in value['percentiles']):raise IntegrityError('bootstrap manifest percentiles invalid')
    result._percentiles=tuple(value['percentiles']);result._inventory()
    for _ in result.iter_batches():pass
    return result


def iter_bootstrap_files(ref,*,memory_bytes=67108864):
    """Stream validated semantic children, then retained scratch, for alias checks."""
    samples=read_bootstrap_samples(ref,memory_bytes=memory_bytes)
    yield samples.root/'manifest.json'
    yield samples.root/'operation-start.json'
    for index,receipt in enumerate(samples.read_committed_batches(samples.identity)):
        yield samples._name('begin',index)
        yield samples._name('commit',index)
        yield Path(receipt['chunk']['path'])
    scratch=samples.root/'sort-scratch'
    if scratch.exists():
        with os.scandir(scratch) as entries:
            for entry in entries:
                if not entry.is_file(follow_symlinks=False):raise IntegrityError('unsafe bootstrap scratch entry')
                yield Path(entry.path)


def sample_roots_in_references(references):
    """Recognize only small typed manifest roots in an existing flat closure."""
    for ref in references:
        path=Path(ref['path'])
        if path.name=='manifest.json' and path.stat().st_size<=16384:
            value=_json(path)
            if isinstance(value,dict) and value.get('kind')==KIND:
                yield dict(path=ref['path'],sha256=ref['sha256'],kind=KIND)
