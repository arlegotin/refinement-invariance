"""Temporary, synthetic capacity observations; never claims about this machine."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from rilo.configuration import validate_config
from rilo.execution_policy import field_resources, results_first_policy
from rilo.provenance import canonical, digest, file_hash
from tests.test_runner import tiny_config


def new_config(root):
    config=tiny_config(root)
    config.update(schema_version=2,execution_policy=results_first_policy(),resources=field_resources())
    config['selection']={k:config['selection'][k] for k in ('tau_tune','resolution_justification')}
    config['selection'].update(tau_tune=1e-6,completion_policy='two_consecutive_refinements_v1')
    return validate_config(config)


def discovery():
    return {'hardware':{name:{'value':value,'status':'measured','source':['synthetic-fixture'], 'reason':None}
        for name,value in [('physical_memory_bytes',32*1024**3),('available_memory_bytes',20*1024**3)]}}


def forecast(root, *, fixed_n=None):
    return dict(stage='pre_pilot' if fixed_n is None else 'protected',fixed_n=fixed_n,
        estimates=[dict(purpose=name,root=str(root),bytes=1000) for name in
            (('current_work','publication') if fixed_n is None else ('confirmation','equal_n_replication','inference','publication'))],
        unknown=['confirmation','equal_n_replication','inference'] if fixed_n is None else [],
        precision_work='estimate_requires_append_only_reprovisioning')


def literal_v1(config):
    """Independent legacy wire fixture: empty as-of snapshot, 70% growth."""
    from rilo.resource_provision import source_manifest
    root=Path(config['artifact_root']);root.mkdir(parents=True,exist_ok=True)
    folder=root/'resource-provisions';folder.mkdir(exist_ok=True)
    def put(name,value):
        path=folder/name;path.write_bytes(canonical(value))
        return dict(path=str(path),sha256=file_hash(path))
    inventory=put('legacy-inventory.json',dict(schema_version=1,storage_roots=[str(root)],files=[]))
    memory=dict(allowance_bytes=14*1024**3,physical_memory_bytes=32*1024**3,
        available_memory_bytes=20*1024**3,available_policy='measured_available_fraction',
        available_observation=discovery()['hardware']['available_memory_bytes'])
    filesystems=[dict(device=root.stat().st_dev,roots=[str(root)],free_bytes=1000000,
        occupied_bytes=0,permitted_growth_bytes=700000,envelope_bytes=700000,planned_growth_bytes=2000)]
    measurement=put('legacy-measurement.json',dict(schema_version=1,discovery=discovery(),
        inventory=inventory,filesystems=filesystems,memory=memory,peak_rss_bytes=1000))
    manifest=source_manifest()
    value=dict(schema_version=1,kind='resource_provision_v1',configuration_hash=digest(config),
        source_tree_hash=digest(manifest),source_manifest=manifest,execution_policy=config['execution_policy'],
        policy_hash=digest(config['execution_policy']),storage_roots=[str(root)],inventory=inventory,
        measurement=measurement,memory=memory,filesystems=filesystems,planned_bytes=forecast(root),
        reserve_policy=config['resources']['storage_policy'],previous=None)
    return put('000000.json',value),value


class ResourceProvisionTests(unittest.TestCase):
    def module(self):
        self.assertIsNotNone(importlib.util.find_spec('rilo.resource_provision'), 'measured resource provision implementation required')
        from rilo import resource_provision
        return resource_provision

    def prepare(self, module, config, *, previous=None, plan=None, free_bytes=10000000):
        root=Path(config['artifact_root']);root.mkdir(parents=True,exist_ok=True)
        folder=root/'resource-provisions';folder.mkdir(exist_ok=True)
        output=folder/('000000.json' if previous is None else '000001.json')
        with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=free_bytes)),patch('rilo.resource_provision._peak_rss',return_value=1000):
            return module.prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],
                planned_bytes=plan or forecast(root),output=output,previous=previous)

    def test_v2_exact_wire_and_homogeneous_reprovision(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());first=self.prepare(m,config)
            value=m.validate_resource_provision(first,config=config)
            self.assertEqual((value['schema_version'],value['kind']),(2,'resource_provision_v2'))
            self.assertEqual(set(value),{'schema_version','kind','configuration_hash','source_tree_hash',
                'source_manifest','execution_policy','policy_hash','storage_roots','inventory','measurement',
                'memory','filesystems','planned_bytes','reserve_policy','previous'})
            descriptor=json.loads(Path(value['inventory']['path']).read_text())
            self.assertEqual(set(descriptor),{'schema_version','kind','storage_roots','encoding','records','alias_count','file_count'})
            self.assertEqual(descriptor['kind'],'resource_inventory_v2')
            measurement=json.loads(Path(value['measurement']['path']).read_text())
            self.assertEqual(set(measurement),{'schema_version','discovery','inventory','filesystems','memory','peak_rss_bytes'})
            self.assertEqual(measurement['schema_version'],2)
            self.assertEqual(value['filesystems'][0]['envelope_bytes'],7000000)
            second=self.prepare(m,config,previous=first)
            self.assertEqual(m.active_resource_provision(config),second)
            self.assertEqual(m.validate_resource_provision(second,config=config)['previous'],first)
            self.assertFalse(Path(value['inventory']['path']).with_name('.000000.inventory.json.provision-pending').exists())

    def test_v1_rejects_before_inventory_on_every_new_owner_route(self):
        m=self.module()
        from rilo import runner,analysis
        from rilo.trajectory_profiles import _resource_receipt_v2
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());ref,value=literal_v1(config)
            self.assertEqual(value['source_tree_hash'],digest(m.source_manifest()))
            original=m._read_reference
            def read(reference):
                if reference==value['inventory']:raise AssertionError('v1 inventory dereferenced')
                return original(reference)
            observed=dict(h_values=[.02],measured_suite_seconds=1.,measured_suite_bytes=1.,
                measured_peak_rss_bytes=1000,fixed_seconds=1.,fixed_bytes=1.,resource_provision=ref)
            routes=[lambda:m.validate_resource_provision(ref,config=config,live=True),
                lambda:m.observe_resources(value),lambda:self.prepare(m,config,previous=ref),
                lambda:m.active_resource_provision(config),lambda:runner._memory_admission(config,discovery()),
                lambda:runner._final_resources_results_first(config,Path(config['artifact_root']),{},discovery(),None,None),
                lambda:analysis.resource_forecast_results_first(config,observed,required_n=None),
                lambda:_resource_receipt_v2(config,Path(config['artifact_root']),ref,0,True,0)]
            with patch.object(m,'_read_reference',side_effect=read):
                for i,route in enumerate(routes):
                    with self.subTest(route=i),self.assertRaisesRegex(ValueError,'v2'):route()

    def test_v1_cold_and_explicit_conformance_remain_exact(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());ref,value=literal_v1(config)
            self.assertEqual(m.validate_resource_provision(ref,config=config),value)
            self.assertTrue(callable(getattr(m,'_validate_resource_provision_v1',None)), 'explicit legacy reader required')
            with patch.object(m,'source_manifest',return_value={'other':'0'*64}):
                self.assertEqual(m.validate_resource_provision(ref,config=config),value)
            self.assertEqual(m._validate_resource_provision_v1(ref,config=config,live=True),value)
            path=Path(ref['path']);path.write_text(json.dumps(value,indent=2,sort_keys=False))
            ref=dict(path=str(path),sha256=file_hash(path))
            self.assertEqual(m.validate_resource_provision(ref,config=config),value)
            path.write_text(path.read_text().replace('"schema_version": 1','"schema_version": 1, "schema_version": 1',1))
            with self.assertRaises(ValueError):m.validate_resource_provision(dict(path=str(path),sha256=file_hash(path)),config=config)

    def test_final_provision_is_only_published_after_resource_gate(self):
        m=self.module()
        self.assertTrue(hasattr(m,'_stage_receipt'),'guarded terminal staging required')
        from rilo import resource_inventory as inventory
        for failure in ('stage','parent_sync','hold_unlink'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as tmp:
                config=new_config(Path(tmp).resolve());root=Path(config['artifact_root'])
                output=root/'resource-provisions'/'000000.json';hold=output.with_name('.000000.inventory.json.provision-pending')
                original_sync=m._sync_directory;original_unlink=Path.unlink
                def sync(path):
                    if output.exists():raise OSError('receipt parent sync failed')
                    return original_sync(path)
                def unlink(path,*args,**kwargs):
                    if path==hold:raise OSError('hold unlink failed')
                    return original_unlink(path,*args,**kwargs)
                target=patch.object(m,'_stage_receipt',side_effect=ValueError('staging failed')) if failure=='stage' else (
                    patch.object(m,'_sync_directory',side_effect=sync) if failure=='parent_sync' else patch.object(Path,'unlink',unlink))
                with target,self.assertRaises((ValueError,OSError)):self.prepare(m,config)
                self.assertTrue(hold.is_file());self.assertTrue(output.with_suffix('.inventory.aliases.jsonl').is_file())
                self.assertTrue(output.with_suffix('.measurement.json').is_file())
                self.assertEqual(output.exists(),failure!='stage')
                if output.exists():
                    ref=dict(path=str(output),sha256=file_hash(output));value=m.validate_resource_provision(ref,config=config)
                    with patch.object(m,'_read_inventory',side_effect=AssertionError('quarantined inventory read')):
                        for route in (lambda:m.validate_resource_provision(ref,config=config,live=True),
                            lambda:m.observe_resources(value),lambda:m.active_resource_provision(config),lambda:self.prepare(m,config,previous=ref)):
                            with self.assertRaisesRegex(ValueError,'pending|hold'):route()

    def test_inventory_peak_and_post_publication_shortage_are_checked(self):
        m=self.module()
        self.assertTrue(hasattr(m,'_publish_inventory'),'streamed publication required')
        original=m._publish_inventory
        for failure in ('rss','space'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as tmp:
                config=new_config(Path(tmp).resolve());root=Path(config['artifact_root']);published=False
                def publish(*args,**kwargs):
                    nonlocal published
                    result=original(*args,**kwargs);published=True;return result
                def free(path):return SimpleNamespace(free=1 if published and failure=='space' else 10000000)
                def peak():return 10**15 if published and failure=='rss' else 1000
                root.mkdir();output=root/'p.json'
                with patch.object(m,'_publish_inventory',side_effect=publish),patch.object(m.shutil,'disk_usage',side_effect=free),patch.object(m,'_peak_rss',side_effect=peak):
                    with self.assertRaises(ValueError):m.prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],planned_bytes=forecast(root),output=output)
                self.assertFalse(output.exists());self.assertTrue(output.with_suffix('.inventory.json').exists())

    def test_history_and_adoption_enumeration_are_streamed(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());first=self.prepare(m,config);second=self.prepare(m,config,previous=first)
            original=Path.read_bytes
            def read(path):
                if path.suffix=='.jsonl':raise AssertionError('whole backing stream read')
                return original(path)
            original_glob=Path.glob
            def glob(path,*args,**kwargs):
                if path.name=='resource-provisions':raise AssertionError('eager adoption enumeration')
                return original_glob(path,*args,**kwargs)
            with patch.object(Path,'read_bytes',read),patch.object(Path,'glob',glob):
                self.assertEqual(m.active_resource_provision(config),second)
                self.assertEqual(m.validate_resource_provision(second,config=config)['previous'],first)
            Path(second['path']).rename(Path(second['path']).with_name('000002.json'))
            with self.assertRaises(ValueError):m.active_resource_provision(config)


    def test_active_adoption_rejects_current_source_drift(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());self.prepare(m,config)
            with patch.object(m,'source_manifest',return_value={'different':'0'*64}),self.assertRaisesRegex(ValueError,'source'):
                m.active_resource_provision(config)

    def test_hold_release_is_terminal_and_cleanup_failure_keeps_receipt(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());released=False;original_unlink=Path.unlink
            original_hash=m._stream_hash;original_sync=m._sync_directory
            def unlink(path,*args,**kwargs):
                nonlocal released
                if path.name.endswith('.provision-pending'):
                    result=original_unlink(path,*args,**kwargs);released=True;return result
                if released and path.name=='provision.json':raise OSError('injected cleanup failure')
                return original_unlink(path,*args,**kwargs)
            def hashed(*args,**kwargs):
                self.assertFalse(released,'no post-release hash');return original_hash(*args,**kwargs)
            def sync(*args,**kwargs):
                self.assertFalse(released,'no post-release fsync');return original_sync(*args,**kwargs)
            with patch.object(Path,'unlink',unlink),patch.object(m,'_stream_hash',side_effect=hashed),patch.object(m,'_sync_directory',side_effect=sync):
                ref=self.prepare(m,config)
            self.assertTrue(released);self.assertTrue(Path(ref['path']).is_file())
            self.assertTrue(list(Path(ref['path']).parent.glob('.inventory-work-*/provision.json')))
            value=m.validate_resource_provision(ref,config=config)
            self.assertEqual(value['filesystems'][0]['occupied_bytes'],0)
            # Restoring a crash-left hold blocks both current and predecessor admission.
            hold=Path(value['inventory']['path']).with_name('.000000.inventory.json.provision-pending')
            hold.touch()
            self.assertEqual(m.validate_resource_provision(ref,config=config),value)
            with patch.object(m,'_read_inventory',side_effect=AssertionError('hold must reject first')):
                with self.assertRaisesRegex(ValueError,'hold'):m._require_resource_provision_v2(ref,config=config)
            with self.assertRaises((OSError,ValueError)):self.prepare(m,config)
            self.assertTrue(hold.exists())

    def test_final_staging_cost_and_original_free_baseline_are_guarded(self):
        m=self.module()
        from rilo import resource_inventory as inventory
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());observed=[];original=inventory._InventoryWorkspace.check
            def check(workspace,**kwargs):
                result=original(workspace,**kwargs)
                if workspace.path is not None and (workspace.path/'provision.json').is_file():
                    observed.append((workspace.guards[workspace.device]['free_bytes'],
                        workspace._transient_bytes(),(workspace.path/'provision.json').stat().st_size,
                        kwargs['retained_bytes'].get(workspace.device,0)))
                return result
            with patch.object(inventory._InventoryWorkspace,'check',check):ref=self.prepare(m,config)
            self.assertTrue(observed)
            self.assertTrue(all(free==10000000 and transient>=size and retained>0 for free,transient,size,retained in observed))
            value=m.validate_resource_provision(ref,config=config)
            self.assertEqual(value['filesystems'][0]['occupied_bytes'],0)
            self.assertEqual(value['filesystems'][0]['free_bytes'],10000000)

    def test_homogeneous_history_rejects_cycle_and_mixed_predecessor_before_inventory(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());first=self.prepare(m,config);second=self.prepare(m,config,previous=first)
            original=m._read_reference
            for failure in ('cycle','mixed'):
                def read(ref):
                    value=original(ref)
                    if ref==first:
                        if failure=='cycle':value['previous']=second
                        else:value.update(schema_version=1,kind='resource_provision_v1')
                    return value
                with self.subTest(failure=failure),patch.object(m,'_read_reference',side_effect=read),self.assertRaisesRegex(ValueError,'cyclic|v2'):
                    m.validate_resource_provision(second,config=config)

    def test_long_history_uses_one_streamed_chain_and_exact_numbered_names(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());first=self.prepare(m,config);value=m.validate_resource_provision(first,config=config)
            folder=Path(first['path']).parent;previous=first
            # Immutable synthetic as-of snapshots, independently assembled from
            # the closed v2 wire. No actual owner/scientific execution is claimed.
            for index in range(1,65):
                output=folder/f'{index:06d}.json';stream=output.with_suffix('.inventory.aliases.jsonl');stream.write_bytes(b'')
                desc=dict(schema_version=2,kind='resource_inventory_v2',storage_roots=value['storage_roots'],
                    encoding='canonical_jsonl_alias_v1',records=dict(path=str(stream),sha256=file_hash(stream)),alias_count=0,file_count=0)
                dp=output.with_suffix('.inventory.json');dp.write_bytes(canonical(desc)+b'\n')
                inv=dict(path=str(dp),sha256=file_hash(dp));mp=output.with_suffix('.measurement.json')
                measure=dict(schema_version=2,discovery=discovery(),inventory=inv,filesystems=value['filesystems'],memory=value['memory'],peak_rss_bytes=1000)
                mp.write_bytes(canonical(measure));next_value=dict(value,inventory=inv,measurement=dict(path=str(mp),sha256=file_hash(mp)),previous=previous)
                output.write_bytes(canonical(next_value));previous=dict(path=str(output),sha256=file_hash(output))
            (folder/'0000650.json').write_text('not a recognized six-digit receipt')
            original=m._read_reference;reads=0
            def read(ref):
                nonlocal reads
                reads+=1;return original(ref)
            with patch.object(m,'_read_reference',side_effect=read):self.assertEqual(m.active_resource_provision(config),previous)
            self.assertLess(reads,4*65,'adoption must not re-read every predecessor for every entry')
            (folder/'000063.json').rename(folder/'missing')
            with self.assertRaisesRegex(ValueError,'noncontiguous'):m.active_resource_provision(config)

    def test_predecessor_hold_rejects_before_inventory_io(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());first=self.prepare(m,config);second=self.prepare(m,config,previous=first)
            value=m.validate_resource_provision(second,config=config)
            hold=Path(first['path']).with_name('.000000.inventory.json.provision-pending');hold.touch()
            with patch.object(m,'_read_inventory',side_effect=AssertionError('quarantined chain inventory I/O')):
                for route in (lambda:m._require_resource_provision_v2(second,config=config),lambda:m.observe_resources(value),lambda:m.active_resource_provision(config)):
                    with self.assertRaisesRegex(ValueError,'hold'):route()
            self.assertEqual(m.validate_resource_provision(second,config=config),value)

    def test_publication_hold_foreign_identity_and_alias_are_never_cleaned(self):
        m=self.module()
        for failure in ('foreign','replacement','alias'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as tmp:
                config=new_config(Path(tmp).resolve());root=Path(config['artifact_root']);folder=root/'resource-provisions';folder.mkdir(parents=True)
                output=folder/'000000.json';hold=folder/'.000000.inventory.json.provision-pending';alias=folder/'hold-alias'
                original=m._publish_inventory
                def publish(*args,**kwargs):
                    if failure=='replacement':hold.unlink();hold.write_bytes(b'foreign replacement')
                    elif failure=='alias':os.link(hold,alias)
                    return original(*args,**kwargs)
                if failure=='foreign':hold.write_bytes(b'foreign marker')
                with patch.object(m,'_publish_inventory',side_effect=publish),self.assertRaises((OSError,ValueError)):
                    self.prepare(m,config)
                self.assertFalse(output.exists());self.assertTrue(hold.exists())
                if failure=='foreign':self.assertEqual(hold.read_bytes(),b'foreign marker')
                if failure=='replacement':self.assertEqual(hold.read_bytes(),b'foreign replacement')
                if failure=='alias':self.assertEqual(hold.stat().st_ino,alias.stat().st_ino)

    def test_literal_v1_mutable_payload_keeps_historical_arithmetic(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());ref,value=literal_v1(config);root=Path(config['artifact_root'])
            payload=root/'checkpoint';payload.write_bytes(b'old');observed=payload.stat()
            inventory=dict(schema_version=1,storage_roots=[str(root)],files=[dict(device=observed.st_dev,
                inode=observed.st_ino,bytes=3,sha256=file_hash(payload),paths=[str(payload)])])
            ip=Path(value['inventory']['path']);ip.write_bytes(canonical(inventory))
            value['inventory']['sha256']=file_hash(ip);value['filesystems'][0].update(occupied_bytes=3,envelope_bytes=700003)
            measurement=dict(schema_version=1,discovery=discovery(),inventory=value['inventory'],
                filesystems=value['filesystems'],memory=value['memory'],peak_rss_bytes=1000)
            mp=Path(value['measurement']['path']);mp.write_bytes(canonical(measurement));value['measurement']['sha256']=file_hash(mp)
            pp=Path(ref['path']);pp.write_bytes(canonical(value));ref['sha256']=file_hash(pp)
            payload.write_bytes(b'mutable checkpoint with current content')
            self.assertEqual(m.validate_resource_provision(ref,config=config),value)
            self.assertEqual(m._validate_resource_provision_v1(ref,config=config,live=True),value)

    def test_v2_closed_wrappers_and_predecessor_references_reject_cleanly(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());ref=self.prepare(m,config);value=m.validate_resource_provision(ref,config=config)
            path=Path(ref['path'])
            malformed=[None,[],dict(value,extra=True),dict(value,schema_version=True),dict(value,previous={})]
            malformed.extend({key:item for key,item in value.items() if key!=missing} for missing in value)
            for candidate in malformed:
                path.write_bytes(canonical(candidate));changed=dict(path=str(path),sha256=file_hash(path))
                with self.subTest(candidate=candidate if not isinstance(candidate,dict) else set(candidate)),self.assertRaises(ValueError):
                    m.validate_resource_provision(changed,config=config)

    def test_admission_guards_apply_before_inventory_or_history_spill(self):
        m=self.module()
        from rilo import resource_inventory as inventory, runner
        for shortage in ('reserve','memory','envelope'):
            with self.subTest(shortage=shortage),tempfile.TemporaryDirectory() as tmp:
                config=new_config(Path(tmp).resolve());ref=self.prepare(m,config)
                value=m.validate_resource_provision(ref,config=config)
                measurement=json.loads(Path(value['measurement']['path']).read_text())
                if shortage=='memory':
                    sample=discovery()
                    for entry in sample['hardware'].values():entry['value']=2*1024**2
                    value['memory']=m.memory_admission(sample)
                    measurement.update(discovery=sample,memory=value['memory'],peak_rss_bytes=1000)
                elif shortage=='envelope':
                    value['filesystems'][0].update(free_bytes=4096,permitted_growth_bytes=2867,envelope_bytes=2867)
                    measurement['filesystems']=value['filesystems']
                mp=Path(value['measurement']['path']);mp.write_bytes(canonical(measurement))
                value['measurement']['sha256']=file_hash(mp)
                pp=Path(ref['path']);pp.write_bytes(canonical(value));ref['sha256']=file_hash(pp)
                # Literal cold reading retains its independent operation budget.
                self.assertEqual(m.validate_resource_provision(ref,config=config),value)
                routes={'public_live':lambda:m.validate_resource_provision(ref,config=config,live=True),
                    'require_v2':lambda:m._require_resource_provision_v2(ref,config=config),
                    'require_v2_live':lambda:m._require_resource_provision_v2(ref,config=config,live=True),
                    'active_adoption':lambda:m.active_resource_provision(config),
                    'field_memory':lambda:runner._memory_admission(config,discovery())}
                original_mutate=inventory._InventoryWorkspace._mutate;original_read=m._read_inventory
                for name,route in routes.items():
                    events=[]
                    def mutate(workspace,*args,**kwargs):
                        events.append('sql');return original_mutate(workspace,*args,**kwargs)
                    def read(*args,**kwargs):
                        events.append('inventory');return original_read(*args,**kwargs)
                    free=3000000 if shortage=='reserve' else 10000000
                    with self.subTest(route=name),patch.object(m.shutil,'disk_usage',return_value=SimpleNamespace(free=free)), \
                         patch.object(inventory._InventoryWorkspace,'_mutate',mutate),patch.object(m,'_read_inventory',side_effect=read):
                        with self.assertRaises(inventory.InventoryResourceError):route()
                        self.assertEqual(events,[],'resource rejection must precede SQLite/history/inventory work')

    def test_active_adoption_uses_latest_validated_guards_before_spill(self):
        m=self.module()
        from rilo import resource_inventory as inventory
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());first=self.prepare(m,config)
            latest=self.prepare(m,config,previous=first,free_bytes=100000000)
            value=m.validate_resource_provision(latest,config=config)
            # The old provision would admit this free-space observation; the
            # latest provision has the binding 30 MB reserve.
            events=[];original=inventory._InventoryWorkspace._mutate
            def mutate(workspace,*args,**kwargs):
                events.append((workspace.allowance_bytes,copy.deepcopy(workspace.guards)))
                return original(workspace,*args,**kwargs)
            with patch.object(inventory._InventoryWorkspace,'_mutate',mutate):
                with patch.object(m.shutil,'disk_usage',return_value=SimpleNamespace(free=8000000)):
                    with self.assertRaises(inventory.InventoryResourceError):m.active_resource_provision(config)
                self.assertEqual(events,[])
                with patch.object(m.shutil,'disk_usage',return_value=SimpleNamespace(free=40000000)):
                    self.assertEqual(m.active_resource_provision(config),latest)
            self.assertTrue(events)
            for allowance,guards in events:
                self.assertEqual(allowance,14*1024**3)
                fs=value['filesystems'][0];guard=guards[fs['device']]
                self.assertEqual(guard,dict(root=Path(config['artifact_root']),free_bytes=100000000,
                    reserve_bytes=30000000,envelope_bytes=fs['occupied_bytes']+70000000,
                    retained_baseline_bytes=fs['occupied_bytes'],planned_growth_bytes=2000))

    def test_admission_guard_metadata_is_validated_before_workspace_creation(self):
        m=self.module()
        for malformed in ('boolean_memory','boolean_free','missing_envelope','inconsistent_forecast'):
            with self.subTest(malformed=malformed),tempfile.TemporaryDirectory() as tmp:
                config=new_config(Path(tmp).resolve());ref=self.prepare(m,config)
                value=m.validate_resource_provision(ref,config=config)
                if malformed=='boolean_memory':value['memory']['allowance_bytes']=True
                elif malformed=='boolean_free':value['filesystems'][0]['free_bytes']=True
                elif malformed=='missing_envelope':del value['filesystems'][0]['envelope_bytes']
                else:value['filesystems'][0]['planned_growth_bytes']=0
                mp=Path(value['measurement']['path']);measurement=json.loads(mp.read_text())
                measurement.update(memory=value['memory'],filesystems=value['filesystems'])
                mp.write_bytes(canonical(measurement));value['measurement']['sha256']=file_hash(mp)
                pp=Path(ref['path']);pp.write_bytes(canonical(value));ref['sha256']=file_hash(pp)
                with patch.object(m,'_workspace',side_effect=AssertionError('invalid guard metadata reached workspace')):
                    with self.assertRaises(ValueError):m._require_resource_provision_v2(ref,config=config)
                    with self.assertRaises(ValueError):m.active_resource_provision(config)
    def test_measured_capacity_and_reprovision_preserve_plan(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());root=Path(config['artifact_root']);root.mkdir()
            (root/'retained').write_bytes(b'keep me')
            first=self.prepare(m,config);original=Path(first['path']).read_bytes()
            result=m.validate_resource_provision(first,config=config)
            self.assertEqual(result['memory']['allowance_bytes'],14*1024**3)
            self.assertEqual(result['filesystems'][0]['permitted_growth_bytes'],7000000)
            self.assertEqual(result['filesystems'][0]['occupied_bytes'],7)
            self.assertEqual(result['planned_bytes']['unknown'],['confirmation','equal_n_replication','inference'])
            second=self.prepare(m,config,previous=first)
            result=m.validate_resource_provision(second,config=config)
            self.assertEqual(result['previous'],first)
            self.assertEqual(Path(first['path']).read_bytes(),original)
            self.assertEqual(result['configuration_hash'],digest(config))
            changed=copy.deepcopy(config);changed['suite_ids']=[99]
            with self.assertRaises(ValueError):m.validate_resource_provision(second,config=changed)
            (root/'retained').unlink()
            with self.assertRaises(ValueError):m.validate_resource_provision(second,config=config,live=True)

    def test_inventory_deduplicates_overlapping_roots_and_hardlinks(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());root=Path(config['artifact_root']);child=root/'child';child.mkdir(parents=True)
            (child/'data').write_bytes(b'abc');os.link(child/'data',root/'alias')
            with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=10000000)),patch('rilo.resource_provision._peak_rss',return_value=1000):
                ref=m.prepare_resource_provision(config,discovery=discovery(),storage_roots=[root,child,root],planned_bytes=forecast(root),output=root/'provision.json')
            result=m.validate_resource_provision(ref,config=config)
            self.assertEqual(result['storage_roots'],[str(root.resolve())])
            self.assertEqual(result['filesystems'][0]['occupied_bytes'],3)
            inventory=json.loads(Path(result['inventory']['path']).read_text())
            for change in ('omit','duplicate'):
                corrupt=copy.deepcopy(inventory)
                corrupt['alias_count']=0 if change=='omit' else corrupt['alias_count']*2
                path=Path(tmp).resolve()/f'{change}.json';path.write_text(json.dumps(corrupt))
                tampered=copy.deepcopy(result);tampered['inventory']={'path':str(path),'sha256':file_hash(path)}
                path=Path(tmp).resolve()/f'provision-{change}.json';path.write_text(json.dumps(tampered))
                with self.assertRaises(ValueError):m.validate_resource_provision({'path':str(path),'sha256':file_hash(path)},config=config)

    def test_shortage_and_source_drift_cannot_be_reprovisioned_away(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());first=self.prepare(m,config)
            with patch('rilo.resource_provision._peak_rss',return_value=32*1024**3),self.assertRaises(ValueError):
                m.validate_resource_provision(first,config=config,live=True)
            with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=1)),self.assertRaises(ValueError):
                m.validate_resource_provision(first,config=config,live=True)
            with patch('rilo.resource_provision.source_manifest',return_value={'changed':'0'*64}),self.assertRaises(ValueError):
                m.validate_resource_provision(first,config=config,live=True)
            plan=forecast(Path(config['artifact_root']));plan['estimates'][0]['bytes']=10000001
            with self.assertRaises(ValueError):self.prepare(m,config,previous=first,plan=plan)

    def test_missing_available_memory_is_explicit_and_missing_physical_fails(self):
        m=self.module()
        sample=discovery();sample['hardware']['available_memory_bytes'].update(value=None,status='unavailable',reason='fixture probe unavailable')
        result=m.memory_admission(sample)
        self.assertEqual(result['allowance_bytes'],16*1024**3)
        self.assertEqual(result['available_policy'],'physical_half_only_available_unavailable')
        sample['hardware']['physical_memory_bytes'].update(value=None,status='unavailable')
        with self.assertRaises(ValueError):m.memory_admission(sample)

    def test_forecast_before_n_and_protected_forecast_are_distinct(self):
        m=self.module()
        from rilo import analysis
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());first=self.prepare(m,config)
            observed=dict(h_values=[.02],measured_suite_seconds=20000.,measured_suite_bytes=10.,
                measured_peak_rss_bytes=1000,fixed_seconds=200000.,fixed_bytes=50.,resource_provision=first)
            early=analysis.resource_forecast_results_first(config,observed,required_n=None)
            self.assertEqual(early['status'],'provisional');self.assertIsNone(early['forecast_bytes'])
            second=self.prepare(m,config,previous=first,plan=forecast(Path(config['artifact_root']),fixed_n=64))
            observed['resource_provision']=second
            result=analysis.resource_forecast_results_first(config,observed,required_n=64)
            self.assertTrue(result['feasible']);self.assertEqual(result['forecast_bytes'],1330.)
            self.assertEqual(result['forecast_seconds'],1480000.)
            with self.assertRaises(ValueError):analysis.resource_forecast_results_first(config,observed,required_n=65)

    def test_reprovision_keeps_mutable_inventory_but_rejects_symlink_and_n_changes(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());root=Path(config['artifact_root']);root.mkdir()
            checkpoint=root/'mutable';checkpoint.write_text('first')
            first=self.prepare(m,config,plan=forecast(root,fixed_n=64))
            checkpoint.write_text('new checkpoint observation with more bytes')
            second=self.prepare(m,config,previous=first,plan=forecast(root,fixed_n=64))
            self.assertEqual(m.validate_resource_provision(first,config=config)['planned_bytes']['fixed_n'],64)
            with patch('rilo.resource_provision._peak_rss',return_value=1000):
                m.validate_resource_provision(second,config=config,live=True)
            destination=root/'different';checkpoint.rename(destination);checkpoint.symlink_to(destination)
            with self.assertRaises(ValueError):m.validate_resource_provision(second,config=config,live=True)
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());first=self.prepare(m,config,plan=forecast(Path(config['artifact_root']),fixed_n=64))
            with self.assertRaises(ValueError):self.prepare(m,config,previous=first,plan=forecast(Path(config['artifact_root']),fixed_n=65))

    def test_measurement_publication_destination_must_be_inventoried(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());root=Path(config['artifact_root']);root.mkdir()
            with self.assertRaises(ValueError):
                m.prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],planned_bytes=forecast(root),output=Path(tmp).resolve()/'outside.json')

    def test_filesystem_capacity_cannot_be_borrowed_from_another_device(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp).resolve();config=new_config(base);root=Path(config['artifact_root']);root.mkdir();other=base/'other';other.mkdir()
            (root/'one').write_bytes(b'abc');(other/'two').write_bytes(b'defg')
            plan=forecast(root);plan['estimates'][0]['bytes']=800
            original=Path.stat
            def stat(path,*args,**kwargs):
                result=original(path,*args,**kwargs)
                if path.is_relative_to(other):
                    values=list(result);values[2]=result.st_dev+1;return os.stat_result(values)
                return result
            def disk(path):return SimpleNamespace(free=10000000 if Path(path).is_relative_to(other) else 1000)
            with patch.object(Path,'stat',stat),patch('rilo.resource_provision.shutil.disk_usage',side_effect=disk),patch('rilo.resource_provision._peak_rss',return_value=1000):
                with self.assertRaisesRegex(ValueError,'safe free capacity'):
                    m.prepare_resource_provision(config,discovery=discovery(),storage_roots=[root,other],planned_bytes=plan,output=root/'provision.json')

    def test_protected_provision_cannot_contradict_configured_n(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());config['phase']='confirmatory';config.pop('selection');config['suite_ids']=[21,22]
            with self.assertRaisesRegex(ValueError,'fixed N'):
                self.prepare(m,config,plan=forecast(Path(config['artifact_root']),fixed_n=3))

    def test_prospective_forecast_rechecks_live_headroom(self):
        m=self.module()
        from rilo.analysis import resource_forecast_results_first
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());ref=self.prepare(m,config,plan=forecast(Path(config['artifact_root']),fixed_n=64))
            observed=dict(h_values=[.02],measured_suite_seconds=20000.,measured_suite_bytes=10.,
                measured_peak_rss_bytes=1000,fixed_seconds=200000.,fixed_bytes=50.,resource_provision=ref)
            with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=1)),self.assertRaisesRegex(ValueError,'shortage'):
                resource_forecast_results_first(config,observed,required_n=64)


    def test_rehashed_provision_rejects_boolean_policy_alias(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());ref=self.prepare(m,config)
            value=json.loads(Path(ref['path']).read_text());value['execution_policy']['wall_clock_termination']=0
            path=Path(config['artifact_root'])/'forged.json';path.write_text(json.dumps(value))
            with self.assertRaises(ValueError):m.validate_resource_provision({'path':str(path),'sha256':file_hash(path)},config=config)


    def test_explicit_nested_device_is_inventoried_planned_and_checked_live(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());root=Path(config['artifact_root']);mounted=root/'mounted';mounted.mkdir(parents=True)
            (mounted/'retained').write_bytes(b'1234567')
            original=Path.stat;device=original(root).st_dev+1
            def stat(path,*args,**kwargs):
                result=original(path,*args,**kwargs)
                if path.is_relative_to(mounted):
                    attrs={k:getattr(result,k) for k in dir(result) if k.startswith('st_')};attrs['st_dev']=device
                    return SimpleNamespace(**attrs)
                return result
            original_open=os.open;original_fstat=os.fstat;opened_paths={}
            def opened(path,flags,*args,**kwargs):
                fd=original_open(path,flags,*args,**kwargs);opened_paths[fd]=Path(path);return fd
            def fstat(fd):
                result=original_fstat(fd)
                if opened_paths.get(fd,root).is_relative_to(mounted):
                    attrs={k:getattr(result,k) for k in dir(result) if k.startswith('st_')};attrs['st_dev']=device
                    return SimpleNamespace(**attrs)
                return result
            plan=forecast(root);plan['estimates'][0].update(root=str(mounted),bytes=123)
            with patch.object(Path,'stat',stat),patch.object(os,'open',side_effect=opened),patch.object(os,'fstat',side_effect=fstat),patch('rilo.resource_provision._peak_rss',return_value=1000),patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=10000000)):
                ref=m.prepare_resource_provision(config,discovery=discovery(),storage_roots=[root,mounted],planned_bytes=plan,output=root/'provision.json')
                value=m.validate_resource_provision(ref,config=config)
                self.assertEqual(value['storage_roots'],[str(root),str(mounted)])
                self.assertEqual(sum(fs['occupied_bytes'] for fs in value['filesystems']),7)
                child=next(fs for fs in value['filesystems'] if fs['device']==device)
                self.assertEqual(child['occupied_bytes'],7);self.assertEqual(child['planned_growth_bytes'],123)
                inventory=json.loads(Path(value['inventory']['path']).read_text())
                self.assertEqual(inventory['file_count'],1)
                rows=[json.loads(line) for line in Path(inventory['records']['path']).read_text().splitlines()]
                self.assertEqual([row['path'] for row in rows],[str(mounted/'retained')])
                def free(path):return SimpleNamespace(free=1 if Path(path).is_relative_to(mounted) else 10000000)
                with patch('rilo.resource_provision.shutil.disk_usage',side_effect=free):
                    with self.assertRaises(ValueError):m.observe_resources(value)
                    with self.assertRaises(ValueError):m.validate_resource_provision(ref,config=config,live=True)
                forged=copy.deepcopy(value);forged['filesystems']=[fs for fs in forged['filesystems'] if fs['device']!=device]
                measurement=json.loads(Path(value['measurement']['path']).read_text());measurement['filesystems']=forged['filesystems']
                measurement_path=root/'forged-measurement.json';measurement_path.write_text(json.dumps(measurement))
                forged['measurement']={'path':str(measurement_path),'sha256':file_hash(measurement_path)}
                path=root/'forged.json';path.write_text(json.dumps(forged))
                with self.assertRaises(ValueError):m.validate_resource_provision({'path':str(path),'sha256':file_hash(path)},config=config)

    def test_undisclosed_nested_device_rejects_before_publication_and_live(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());root=Path(config['artifact_root']);root.mkdir()
            ref=self.prepare(m,config);value=m.validate_resource_provision(ref,config=config)
            mounted=root/'mounted';mounted.mkdir();(mounted/'retained').write_bytes(b'1234567')
            original=Path.stat;device=original(root).st_dev+1
            def stat(path,*args,**kwargs):
                result=original(path,*args,**kwargs)
                if path.is_relative_to(mounted):
                    values=list(result);values[2]=device;return os.stat_result(values)
                return result
            with patch.object(Path,'stat',stat),patch('rilo.resource_provision._peak_rss',return_value=1000),patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=10000000)):
                for destination in (root,mounted):
                    plan=forecast(root);plan['estimates'][0]['root']=str(destination)
                    with self.subTest(destination=destination),self.assertRaises(ValueError):
                        m.prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],planned_bytes=plan,output=root/'unrepresented.json')
                    self.assertFalse((root/'unrepresented.json').exists())
                with self.assertRaises(ValueError):m.observe_resources(value)
                with self.assertRaises(ValueError):m.validate_resource_provision(ref,config=config,live=True)


def field_provenance(config):
    """Real current source identity, explicitly synthetic hardware/environment."""
    from rilo.resource_provision import source_manifest
    manifest=source_manifest();record=discovery();record['capabilities']={'passed':True}
    provenance=dict(schema_version=1,configuration_hash=digest(config),source_tree_hash=digest(manifest),
        generator_hash='1'*64,dependencies_hash='2'*64,environment_hash='3'*64)
    evidence=dict(schema_version=1,source_manifest=manifest,discovery=record,
        generator_manifest={},dependencies={},stable_environment={},git_revision=None)
    return provenance,evidence
