"""Synthetic retained storage through real owner and historical report boundaries."""
from contextlib import contextmanager
import io
import json
import os
import subprocess
import sys
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from rilo.provenance import canonical
from tests.test_execution_policy import results_first_fixture
from tests.test_resource_provision import discovery, forecast


def provision_fixture(base, *, aliases=1):
    from rilo.resource_provision import prepare_resource_provision,validate_resource_provision
    from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol
    base=Path(base).resolve();config=results_first_fixture(base/'raw')
    root=Path(config['artifact_root']);root.mkdir(parents=True,exist_ok=True)
    first=root/'payload-000000';first.write_bytes(b'checkpoint')
    for i in range(1,aliases):os.link(first,root/f'payload-{i:06d}')
    with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=10**10)):
        ref=prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],
            planned_bytes=forecast(root),output=root/'provision.json')
        protocol=prepare_trajectory_protocol(config,resource_provision=ref)
        authorize_trajectory_protocol(protocol,config['protocol_path'])
    return config,protocol,ref,validate_resource_provision(ref,config=config)


def field_chain_fixture(base):
    from rilo.resource_provision import prepare_resource_provision,validate_resource_provision
    from tests.test_resource_provision import new_config
    base=Path(base).resolve();base.mkdir();config=new_config(base)
    root=Path(config['artifact_root']);root.mkdir();(root/'payload').write_bytes(b'retained')
    with patch('rilo.resource_provision.shutil.disk_usage',new=lambda path:SimpleNamespace(free=10**10)):
        previous=prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],
            planned_bytes=forecast(root),output=root/'first.json')
        latest=prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],
            planned_bytes=forecast(root),output=root/'second.json',previous=previous)
    return config,previous,latest,validate_resource_provision(previous,config=config),validate_resource_provision(latest,config=config)


@contextmanager
def forbid_inventory_materialization():
    """Reject whole reads of inventory streams, including generic hash/read paths."""
    original=Path.open
    class Bounded:
        def __init__(self,stream):self.stream=stream
        def __enter__(self):self.stream.__enter__();return self
        def __exit__(self,*args):return self.stream.__exit__(*args)
        def __getattr__(self,name):return getattr(self.stream,name)
        def read(self,size=-1):
            if size<0:raise AssertionError('whole inventory backing read')
            return self.stream.read(size)
    def opened(path,*args,**kwargs):
        stream=original(path,*args,**kwargs)
        return Bounded(stream) if str(path).endswith('.inventory.aliases.jsonl') else stream
    with patch.object(Path,'open',opened):yield


