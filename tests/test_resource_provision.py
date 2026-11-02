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
from rilo.provenance import digest, file_hash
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


class ResourceProvisionTests(unittest.TestCase):
    def module(self):
        self.assertIsNotNone(importlib.util.find_spec('rilo.resource_provision'), 'measured resource provision implementation required')
        from rilo import resource_provision
        return resource_provision

    def prepare(self, module, config, *, previous=None, plan=None, free_bytes=1000000):
        root=Path(config['artifact_root']);root.mkdir(exist_ok=True)
        folder=root/'resource-provisions';folder.mkdir(exist_ok=True)
        output=folder/('000000.json' if previous is None else '000001.json')
        with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=free_bytes)),patch('rilo.resource_provision._peak_rss',return_value=1000):
            return module.prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],
                planned_bytes=plan or forecast(root),output=output,previous=previous)

    def test_measured_capacity_and_reprovision_preserve_plan(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());root=Path(config['artifact_root']);root.mkdir()
            (root/'retained').write_bytes(b'keep me')
            first=self.prepare(m,config);original=Path(first['path']).read_bytes()
            result=m.validate_resource_provision(first,config=config)
            self.assertEqual(result['memory']['allowance_bytes'],14*1024**3)
            self.assertEqual(result['filesystems'][0]['permitted_growth_bytes'],700000)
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
            with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=1000000)),patch('rilo.resource_provision._peak_rss',return_value=1000):
                ref=m.prepare_resource_provision(config,discovery=discovery(),storage_roots=[root,child,root],planned_bytes=forecast(root),output=root/'provision.json')
            result=m.validate_resource_provision(ref,config=config)
            self.assertEqual(result['storage_roots'],[str(root.resolve())])
            self.assertEqual(result['filesystems'][0]['occupied_bytes'],3)
            inventory=json.loads(Path(result['inventory']['path']).read_text())
            for change in ('omit','duplicate'):
                corrupt=copy.deepcopy(inventory)
                corrupt['files']=[] if change=='omit' else corrupt['files']*2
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
            plan=forecast(Path(config['artifact_root']));plan['estimates'][0]['bytes']=1000001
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
            def disk(path):return SimpleNamespace(free=1000000 if Path(path).is_relative_to(other) else 1000)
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
                    values=list(result);values[2]=device;return os.stat_result(values)
                return result
            plan=forecast(root);plan['estimates'][0].update(root=str(mounted),bytes=123)
            with patch.object(Path,'stat',stat),patch('rilo.resource_provision._peak_rss',return_value=1000),patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=1000000)):
                ref=m.prepare_resource_provision(config,discovery=discovery(),storage_roots=[root,mounted],planned_bytes=plan,output=root/'provision.json')
                value=m.validate_resource_provision(ref,config=config)
                self.assertEqual(value['storage_roots'],[str(root),str(mounted)])
                self.assertEqual(sum(fs['occupied_bytes'] for fs in value['filesystems']),7)
                child=next(fs for fs in value['filesystems'] if fs['device']==device)
                self.assertEqual(child['occupied_bytes'],7);self.assertEqual(child['planned_growth_bytes'],123)
                inventory=json.loads(Path(value['inventory']['path']).read_text())
                self.assertEqual(len(inventory['files']),1);self.assertEqual(inventory['files'][0]['paths'],[str(mounted/'retained')])
                def free(path):return SimpleNamespace(free=1 if Path(path).is_relative_to(mounted) else 1000000)
                with patch('rilo.resource_provision.shutil.disk_usage',side_effect=free):
                    self.assertFalse(m.observe_resources(value)['storage_satisfied'])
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
            with patch.object(Path,'stat',stat),patch('rilo.resource_provision._peak_rss',return_value=1000),patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=1000000)):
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
