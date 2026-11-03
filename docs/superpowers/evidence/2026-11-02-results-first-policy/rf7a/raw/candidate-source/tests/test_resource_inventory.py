"""Synthetic filesystem contracts; these fixtures make no machine-capacity claim."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

MiB = 1024 ** 2


def codec(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii') + b'\n'


def ref(path):
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def guard(root, **changes):
    free = shutil.disk_usage(root).free
    result = dict(root=root, free_bytes=free, reserve_bytes=free-free*7//10,
                  envelope_bytes=None, retained_baseline_bytes=0, planned_growth_bytes=0)
    result.update(changes)
    return result


class ResourceInventoryTests(unittest.TestCase):
    def module(self):
        self.assertIsNotNone(importlib.util.find_spec('rilo.resource_inventory'),
                             'standalone bounded inventory interface is required')
        from rilo import resource_inventory
        return resource_inventory

    def workspace(self, m, root, **kwargs):
        return m._InventoryWorkspace(root, memory_bytes=16*MiB, allowance_bytes=512*MiB,
                    guards=kwargs.pop('guards', {root.stat().st_dev: guard(root)}), **kwargs)

    def publish(self, m, root):
        with self.workspace(m, root) as w:
            summary = m._scan_inventory([root], workspace=w, content_hashes=True)
            staged = m._stage_inventory(workspace=w, summary=summary)
            w.release_database()
            reference = m._publish_inventory(root/'receipt.json', [root], workspace=w, staged=staged)
        return reference, summary

    def test_stream_roundtrip_preserves_every_alias_and_unique_bytes(self):
        m = self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve(); child = root/'child'; child.mkdir(); (root/'empty').mkdir()
            (child/'data').write_bytes(b'abc'); os.link(child/'data', root/'alias')
            expected = dict(occupied_bytes={root.stat().st_dev: 3}, alias_count=2, file_count=1)
            with self.workspace(m, root) as w:
                summary = m._scan_inventory([root, child, root, root/'empty'], workspace=w, content_hashes=True)
                self.assertEqual(summary, expected)
                rows = list(m._iter_aliases(w))
                self.assertEqual([r['path'] for r in rows], [str(root/'alias'), str(child/'data')])
                self.assertEqual({r['observed_sha256'] for r in rows}, {hashlib.sha256(b'abc').hexdigest()})
                staged = m._stage_inventory(workspace=w, summary=summary)
                self.assertEqual(set(staged), {'path','sha256','bytes','occupied_bytes','alias_count','file_count'})
                self.assertEqual(staged['path'].read_bytes(), b''.join(map(codec, rows)))
                w.release_database()
                reference = m._publish_inventory(root/'receipt.json', [root], workspace=w, staged=staged)
            descriptor = json.loads(Path(reference['path']).read_text())
            self.assertEqual(set(descriptor), {'schema_version','kind','storage_roots','encoding','records','alias_count','file_count'})
            self.assertEqual((descriptor['schema_version'],descriptor['kind'],descriptor['encoding']),
                             (2,'resource_inventory_v2','canonical_jsonl_alias_v1'))
            (child/'data').write_bytes(b'changed mutable payload')
            with self.workspace(m, root) as w:
                self.assertEqual(m._read_inventory(reference, roots=[root], workspace=w), expected)
            with self.workspace(m, root) as w:
                self.assertEqual(m._read_inventory(reference, roots=[root], workspace=w, retain_paths=True), expected)
            for name in [root/'alias', child/'data']:
                surviving = child/'data' if name == root/'alias' else root/'alias'
                name.unlink()
                with self.workspace(m, root) as w, self.assertRaises(ValueError):
                    m._read_inventory(reference, roots=[root], workspace=w, retain_paths=True)
                os.link(surviving, name)
            replacement=root/'replacement';replacement.write_bytes(b'atomic mutable checkpoint')
            os.replace(replacement,child/'data')
            with self.workspace(m, root) as w:
                self.assertEqual(m._read_inventory(reference, roots=[root], workspace=w, retain_paths=True), expected)

    def test_many_aliases_unsigned_identity_and_unicode_order(self):
        m = self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve(); data=root/'data';data.write_bytes(b'abc')
            names=['quote"','line\n','é','\U00010000','\ue000','back\\slash']+[f'a{i:05}' for i in range(1200)]
            for name in names: os.link(data, root/name)
            surrogate = os.fsdecode(b'bad-\xff')
            try:
                os.link(data, root/surrogate)
            except (OSError, UnicodeError) as error:
                print('SURROGATE_FILESYSTEM_UNAVAILABLE '+repr(error))
                # Still verify the exact surrogate wire codec below.
                self.assertEqual(json.loads(codec({'path':surrogate}))['path'],surrogate)
            else:
                names.append(surrogate)
            original=Path.stat
            # Unsigned identities are exercised through rehashed, independently encoded wire rows.
            reference, expected=self.publish(m,root)
            descriptor=json.loads(Path(reference['path']).read_text()); stream=Path(descriptor['records']['path'])
            rows=[json.loads(line) for line in stream.read_bytes().splitlines()]
            self.assertEqual([r['path'] for r in rows], sorted(str(root/n) for n in names+['data']))
            self.assertEqual(expected['occupied_bytes'],{root.stat().st_dev:3})
            # Even filesystems rejecting raw byte names must validate their
            # historical escaped wire representation and indexed ordering.
            if surrogate not in names:
                rows.append(dict(rows[0],path=str(root/surrogate)))
                rows.sort(key=lambda row:row['path'])
                descriptor['alias_count']+=1
            unsigned=2**63+17
            for row in rows: row.update(device=unsigned,inode=unsigned+1)
            stream.write_bytes(b''.join(map(codec,rows)));descriptor['records']=ref(stream)
            Path(reference['path']).write_bytes(codec(descriptor));reference=ref(Path(reference['path']))
            def stat(path,*args,**kwargs):
                s=original(path,*args,**kwargs)
                if path==root:
                    attrs={k:getattr(s,k) for k in dir(s) if k.startswith('st_')};attrs['st_dev']=unsigned
                    return SimpleNamespace(**attrs)
                return s
            with self.workspace(m,root) as w, patch.object(Path,'stat',stat):
                result=m._read_inventory(reference, roots=[root], workspace=w)
                self.assertEqual(result,dict(occupied_bytes={unsigned:3},alias_count=len(rows),file_count=1))
                self.assertEqual(list(m._iter_aliases(w)),rows)

    def test_declared_nested_device_and_undeclared_directory_crossing(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();nested=root/'a-mount';nested.mkdir();(nested/'file').write_bytes(b'abc')
            original=Path.stat;device=original(root).st_dev+1
            def stat(path,*args,**kwargs):
                s=original(path,*args,**kwargs)
                if path.is_relative_to(nested):
                    attrs={k:getattr(s,k) for k in dir(s) if k.startswith('st_')};attrs['st_dev']=device
                    return SimpleNamespace(**attrs)
                return s
            original_open=os.open;original_fstat=os.fstat;opened_paths={}
            def opened(path,flags,*args,**kwargs):
                fd=original_open(path,flags,*args,**kwargs);opened_paths[fd]=Path(path);return fd
            def fstat(fd):
                result=original_fstat(fd)
                if opened_paths.get(fd,root).is_relative_to(nested):
                    attrs={k:getattr(result,k) for k in dir(result) if k.startswith('st_')};attrs['st_dev']=device
                    return SimpleNamespace(**attrs)
                return result
            with patch.object(Path,'stat',stat),patch.object(m.os,'open',side_effect=opened),patch.object(m.os,'fstat',side_effect=fstat):
                guards={root.stat().st_dev:guard(root),device:guard(nested)}
                with self.workspace(m,root,guards=guards) as w:
                    result=m._scan_inventory([root,nested],workspace=w,content_hashes=False)
                    self.assertEqual(result,dict(occupied_bytes={device:3},alias_count=1,file_count=1))
                    with self.assertRaises(ValueError):list(m._iter_aliases(w))
                with self.workspace(m,root,guards=guards) as w,self.assertRaisesRegex(ValueError,'crossing'):
                    m._scan_inventory([root],workspace=w,content_hashes=False)

    def test_spill_cannot_borrow_other_device_capacity(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp).resolve();root=base/'root';root.mkdir();other=base/'other';other.mkdir()
            device=root.stat().st_dev;original=Path.stat
            def stat(path,*args,**kwargs):
                result=original(path,*args,**kwargs)
                if path.is_relative_to(other):
                    attrs={k:getattr(result,k) for k in dir(result) if k.startswith('st_')};attrs['st_dev']=device+1
                    return SimpleNamespace(**attrs)
                return result
            with patch.object(Path,'stat',stat):
                guards={device:guard(root),device+1:guard(other,free_bytes=10**12,reserve_bytes=0)}
                with self.workspace(m,root,guards=guards) as w:
                    def free(path):return SimpleNamespace(free=10**12 if Path(path).is_relative_to(other) else 1)
                    with patch.object(m.shutil,'disk_usage',side_effect=free):
                        self.assertEqual(m.shutil.disk_usage(other).free,10**12)
                        with self.assertRaises(m.InventoryResourceError):w.check(retained_bytes={},next_growth_bytes=4096)
                with self.assertRaises(m.InventoryResourceError):
                    with self.workspace(m,root,guards={device:guard(root,free_bytes=1,reserve_bytes=1)}):pass

    def test_owned_workspace_lifecycle_and_no_recursive_inventory(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();(root/'bootstrap-sort-scratch').write_bytes(b'keep')
            old=root/'.old-work';old.mkdir();(old/'db').write_bytes(b'orphan')
            oldhold=root/'.old-hold';oldhold.write_bytes(b'old')
            hold=root/'.pending'
            with self.workspace(m,root,publication_hold=hold) as w:
                owned=w.path
                result=m._scan_inventory([root],workspace=w,content_hashes=True)
                self.assertEqual(result['occupied_bytes'],{root.stat().st_dev:13})
                self.assertEqual(result['alias_count'],3)
                self.assertTrue(hold.is_file())
                self.assertGreater(w._transient_bytes(),0)
            self.assertFalse(owned.exists());self.assertTrue(hold.exists());self.assertTrue(old.exists())
            self.assertEqual((root/'bootstrap-sort-scratch').read_bytes(),b'keep')
            with self.assertRaises((ValueError,FileExistsError)):
                with self.workspace(m,root,publication_hold=hold):pass
            hold.unlink()
            with self.workspace(m,root,publication_hold=hold) as w:
                w.release_database();w.release_publication_hold();self.assertFalse(hold.exists())
            for attack in ('unexpected','alias','symlink','hold_alias'):
                with self.subTest(attack=attack):
                    hold=root/('.pending-'+attack)
                    with self.workspace(m,root,publication_hold=hold) as w:
                        if attack=='unexpected':(w.path/'foreign').write_bytes(b'x')
                        elif attack=='alias':os.link(w.database_path,root/'db-alias')
                        elif attack=='hold_alias':os.link(hold,root/'hold-alias')
                        else:(w.path/'foreign').symlink_to(root/'bootstrap-sort-scratch')
                        with self.assertRaises(ValueError):m._scan_inventory([root],workspace=w,content_hashes=False)
                    self.assertTrue(hold.exists())
                    if (root/'db-alias').exists():(root/'db-alias').unlink()
                    if (root/'hold-alias').exists():(root/'hold-alias').unlink()
                    shutil.rmtree(w.path,ignore_errors=True)

    def test_transient_growth_does_not_discharge_retained_forecast(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();device=root.stat().st_dev
            with self.workspace(m,root) as w:
                w.guards[device].update(reserve_bytes=100,planned_growth_bytes=200,retained_baseline_bytes=1000)
                with patch.object(m.shutil,'disk_usage',return_value=SimpleNamespace(free=299)):
                    with self.assertRaises(m.InventoryResourceError):w.check(retained_bytes={device:1000})
            with self.workspace(m,root) as w:
                w.guards[device].update(reserve_bytes=100,planned_growth_bytes=200,retained_baseline_bytes=1000)
                with patch.object(m.shutil,'disk_usage',return_value=SimpleNamespace(free=200)):
                    w.check(retained_bytes={device:1100})
                    with self.assertRaises(m.InventoryResourceError):w.check(retained_bytes={device:1100},next_growth_bytes=1)

    def test_stream_tamper_and_open_races_reject(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();(root/'a').write_bytes(b'abc');os.link(root/'a',root/'b')
            reference,_=self.publish(m,root);dp=Path(reference['path']);desc=json.loads(dp.read_text())
            stream=Path(desc['records']['path']);original=stream.read_bytes();rows=[json.loads(x) for x in original.splitlines()]
            mutations=[original+codec(rows[-1]),b''.join(map(codec,reversed(rows))),original.rstrip(b'\n'),original+b'\n',
                codec(dict(rows[0],bytes=True))+codec(rows[1]),codec(dict(rows[0],extra=1))+codec(rows[1]),
                codec(dict(rows[0],bytes=4))+codec(rows[1]),codec(dict(rows[0],observed_sha256='0'*64))+codec(rows[1]),
                original.replace(b'"bytes":3',b'"bytes":3,"bytes":3',1),original.replace(b'"bytes":3',b'"bytes":NaN',1)]
            for raw in mutations:
                stream.write_bytes(raw);desc['records']=ref(stream);dp.write_bytes(codec(desc))
                with self.workspace(m,root) as w,self.assertRaises(ValueError):m._read_inventory(ref(dp),roots=[root],workspace=w)
            stream.write_bytes(original);desc['records']=ref(stream)
            for change in ({'alias_count':3},{'file_count':True},{'schema_version':True},{'extra':1}):
                dp.write_bytes(codec(dict(desc,**change)))
                with self.workspace(m,root) as w,self.assertRaises(ValueError):m._read_inventory(ref(dp),roots=[root],workspace=w)
            path=root/'race';path.write_bytes(b'old');original_open=os.open
            def race_open(name,flags,*args,**kwargs):
                if Path(name)==path:
                    path.unlink();path.write_bytes(b'new')
                return original_open(name,flags,*args,**kwargs)
            with patch.object(m.os,'open',side_effect=race_open),self.assertRaises(ValueError):m._stream_hash(path,buffer_bytes=64)

    def test_no_clobber_publication_failure_retains_immutable_files(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();(root/'a').write_bytes(b'abc')
            hold=root/'.pending';output=root/'receipt.json'
            with self.workspace(m,root,publication_hold=hold) as w:
                summary=m._scan_inventory([root],workspace=w,content_hashes=True)
                staged=m._stage_inventory(workspace=w,summary=summary);w.release_database()
                original_link=os.link
                def fail_descriptor(source,dest,*args,**kwargs):
                    if Path(dest)==output.with_suffix('.inventory.json'):raise OSError('injected link failure')
                    return original_link(source,dest,*args,**kwargs)
                with patch.object(m.os,'link',side_effect=fail_descriptor),self.assertRaises((OSError,ValueError)):
                    m._publish_inventory(output,[root],workspace=w,staged=staged)
            self.assertTrue(output.with_suffix('.inventory.aliases.jsonl').exists());self.assertTrue(hold.exists())
            self.assertFalse(output.exists());self.assertFalse(output.with_suffix('.inventory.json').exists())
            with self.workspace(m,root) as w:
                summary=m._scan_inventory([root],workspace=w,content_hashes=True)
                staged=m._stage_inventory(workspace=w,summary=summary);w.release_database()
                with self.assertRaises(ValueError):m._publish_inventory(output,[root],workspace=w,staged=staged)

    def test_single_directory_iterator_and_indexed_sql(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();(root/'a').mkdir();(root/'a'/'data').write_bytes(b'x')
            original=m.os.scandir;active=0
            @contextlib.contextmanager
            def scandir(path):
                nonlocal active
                self.assertEqual(active,0,'only one scandir may remain open')
                active+=1
                try:
                    with original(path) as entries:yield entries
                finally:active-=1
            with self.workspace(m,root) as w,patch.object(m.os,'scandir',side_effect=scandir):
                m._scan_inventory([root],workspace=w,content_hashes=True)
                for query in ('SELECT path,device,inode FROM pending ORDER BY path LIMIT 1',
                    'SELECT a.path,a.device,a.inode,i.size,i.hash FROM aliases a JOIN inodes i ON i.device=a.device AND i.inode=a.inode ORDER BY a.path'):
                    plan=list(w.connection.execute('EXPLAIN QUERY PLAN '+query))
                    self.assertFalse(any('TEMP' in row[3] for row in plan),plan)
                for pragma,expected in [('page_size',4096),('mmap_size',0),('journal_mode','off'),('synchronous',0)]:
                    self.assertEqual(w.connection.execute('PRAGMA '+pragma).fetchone()[0],expected)
                w.connection.execute("INSERT INTO history VALUES (X'01')")
                m._scan_inventory([root],workspace=w,content_hashes=False)
                self.assertEqual(w.connection.execute('SELECT count(*) FROM history').fetchone()[0],1)

    def test_read_budget_io_failure_and_invalidated_workspace(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();(root/'data').write_bytes(b'abc')
            reference,_=self.publish(m,root);dp=Path(reference['path']);desc=json.loads(dp.read_text());stream=Path(desc['records']['path'])
            stream.write_bytes(b' '*(MiB+1));desc['records']=ref(stream);dp.write_bytes(codec(desc))
            with self.workspace(m,root) as w:
                with self.assertRaises(m.InventoryResourceError):m._read_inventory(ref(dp),roots=[root],workspace=w)
                with self.assertRaises(ValueError):w.check(retained_bytes={})
            hold=root/'.pending'
            with self.workspace(m,root,publication_hold=hold) as w:
                summary=m._scan_inventory([root],workspace=w,content_hashes=True)
                with patch.object(m.os,'fsync',side_effect=OSError('injected fsync failure')),self.assertRaises((OSError,ValueError)):
                    m._stage_inventory(workspace=w,summary=summary)
                with self.assertRaises(ValueError):w.release_publication_hold()
            self.assertTrue(hold.exists());self.assertTrue(stream.exists())

    def test_closed_internal_summaries_reject_boolean_counts(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();(root/'data').write_bytes(b'x')
            for target in ('summary','staged'):
                with self.workspace(m,root) as w:
                    summary=m._scan_inventory([root],workspace=w,content_hashes=True)
                    if target=='summary':
                        summary['file_count']=True
                        with self.assertRaises(ValueError):m._stage_inventory(workspace=w,summary=summary)
                    else:
                        staged=m._stage_inventory(workspace=w,summary=summary)
                        staged['file_count']=True;w.release_database()
                        with self.assertRaises(ValueError):m._publish_inventory(root/'receipt.json',[root],workspace=w,staged=staged)

    def test_bounded_reads_and_replacement_after_read(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();data=root/'data';data.write_bytes(b'abc')
            reference,expected=self.publish(m,root);original=m._opened;reads=[]
            class Bounded(io.RawIOBase):
                def __init__(self,raw):self.raw=raw
                def readable(self):return True
                def fileno(self):return self.raw.fileno()
                def read(self,size=-1):
                    self_test.assertGreaterEqual(size,0,'whole-file reads are forbidden')
                    reads.append(size);return self.raw.read(size)
                def readinto(self,buffer):
                    reads.append(len(buffer));return self.raw.readinto(buffer)
            self_test=self
            @contextlib.contextmanager
            def checked(path):
                with original(path) as (raw,before):yield Bounded(raw),before
            with self.workspace(m,root) as w,patch.object(m,'_opened',side_effect=checked):
                self.assertEqual(m._read_inventory(reference,roots=[root],workspace=w),expected)
                self.assertEqual(m._stream_hash(data,buffer_bytes=2),hashlib.sha256(b'abc').hexdigest())
                self.assertEqual(m._stream_hash(data,buffer_bytes=2*MiB),hashlib.sha256(b'abc').hexdigest())
                self.assertLessEqual(max(reads),w.record_bytes+1)
            @contextlib.contextmanager
            def replaced(path):
                with original(path) as pair:
                    yield pair
                    if Path(path)==data:
                        data.unlink();data.write_bytes(b'new')
            with patch.object(m,'_opened',side_effect=replaced),self.assertRaises(ValueError):m._stream_hash(data,buffer_bytes=2)

    def test_directory_replacement_is_not_followed(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp).resolve();root=base/'root';root.mkdir();directory=root/'child';directory.mkdir()
            outside=base/'outside';outside.mkdir();(outside/'secret').write_bytes(b'outside')
            old=base/'old';original_open=m.os.open;original_scan=m.os.scandir
            def replace(path):
                if not isinstance(path,int) and Path(path)==directory and not old.exists():
                    directory.rename(old);directory.symlink_to(outside,target_is_directory=True)
            def opened(path,flags,*args,**kwargs):
                replace(path);return original_open(path,flags,*args,**kwargs)
            def scanned(path):
                replace(path)
                if not isinstance(path,int) and Path(path)==directory and directory.is_symlink():
                    self.fail('directory traversal followed a replaced symlink')
                return original_scan(path)
            with self.workspace(m,root) as w,patch.object(m.os,'open',side_effect=opened),patch.object(m.os,'scandir',side_effect=scanned):
                with self.assertRaises(ValueError):m._scan_inventory([root],workspace=w,content_hashes=False)

    def test_sqlite_growth_limit_and_hold_release_fail_closed(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();device=root.stat().st_dev
            for i in range(80):(root/(str(i)+'x'*180)).write_bytes(b'x')
            with self.workspace(m,root) as w:
                w.guards[device]['envelope_bytes']=w._transient_bytes()+4096
                with self.assertRaises(m.InventoryResourceError):m._scan_inventory([root],workspace=w,content_hashes=True)
                with self.assertRaises(ValueError):m._stage_inventory(workspace=w,summary={})
            hold=root/'.pending';original=Path.unlink
            with self.workspace(m,root,publication_hold=hold) as w:
                def unlink(path,*args,**kwargs):
                    if path==hold:raise OSError('injected hold unlink failure')
                    return original(path,*args,**kwargs)
                with patch.object(Path,'unlink',unlink),self.assertRaises(ValueError):w.release_publication_hold()
            self.assertTrue(hold.exists());hold.unlink()
            with self.workspace(m,root,publication_hold=hold) as w:
                w.release_database()
                with patch.object(m,'_sync_directory',side_effect=AssertionError('post-release fsync')):
                    w.release_publication_hold()
                self.assertFalse(hold.exists())
            with self.assertRaises(ValueError):w.__enter__()
            with self.assertRaises(m.InventoryResourceError):
                m._InventoryWorkspace(root,memory_bytes=MiB,allowance_bytes=1,guards={device:guard(root)})

    def test_staging_writes_preserve_foreign_targets(self):
        m=self.module()
        for filename in ('aliases.jsonl','descriptor.json'):
            for replacement in ('symlink','hardlink'):
                with self.subTest(filename=filename,replacement=replacement),tempfile.TemporaryDirectory() as tmp:
                    base=Path(tmp).resolve();root=base/'root';root.mkdir();(root/'data').write_bytes(b'abc')
                    foreign=base/'foreign';foreign.write_bytes(b'keep')
                    with self.workspace(m,root) as w:
                        summary=m._scan_inventory([root],workspace=w,content_hashes=True)
                        if filename=='descriptor.json':
                            staged=m._stage_inventory(workspace=w,summary=summary);w.release_database()
                        target=w.path/filename;attacked=False;path_open=Path.open;os_open=m.os.open
                        def replace(path):
                            nonlocal attacked
                            if Path(path)==target and not attacked:
                                attacked=True;target.unlink()
                                if replacement=='symlink':target.symlink_to(foreign)
                                else:os.link(foreign,target)
                        def pathname_open(path,*args,**kwargs):
                            replace(path);return path_open(path,*args,**kwargs)
                        def descriptor_open(path,flags,*args,**kwargs):
                            if flags & os.O_WRONLY and not flags & os.O_CREAT:replace(path)
                            return os_open(path,flags,*args,**kwargs)
                        with patch.object(Path,'open',pathname_open),patch.object(m.os,'open',side_effect=descriptor_open):
                            with self.assertRaises(ValueError):
                                if filename=='aliases.jsonl':m._stage_inventory(workspace=w,summary=summary)
                                else:m._publish_inventory(root/'receipt.json',[root],workspace=w,staged=staged)
                        self.assertTrue(attacked,'fixture must reach the staging write-open boundary')
                        self.assertEqual(foreign.read_bytes(),b'keep','foreign bytes must survive staging replacement')
                        self.assertTrue(w._failed)
                        with self.assertRaises(ValueError):w.check(retained_bytes={})

    def test_publication_reserves_directory_growth_before_each_link(self):
        m=self.module()
        for suffix in ('.inventory.aliases.jsonl','.inventory.json'):
            for remaining in ('zero','insufficient'):
                with self.subTest(suffix=suffix,remaining=remaining),tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp).resolve();(root/'data').write_bytes(b'abc');device=root.stat().st_dev
                    with self.workspace(m,root) as w:
                        summary=m._scan_inventory([root],workspace=w,content_hashes=True)
                        staged=m._stage_inventory(workspace=w,summary=summary);w.release_database()
                        output=root/'receipt.json';target=output.with_suffix(suffix)
                        fs=os.statvfs(root);unit=max(4096,root.stat().st_blksize,fs.f_frsize,fs.f_bsize)
                        original=m._publish_file;linked=[];original_link=m.os.link
                        def limited(workspace,source,destination,hashed):
                            if destination==target:
                                spare=0 if remaining=='zero' else unit-1
                                w.guards[device]['envelope_bytes']=sum(w._retained.values())+w._transient_bytes()+spare
                            return original(workspace,source,destination,hashed)
                        def link(source,destination,*args,**kwargs):
                            linked.append(Path(destination));return original_link(source,destination,*args,**kwargs)
                        with patch.object(m,'_publish_file',side_effect=limited),patch.object(m.os,'link',side_effect=link):
                            with self.assertRaises(m.InventoryResourceError):
                                m._publish_inventory(output,[root],workspace=w,staged=staged)
                        self.assertNotIn(target,linked,'insufficient directory headroom must reject before link')
                        self.assertFalse(target.exists())
                        if suffix=='.inventory.json':self.assertTrue(output.with_suffix('.inventory.aliases.jsonl').exists())
                        self.assertTrue(w._failed)

    def test_publication_transfers_one_inode_and_accounts_directory_growth(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();(root/'data').write_bytes(b'abc');device=root.stat().st_dev
            with self.workspace(m,root) as w:
                summary=m._scan_inventory([root],workspace=w,content_hashes=True)
                staged=m._stage_inventory(workspace=w,summary=summary);w.release_database()
                staged_identity=(staged['path'].stat().st_dev,staged['path'].stat().st_ino)
                original_stat=Path.stat;original_link=m.os.link;baseline=original_stat(root);fs=os.statvfs(root)
                unit=max(4096,baseline.st_blksize,fs.f_frsize,fs.f_bsize);metadata_growth=0;payload_allocations=[]
                base_blocks=max(baseline.st_blocks,(baseline.st_size+511)//512)
                def measured_stat(path,*args,**kwargs):
                    result=original_stat(path,*args,**kwargs)
                    if path==root:
                        attrs={k:getattr(result,k) for k in dir(result) if k.startswith('st_')}
                        attrs.update(st_size=baseline.st_size,st_blocks=base_blocks+metadata_growth//512)
                        return SimpleNamespace(**attrs)
                    return result
                def link(source,destination,*args,**kwargs):
                    nonlocal metadata_growth
                    self.assertGreaterEqual(w._capacity[device],unit)
                    result=original_link(source,destination,*args,**kwargs);metadata_growth+=unit
                    source_stat=original_stat(Path(source));dest_stat=original_stat(Path(destination))
                    self.assertEqual((source_stat.st_dev,source_stat.st_ino),(dest_stat.st_dev,dest_stat.st_ino))
                    self.assertEqual(source_stat.st_nlink,2)
                    payload_allocations.append(max(source_stat.st_size,source_stat.st_blocks*512))
                    return result
                with patch.object(Path,'stat',measured_stat),patch.object(m.os,'link',side_effect=link):
                    reference=m._publish_inventory(root/'receipt.json',[root],workspace=w,staged=staged)
                stream=root/'receipt.inventory.aliases.jsonl';published=stream.stat()
                self.assertEqual((published.st_dev,published.st_ino),staged_identity)
                self.assertEqual(published.st_nlink,1);self.assertFalse(staged['path'].exists())
                self.assertEqual(len(payload_allocations),2);self.assertEqual(metadata_growth,2*unit)
                self.assertEqual(w._retained[device],3+sum(payload_allocations)+metadata_growth)
                self.assertTrue(Path(reference['path']).exists())

    def test_scan_and_stream_read_rss_are_bounded(self):
        self.module()
        script = r'''
import json, resource, sys
from pathlib import Path
from rilo import resource_inventory as m
from tests.test_resource_inventory import guard, MiB
root=Path(sys.argv[1]); mode=sys.argv[2]
with m._InventoryWorkspace(root,memory_bytes=16*MiB,allowance_bytes=256*MiB,guards={root.stat().st_dev:guard(root)}) as w:
    if mode=='read':
        result=m._read_inventory(json.loads((root.parent/(root.name+'.ref')).read_text()),roots=[root],workspace=w)
    else:
        result=m._scan_inventory([root],workspace=w,content_hashes=True)
        if mode=='stage':
            staged=m._stage_inventory(workspace=w,summary=result)
            w.release_database()
            reference=m._publish_inventory(root/'receipt.json',[root],workspace=w,staged=staged)
            (root.parent/(root.name+'.ref')).write_text(json.dumps(reference))
    print(json.dumps({'peak':m._peak_rss(),'summary':result,'cache':w.cache_bytes,'buffer':w.buffer_bytes,'memory':w.memory_bytes}))
'''
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp).resolve();results={}
            for count in (1000,20000):
                root=base/str(count);root.mkdir();wide=root/'wide';wide.mkdir();deep=root
                for i in range(24):deep=deep/'d';deep.mkdir()
                (deep/'data').write_bytes(b'abc')
                for i in range(count):
                    p=wide/f'{i:05}'
                    if i%4==0:os.link(deep/'data',p)
                    else:p.write_bytes(b'x')
                for mode in ('scan','stage','read'):
                    completed=subprocess.run([sys.executable,'-c',script,str(root),mode],capture_output=True,text=True,check=False)
                    self.assertEqual(completed.returncode,0,completed.stderr)
                    result=json.loads(completed.stdout);results[count,mode]=result
                    self.assertLessEqual(result['peak'],256*MiB)
                    self.assertLessEqual(result['cache'],16*MiB//4);self.assertLessEqual(result['buffer'],MiB)
                    self.assertEqual(result['summary'],dict(occupied_bytes={str(root.stat().st_dev):3+count*3//4},alias_count=count+1,file_count=1+count*3//4))
            for mode in ('scan','stage','read'):
                self.assertLessEqual(results[20000,mode]['peak']-results[1000,mode]['peak'],32*MiB)
            print('RSS_EVIDENCE '+json.dumps({str(k):v for k,v in results.items()},sort_keys=True))


if __name__=='__main__':unittest.main()