class ResourceInventoryIntegrationTests(unittest.TestCase):
    def test_owner_provision_and_report_paths_have_bounded_rss(self):
        from rilo.resource_provision import prepare_resource_provision
        from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol
        from tests.test_resource_provision import new_config
        observations={}
        for count in (1000,20000):
            with tempfile.TemporaryDirectory() as tmp:
                base=Path(tmp).resolve();root=base/'retained';root.mkdir()
                first=root/'payload-000000';first.write_bytes(b'payload')
                for i in range(1,count):
                    path=root/f'payload-{i:06d}'
                    if i%4:os.link(first,path)
                    else:path.write_bytes(b'distinct')
                (root/'retained-sort-scratch').write_bytes(b'x'*1048576)
                trajectory=results_first_fixture(root/'trajectory');field=new_config(root/'field')
                values={}
                with patch('rilo.resource_provision.shutil.disk_usage',new=lambda path:SimpleNamespace(free=10**10)):
                    for name,config in (('trajectory',trajectory),('field',field)):
                        folder=Path(config['artifact_root']);folder.mkdir(parents=True)
                        ref=prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],
                            planned_bytes=forecast(root),output=folder/'resource-provisions/000000.json')
                        values[name]=dict(config=config,ref=ref)
                    protocol=prepare_trajectory_protocol(trajectory,resource_provision=values['trajectory']['ref'])
                    authorize_trajectory_protocol(protocol,trajectory['protocol_path'])
                values.update(root=str(root),protocol=protocol)
                fixture=base/'fixture.json';fixture.write_bytes(canonical(values))
                for mode in ('prepare','reprovision','cold','field','trajectory','report-cold','report-owned'):
                    command=[sys.executable,'-c','from tests.test_resource_inventory_integration import rss_case; rss_case()',str(fixture),mode]
                    result=subprocess.run(command,capture_output=True,text=True,check=False,env=os.environ.copy())
                    self.assertEqual(result.returncode,0,result.stderr)
                    measured=json.loads(result.stdout.strip().splitlines()[-1]);observations[(count,mode)]=measured['peak']
                    print('BI3_RSS',count,mode,json.dumps(measured),flush=True)
                    self.assertLessEqual(measured['peak'],512*2**20)
        for mode in ('prepare','reprovision','cold','field','trajectory','report-cold','report-owned'):
            self.assertLessEqual(observations[20000,mode]-observations[1000,mode],32*2**20,mode)

    def test_more_than_twenty_saved_batches_keep_physical_guards(self):
        import numpy as np
        from rilo.bootstrap_samples import BootstrapSamples,read_bootstrap_samples
        from rilo.resource_provision import observe_resources,InventoryResourceError
        from rilo.trajectory_execution_scope import _open_stage_execution,TrajectoryResourceStop
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_report_read import _ReportReadScope
        from tests.test_bootstrap_samples import append,identity
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            config,protocol,ref,provision=provision_fixture(Path(tmp),aliases=50)
            root=Path(config['artifact_root'])
            with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=10**10)):
                with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                    samples=BootstrapSamples(root/'samples',identity=identity(),memory_bytes=65536)
                    for i in range(26):
                        append(samples,np.array([i,i+1.],dtype=np.float64));owner.check_boundary('publication')
                    samples.percentiles((.025,.975));saved=samples.seal()
                    chunk=next(samples.root.glob('chunk-*.f64'));os.link(chunk,root/'chunk-alias')
                    measured=observe_resources(provision)
                    sizes={}
                    for path in root.rglob('*'):
                        if path.is_file():
                            st=path.stat();sizes[(st.st_dev,st.st_ino)]=st.st_size
                    self.assertEqual(measured['filesystems'][0]['occupied_bytes'],sum(sizes.values()))
                    self.assertTrue(any('sort' in p.name or 'merge' in p.name for p in samples.root.iterdir()))
                    with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=0)):
                        with self.assertRaises(TrajectoryResourceStop):owner.check_boundary('publication')
                with _ReportReadScope() as reader:
                    closure=EvidenceClosure(_report_read=reader);closure.walk([protocol,saved]);refs=closure.result()
                    reader.barrier(refs);self.assertEqual(read_bootstrap_samples(saved,memory_bytes=65536).count,52)
                    chunk.write_bytes(b'0'*16)
                    with self.assertRaises((ValueError,IntegrityError)):reader.barrier(refs)


def rss_case():
    from rilo.resource_provision import prepare_resource_provision,validate_resource_provision,_peak_rss
    from rilo.trajectory_report_inputs import EvidenceClosure
    from rilo.trajectory_report_read import _ReportReadScope
    from rilo.trajectory_execution_scope import _open_stage_execution
    from rilo.runner import _memory_admission,_storage_admits
    value=json.loads(Path(sys.argv[1]).read_bytes());mode=sys.argv[2];root=Path(value['root'])
    config=value['trajectory']['config'];ref=value['trajectory']['ref']
    calls=0
    def capacity(path):
        nonlocal calls
        calls+=1
        return SimpleNamespace(free=10**10)
    with patch('rilo.resource_provision.shutil.disk_usage',new=capacity),forbid_inventory_materialization():
        if mode in ('prepare','reprovision'):
            prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],planned_bytes=forecast(root),
                output=root/(mode+'.json'),previous=ref if mode=='reprovision' else None)
        elif mode=='cold':validate_resource_provision(ref,config=config)
        elif mode=='field':
            field=value['field']['config'];admission=_memory_admission(field,discovery())
            if not _storage_admits(field,Path(field['artifact_root'])):raise AssertionError('field boundary rejected')
        elif mode=='trajectory':
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:owner.check_boundary('publication')
        elif mode=='report-cold':
            closure=EvidenceClosure();closure.walk(value['protocol']);closure.result()
        else:
            with _ReportReadScope() as owner:
                owner.protocol(value['protocol']);closure=EvidenceClosure(_report_read=owner)
                closure.walk(value['protocol']);owner.barrier(closure.result())
    print(json.dumps(dict(peak=_peak_rss(),mode=mode,capacity_checks=calls)))


def rss_chain_case():
    from rilo.resource_provision import _peak_rss
    from rilo.trajectory_report_read import _ReportReadScope
    from rilo.trajectory_report_inputs import EvidenceClosure
    protocol=json.loads(Path(sys.argv[1]).read_bytes())
    with forbid_inventory_materialization(),_ReportReadScope() as owner:
        closure=EvidenceClosure(_report_read=owner);closure.walk(protocol);refs=closure.result();owner.barrier(refs)
        print(json.dumps(dict(peak=_peak_rss(),references=len(refs),dependencies=len(owner._dependencies),
            inventories=len(owner._resource_inventories),provisions=len(owner._resource_provisions))))
