"""RF6 finite policy, retained SD authority and honest incomplete qualification."""
import copy
from contextlib import contextmanager
import importlib.util
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from rilo.artifacts import IntegrityError
from rilo.configuration import read_json
from rilo.provenance import canonical, digest
from rilo.runner import GateError
from rilo.trajectory_config import default_config, validate_trajectory_config
from tests.test_execution_policy import results_first_fixture
from tests.test_resource_provision import discovery, forecast
from tests.test_trajectory_protocol import trial


def planning_fixture(root, stage='pilot'):
    config=results_first_fixture(root)
    config['stage']=stage;config['stratum_ids']=[0]
    if stage in ('pilot','confirmatory'):
        config['method_configs']=[m for m in config['method_configs'] if m['method_id'] in ('right_raw','gd_raw')]
        config['method_configs'].sort(key=lambda m:('right_raw','gd_raw').index(m['method_id']))
        config['selection_binding']=dict(receipt_path=str(Path(root)/'unretained-selection.json'),
            receipt_sha256='a'*64,selected_rates_hash=digest(config['method_configs']))
    return validate_trajectory_config(config)


@contextmanager
def provisioned(config, *, parent=None):
    from rilo.resource_provision import prepare_resource_provision
    from rilo.trajectory_protocol import prepare_trajectory_protocol, authorize_trajectory_protocol, freeze_trajectory_protocol
    root=Path(config['artifact_root']);root.mkdir(parents=True,exist_ok=True)
    with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=10**10)), \
         patch('rilo.resource_provision._peak_rss',return_value=1000):
        plan=forecast(root,fixed_n=2 if config['stage']=='confirmatory' else None)
        for estimate in plan['estimates']:estimate['bytes']=10**7
        ref=prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],planned_bytes=plan,output=root/'provision.json')
        p=prepare_trajectory_protocol(config,purpose='selection' if config['selection_binding']['receipt_path'] is None else 'study',
            resource_provision=ref,parent=parent)
        p=(freeze_trajectory_protocol(p,config['protocol_path']) if config['stage']=='confirmatory' else
           authorize_trajectory_protocol(p,config['protocol_path']))
        yield p


class TrajectoryPlanningTests(unittest.TestCase):
    def require_planning(self):
        self.assertIsNotNone(importlib.util.find_spec('rilo.trajectory_planning'),'RF6 planning module required')

    def test_complete_finite_grammar_and_edge_qualification(self):
        from rilo.trajectory_tuning import search_profile
        tuning=results_first_fixture('/tmp/pure-finite')['tuning']
        ticks=iter(range(0,10000000,200))
        with patch('rilo.trajectory_tuning.perf_counter',side_effect=lambda:next(ticks)):
            result=search_profile(lambda e:trial(e,(e+15.5)**2),tuning)
        self.assertTrue(result['grammar_complete'])
        self.assertEqual([r['exponent'] for r in result['trials']][:11],[-8,-6,-4,-2,0,2,4,-10,-12,-14,-16])
        self.assertEqual(result['selected']['exponent'],-15.5)
        self.assertLessEqual(len(result['trials']),15)
        for sign,edge in ((1,'lower_domain_edge'),(-1,'upper_domain_edge')):
            value=search_profile(lambda e:trial(e,sign*e),tuning)
            self.assertEqual(value['boundary_diagnostic'],edge)
            self.assertEqual(value['status'],'resolved');self.assertIsNone(value['stop_reason'])
        failed=search_profile(lambda e:trial(e,None,2),tuning)
        self.assertTrue(failed['grammar_complete']);self.assertFalse(failed['finite_trial_available'])
        self.assertEqual(failed['status'],'all_incomplete')

    def test_owned_selection_retains_every_competitor_and_pair(self):
        from rilo.trajectory_protocol import run_trajectory_phase
        from rilo.trajectory_evidence import read_receipt,read_stage_receipt
        from rilo.trajectory_oracle import _audit_selection_v2
        from rilo.trajectory_report_inputs import EvidenceClosure
        with tempfile.TemporaryDirectory() as tmp:
            config=planning_fixture(Path(tmp).resolve(),'development')
            original=digest(config)
            with provisioned(config) as protocol:
                tick=[0]
                def clock():tick[0]+=200.;return tick[0]
                with patch('rilo.trajectory_tuning.perf_counter',side_effect=clock), \
                     patch('rilo.trajectories.population_excess_risk',side_effect=AssertionError('evaluator leaked into training')):
                    result=run_trajectory_phase(config,protocol=protocol)
                ref=result['selection'];raw,_=read_receipt(ref)
                self.assertEqual(raw['comparison_scope'],'prespecified_finite_search_policy')
                self.assertTrue(raw['grammar_complete']);self.assertEqual(digest(config),original)
                self.assertEqual(len(raw['profiles']),18)
                self.assertEqual(len([p for p in raw['profiles'] if p['profile']['method_id']=='dense_adam']),4)
                for profile in raw['profiles']:
                    self.assertLessEqual(len(profile['trials']),15)
                    for setting in profile['trials']:self.assertEqual(setting['planned_pairs'],2)
                with patch('rilo.trajectory_tuning.search_profile',side_effect=AssertionError('producer replay')),patch('rilo.generators.child_rng',side_effect=AssertionError('RNG')):
                    self.assertTrue(_audit_selection_v2(raw)['passed'])
                    closure=EvidenceClosure();closure.walk(ref);cold=closure.result();closure.walk(ref)
                    self.assertEqual(closure.result(),cold)
                    from rilo.trajectory_report_read import _ReportReadScope
                    with _ReportReadScope() as reader:
                        owned=EvidenceClosure(_report_read=reader);owned.walk(ref);owned.walk(ref)
                        self.assertEqual(owned.result(),cold)
                    self.assertEqual(read_stage_receipt(ref)[0]['selected_methods'],raw['selected_methods'])
                for mutate in (lambda v:v['profiles'].pop(),lambda v:v['profiles'][0]['trials'].pop(),lambda v:v.update(primary_eligible=1),lambda v:v.update(comparison_scope='global_optimum')):
                    bad=copy.deepcopy(raw);mutate(bad)
                    with self.assertRaises((ValueError,IntegrityError)):_audit_selection_v2(bad)
                from rilo.trajectory_evidence import publish_receipt
                bad=copy.deepcopy(raw);setting=bad['profiles'][0]['trials'][0]
                saved,arrays=read_receipt(setting['receipt']);saved['runs'].pop()
                setting['receipt']=publish_receipt(Path(config['artifact_root']),'trajectory_trial_v1',saved,arrays)
                with self.assertRaises(IntegrityError):_audit_selection_v2(bad)
                mutations={
                    'pair_version':lambda pair:pair.update(schema_version=999),
                    'boolean_version':lambda pair:pair.update(schema_version=True),
                    'pair_claim':lambda pair:pair.update(claim_eligible=True),
                    'boolean_counter':lambda pair:pair.update(rejected_trials=True),
                    'negative_work':lambda pair:pair.update(loss_plus_gradient_evaluations=-1),
                    'negative_rejections':lambda pair:pair.update(rejected_trials=-1),
                    'negative_elapsed':lambda pair:pair.update(evaluation_elapsed_ns=-1),
                    'nonfinite_elapsed':lambda pair:pair.update(evaluation_elapsed_ns=float('inf')),
                    'inconsistent_work':lambda pair:pair.update(loss_plus_gradient_evaluations=pair['loss_plus_gradient_evaluations']+1),
                    'inconsistent_rejections':lambda pair:pair.update(rejected_trials=pair['rejected_trials']+1),
                    'arm_accounting':lambda pair:pair['costs']['rewritten'].update(objective_evaluations=-1),
                    'unknown_progress':lambda pair:pair['progress']['rewritten'].update(status='invented_success'),
                }
                for name,mutate in mutations.items():
                    with self.subTest(tamper=name):
                        bad=copy.deepcopy(raw);profile=bad['profiles'][0];setting=profile['trials'][0]
                        chosen=profile['selected']==setting
                        saved,arrays=read_receipt(setting['receipt']);mutate(saved['runs'][0])
                        for aggregate,pairkey in (('failed_runs','failed_arms'),('loss_plus_gradient_evaluations','loss_plus_gradient_evaluations'),('rejected_trials','rejected_trials')):
                            setting[aggregate]=sum(pair[pairkey] for pair in saved['runs'])
                        saved['summary']={k:v for k,v in setting.items() if k!='receipt'}
                        # JSON itself correctly rejects nonfinite encodings;
                        # all representable corruptions reach the cold audit.
                        if name=='nonfinite_elapsed':
                            with self.assertRaises(ValueError):publish_receipt(Path(config['artifact_root']),'trajectory_trial_v1',saved,arrays)
                            continue
                        setting['receipt']=publish_receipt(Path(config['artifact_root']),'trajectory_trial_v1',saved,arrays)
                        if chosen:profile['selected']=copy.deepcopy(setting)
                        with self.assertRaises((ValueError,IntegrityError)):_audit_selection_v2(bad)

    def test_pilot_owner_binding_rejects_nested_foreign_and_resets(self):
        self.require_planning()
        from rilo.trajectory_planning import _pilot_owner,_require_owner,authorize_pilot_extension
        from rilo.trajectory_execution_scope import _open_stage_execution
        with tempfile.TemporaryDirectory() as tmp:
            config=planning_fixture(Path(tmp).resolve())
            with provisioned(config):
                with self.assertRaises(GateError):authorize_pilot_extension(config,{},Path(config['artifact_root'])/'pilot-extension-4.json')
                with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                    with self.assertRaisesRegex(RuntimeError,'scope failure'):
                        with _pilot_owner(owner):
                            with self.assertRaises(GateError):
                                with _pilot_owner(owner):pass
                            foreign=copy.deepcopy(config);foreign['method_configs'][0]['rate']*=2
                            with self.assertRaises(GateError):_require_owner(foreign)
                            raise RuntimeError('scope failure')
                    with self.assertRaises(GateError):_require_owner(config)
                    with _pilot_owner(owner):self.assertIs(_require_owner(config)[0],owner)
                with self.assertRaises(GateError):
                    with _pilot_owner(owner):pass

    def test_third_prefix_and_large_frozen_n_are_sd_only(self):
        self.require_planning()
        from rilo.trajectory_planning import next_pilot_prefix
        from rilo.trajectory_analysis import pilot_sd
        from rilo.trajectory_protocol import _validate_frozen_plan_v2
        from rilo.trajectory_oracle import audit_pilot_samples
        config=default_config(Path('/tmp/pure-production'),'pilot');config.update(run_id=11,replication_id=0)
        for method in config['method_configs']:method['rate']=.01
        config['selection_binding']=dict(receipt_path='/tmp/selection.json',receipt_sha256='a'*64,selected_rates_hash='b'*64)
        self.assertEqual(config['statistics']['pilot']['bootstrap_resamples'],2000)
        for n in (14,28,56):
            vector=np.zeros(n);vector[-1]=.01
            checks=[]
            for values in (vector,vector+1,-vector):
                check,samples=pilot_sd(values,config);check['values']={'primary':values.tolist(),'final_risk':values.tolist(),'D':values.tolist()}
                self.assertEqual(samples.shape,(2000,));self.assertFalse(samples.flags.writeable)
                self.assertTrue(audit_pilot_samples(check,samples,config)['passed'])
                checks.append(check)
            self.assertEqual({c['expand_for_sd'] for c in checks},{True})
            self.assertEqual({c['required_n'] for c in checks},{None})
            self.assertEqual(next_pilot_prefix(n,precision_satisfied=False,suite_range=(7000000,8000000)),2*n)
            with self.assertRaises(IntegrityError):audit_pilot_samples(checks[-1],samples[:-1],config)
            with self.assertRaises(IntegrityError):audit_pilot_samples(checks[-1],samples.astype(np.float32),config)
        self.assertEqual(next_pilot_prefix(28,precision_satisfied=False,suite_range=(0,40)),40)
        self.assertIsNone(next_pilot_prefix(40,precision_satisfied=False,suite_range=(0,40)))
        self.assertIsNone(next_pilot_prefix(14,precision_satisfied=True,suite_range=(0,100)))
        for args in ((True,False,(0,100)),(14,1,(0,100)),(14,False,(0,10)),(14,False,(0,2**32+1))):
            with self.subTest(args=args),self.assertRaises(ValueError):next_pilot_prefix(args[0],precision_satisfied=args[1],suite_range=args[2])
        from rilo.analysis import choose_suite_count
        upper=.0564
        self.assertEqual(choose_suite_count(upper,.02,minimum=8),33)
        protected=default_config(Path('/tmp/pure-protected'),'confirmatory');protected.update(run_id=11,replication_id=0)
        protected['statistics']['fixed_n']=33;protected['suite_ids']=list(range(8000000,8000033))
        for method in protected['method_configs']:method['rate']=.01
        protected['selection_binding']=copy.deepcopy(config['selection_binding'])
        planning=dict(required_n=33,planning_status='feasible',sd_precision_satisfied=True,resource_passed=True,
                      measured_suite_bytes=100,memory_allowance_bytes=100000)
        provision=dict(planned_bytes=forecast(Path(protected['artifact_root']),fixed_n=33),memory={'allowance_bytes':100000})
        for estimate in provision['planned_bytes']['estimates']:estimate['bytes']=10000
        _validate_frozen_plan_v2(protected,planning,provision)
        bad=copy.deepcopy(protected);bad['statistics']['fixed_n']=34;bad['suite_ids'].append(8000033)
        with self.assertRaises((ValueError,IntegrityError,GateError)):_validate_frozen_plan_v2(bad,planning,provision)
        small=copy.deepcopy(provision);small['planned_bytes']['estimates'][1]['bytes']=1
        with self.assertRaises(GateError):_validate_frozen_plan_v2(protected,planning,small)

    def test_initial_prefix_and_fixture_n_remain_exact(self):
        config=planning_fixture('/tmp/fixture-prefix')
        for ids in ([22,23],[21,23]):
            bad=copy.deepcopy(config);bad['suite_ids']=ids
            with self.subTest(ids=ids),self.assertRaises(ValueError):validate_trajectory_config(bad)
        for initial,n in ((14,2),(2,33)):
            bad=copy.deepcopy(config);bad['statistics']['pilot']['initial_suites']=initial;bad['statistics']['fixed_n']=n
            with self.assertRaises(ValueError):validate_trajectory_config(bad)

    def test_unadmitted_or_tampered_expansion_rejects_before_rng(self):
        from rilo.trajectory_tasks import generate_regression_case
        with tempfile.TemporaryDirectory() as tmp:
            config=planning_fixture(Path(tmp).resolve());root=Path(config['artifact_root']);root.mkdir(parents=True)
            identity=dict(run_id=11,replication_id=0,stage='pilot',suite_id=23,stratum_id=0,data_repetition_id=0)
            with patch('rilo.trajectory_tasks.trajectory_rng',side_effect=AssertionError('unadmitted RNG')):
                with self.assertRaises((ValueError,IntegrityError)):generate_regression_case(config,identity)
                (root/'pilot-extension-4.json').write_text('{}')
                with self.assertRaises((ValueError,IntegrityError)):generate_regression_case(config,identity)
                (root/'pilot-extension-4.json').unlink();(root/'pilot-extension-8.json').write_text('{}')
                with self.assertRaises((ValueError,IntegrityError)):generate_regression_case(config,identity)

    def test_new_seal_requires_provision_and_rejected_closure_is_atomic(self):
        from rilo import trajectory_protocol as protocols
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_report_read import _ReportReadScope
        with tempfile.TemporaryDirectory() as tmp:
            config=planning_fixture(Path(tmp).resolve(),'confirmatory')
            with provisioned(config) as protocol:
                bad=copy.deepcopy(protocol);bad['resource_provision']=None;bad['seal_hash']=protocols._hash_protocol(bad)
                with self.subTest(check='seal provision'),self.assertRaises((ValueError,IntegrityError)):protocols.validate_protocol(bad,sealed=True)
                snapshot=protocols._capture_qualification_v2(protocol,output=Path(config['artifact_root'])/'snapshot.json',operation_references=[])
                bad=copy.deepcopy(snapshot);bad['parent_error']='suppressed'
                with _ReportReadScope() as reader:
                    closure=EvidenceClosure(_report_read=reader)
                    with self.assertRaises(IntegrityError):closure.walk(bad)
                    self.assertEqual(closure.references,{})
                    self.assertEqual(reader._resource_provisions,{})
                    closure.walk(snapshot);closure.result()
                with _ReportReadScope() as reader:
                    closure=EvidenceClosure(_report_read=reader)
                    closure.resource_provision(protocol['resource_provision'],config=config)
                    before_refs=dict(closure.references);before_roots=dict(reader._resource_provisions)
                    original=closure._retain
                    def reject(ref,root=None):
                        if ref['path']==snapshot['link_set']['path']:raise IntegrityError('late adoption failure')
                        return original(ref,root)
                    with patch.object(closure,'_retain',side_effect=reject),self.assertRaises(IntegrityError):closure.walk(snapshot)
                    self.assertEqual(closure.references,before_refs);self.assertEqual(reader._resource_provisions,before_roots)
                    closure.walk(snapshot);closure.result()

    def test_finalized_pilot_closure_cycle_and_plain_then_typed_seal(self):
        from rilo.trajectory_protocol import run_trajectory_phase
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_evidence import read_stage_receipt,file_reference
        with tempfile.TemporaryDirectory() as tmp:
            config=planning_fixture(Path(tmp).resolve());config['statistics']['pilot']['suite_range']=[21,23]
            with provisioned(config) as protocol:
                run_trajectory_phase(config,protocol=protocol)
                root=Path(config['artifact_root']);ref=read_json(root/'run-result.json')
                value=read_stage_receipt(ref)[0];seal=root/value['finalization_pointer']
                self.assert_rooted_planning_repeats(value['checks'][0],root)
                # Count traversal allocations, without replacing any owner,
                # source/protocol/finalization/scientific validator. A cycle
                # fails promptly instead of recursing through costly I/O.
                original=EvidenceClosure.__init__;count=[0]
                def init(instance,*args,**kwargs):
                    count[0]+=1
                    if count[0]>20:raise AssertionError('finalized raw/seal cycle lost its seen guard')
                    original(instance,*args,**kwargs)
                with patch.object(EvidenceClosure,'__init__',init):
                    closure=EvidenceClosure();closure.walk(ref);closure.result()
                cold=closure.result();closure.walk(ref);self.assertEqual(closure.result(),cold)
                from rilo.trajectory_report_read import _ReportReadScope
                with _ReportReadScope() as reader:
                    owned=EvidenceClosure(_report_read=reader);owned.walk(ref);owned.walk(ref)
                    self.assertEqual(owned.result(),cold)
                plain={k:ref[k] for k in ('path','sha256')}
                closure=EvidenceClosure();closure.file(plain)
                saved=seal.read_bytes();seal.write_bytes(b'{}')
                with self.assertRaises((ValueError,IntegrityError)):closure.walk(ref)
                seal.write_bytes(saved);closure.walk(ref)
                self.assertIn(file_reference(seal),closure.result())

    def assert_rooted_planning_repeats(self,ref,root):
        from contextlib import nullcontext
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_report_read import _ReportReadScope
        relative=dict(ref,path=str(Path(ref['path']).relative_to(root)))
        for owned in (False,True):
            with self.subTest(kind=ref['kind'],owned=owned):
                with (_ReportReadScope() if owned else nullcontext()) as reader:
                    closure=EvidenceClosure(_report_read=reader)
                    closure.walk(relative,root);expected=closure.result()
                    closure.walk(relative,root);closure.walk(ref)
                    self.assertEqual(closure.result(),expected)
                    for bad,anchor in ((dict(relative,kind='trajectory_pilot_extension_v1'),root),
                                       (dict(relative,sha256='0'*64),root),
                                       (relative,root/'foreign')):
                        before=dict(closure.references)
                        roots=None if reader is None else dict(reader._resource_provisions)
                        with self.assertRaises((ValueError,IntegrityError,OSError)):closure.walk(bad,anchor)
                        self.assertEqual(closure.references,before)
                        if reader is not None:self.assertEqual(reader._resource_provisions,roots)
                    closure.walk(relative,root);self.assertEqual(closure.result(),expected)

    def test_fixture_seal_forecast_present_pilot_and_public_oracle_boundary(self):
        from rilo import trajectory_protocol as protocols
        from rilo.resource_provision import prepare_resource_provision
        with tempfile.TemporaryDirectory() as tmp:
            config=planning_fixture(Path(tmp).resolve(),'confirmatory')
            with provisioned(config) as protocol:
                with self.subTest(check='oracle release'),patch('rilo.trajectory_oracle.audit_trajectory_oracle',side_effect=AssertionError('protected oracle released')):
                    with self.assertRaises(GateError):protocols.collect_trajectory_oracle(config)
                with self.subTest(check='present pilot'):
                    bad=copy.deepcopy(protocol);bad['pilot']=dict(path='/tmp/capped.json',sha256='a'*64,kind='trajectory_pilot_v1')
                    bad['seal_hash']=protocols._hash_protocol(bad)
                    with self.assertRaises((ValueError,IntegrityError)):protocols.validate_protocol(bad,sealed=True)
                    with patch('rilo.provenance.discover',side_effect=AssertionError('invalid pilot before discovery')):
                        with self.assertRaises((ValueError,IntegrityError)):
                            protocols.prepare_trajectory_protocol(config,resource_provision=protocol['resource_provision'],pilot=bad['pilot'])
            # A real pre-pilot provision is source-bound but cannot stand in
            # for the closed protected N2 forecast, even for conformance.
            root=Path(config['artifact_root'])
            with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=10**10)),patch('rilo.resource_provision._peak_rss',return_value=1000):
                ref=prepare_resource_provision(config,discovery=discovery(),storage_roots=[root],planned_bytes=forecast(root),output=root/'pre-pilot-provision.json')
                bad=copy.deepcopy(protocol);bad['resource_provision']=ref;bad['seal_hash']=protocols._hash_protocol(bad)
                with self.subTest(check='forecast'),self.assertRaises((ValueError,IntegrityError,GateError)):protocols.validate_protocol(bad,sealed=True)

    def test_owned_pilot_chain_is_immutable_and_cold(self):
        self.require_planning()
        from rilo.trajectory_protocol import run_trajectory_phase,verify_pilot_plan
        from rilo.trajectory_planning import admitted_pilot_ids,_pilot_extension_refs,_read_pilot_check,authorize_pilot_extension
        from rilo.trajectory_evidence import read_receipt,finalized_suites
        from rilo.trajectory_report_inputs import EvidenceClosure
        # These deterministic genuine fixture suites retain unresolved SD at
        # all three prefixes; no SD producer, completed suite or owner is mocked.
        with tempfile.TemporaryDirectory() as tmp:
            config=planning_fixture(Path(tmp).resolve());config['statistics']['pilot']['suite_range']=[21,29]
            before=digest(config)
            with provisioned(config) as protocol:
                result=run_trajectory_phase(config,protocol=protocol)
                refs=_pilot_extension_refs(config)
                self.assertEqual(result['admitted_prefix'],8)
                self.assertEqual(len(refs),2);self.assertEqual(len(result['checks']),3)
                self.assertEqual(list(admitted_pilot_ids(config,refs)),list(range(21,29)))
                self.assertEqual(digest(config),before);self.assertEqual(config['suite_ids'],[21,22])
                self.assertFalse(result['claim_eligible'])
                self.assertEqual(result['planning_status'],'pilot_namespace_exhausted')
                with self.assertRaises(ValueError):finalized_suites(config,protocol['provenance'],suite_ids=list(range(21,29)))
                self.assertEqual(len(finalized_suites(config,protocol['provenance'],suite_ids=list(range(21,29)),pilot_extensions=refs)['suites']),8)
                with self.assertRaises((ValueError,IntegrityError)):admitted_pilot_ids(config,list(reversed(refs)))
                root=Path(config['artifact_root']);ref=read_json(root/'run-result.json')
                with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')),patch('rilo.trajectory_analysis.child_rng',side_effect=AssertionError('new SD RNG')):
                    self.assertEqual(verify_pilot_plan(ref,config,protocol['provenance'],require_feasible=False),result)
                    closure=EvidenceClosure();closure.walk(ref);closure.result()
                    check=_read_pilot_check(result['checks'][0],config=config)
                    with self.assertRaises((ValueError,IntegrityError,GateError)):
                        authorize_pilot_extension(config,check,root/'pilot-extension-4.json')
                raw,arrays=read_receipt(result['checks'][0]);bad=copy.deepcopy(raw);bad['expand_for_sd']=False
                from rilo.trajectory_evidence import publish_receipt
                badref=publish_receipt(root,'trajectory_pilot_check_v2',bad,arrays)
                with self.assertRaises((ValueError,IntegrityError)):_read_pilot_check(badref,config=config)

    def test_every_linked_replica_qualifies_parent(self):
        from rilo import trajectory_protocol as protocols
        self.assertTrue(hasattr(protocols,'_capture_qualification_v2'),'immutable qualification2 capture required')
        from rilo.trajectory_evidence import file_reference,read_receipt
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_report_read import _ReportReadScope
        with tempfile.TemporaryDirectory() as tmp:
            config=planning_fixture(Path(tmp).resolve()/'parent','confirmatory')
            with provisioned(config) as parent:
                root=Path(config['artifact_root']);links=root/'replications';links.mkdir()
                empty=protocols._capture_qualification_v2(parent,output=root/'empty.json',operation_references=[])
                self.assertFalse(protocols._validate_qualification_v2(parent,empty)['claim_eligible'])
                for rid in (10,2):
                    child=copy.deepcopy(config);child.update(replication_id=rid,artifact_root=str(Path(tmp).resolve()/f'child{rid}'),protocol_path=str(links/f'protocol-{rid}.json'),
                        replication=dict(is_replication=True,parent_run_id=config['run_id'],parent_replication_id=0,parent_configuration_hash=digest(config)))
                    with provisioned(child,parent=file_reference(config['protocol_path'])) as sealed:
                        self.assertEqual(sealed['config']['statistics']['fixed_n'],2)
                        link=dict(schema_version=1,replication_id=rid,protocol=file_reference(child['protocol_path']))
                        (links/f'link-{rid}.json').write_bytes(canonical(link))
                snapshot=protocols._capture_qualification_v2(parent,output=root/'qualification.json',operation_references=[])
                self.assert_rooted_planning_repeats(snapshot['link_set'],root)
                self.assertIsNone(snapshot['parent_inference']);self.assertEqual(snapshot['parent_error'],'inference_not_retained')
                with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')),patch('rilo.generators.child_rng',side_effect=AssertionError('RNG')):
                    result=protocols._validate_qualification_v2(parent,snapshot)
                    self.assertEqual([r['replication_id'] for r in result['outcomes']],[0,2,10])
                    self.assertFalse(result['claim_eligible']);self.assertFalse(result['passed'])
                    closure=EvidenceClosure();closure.walk(snapshot);cold=closure.result()
                    with _ReportReadScope() as reader:
                        self.assertEqual(protocols._validate_qualification_v2(parent,snapshot,report_read=reader),result)
                        owned=EvidenceClosure(_report_read=reader);owned.walk(snapshot);self.assertEqual(owned.result(),cold)
                for children in (snapshot['children'][:-1],snapshot['children'][::-1],snapshot['children']*2):
                    bad=copy.deepcopy(snapshot);bad['children']=children
                    with self.assertRaises((ValueError,IntegrityError)):protocols._validate_qualification_v2(parent,bad)
                bad=copy.deepcopy(snapshot);bad['parent_error']='favorable suppression'
                with self.assertRaises((ValueError,IntegrityError)):protocols._validate_qualification_v2(parent,bad)
                for key,kind in (('parent_inference','trajectory_inference_v3'),('parent_oracle_operation','trajectory_oracle_operation_v3')):
                    bad=copy.deepcopy(snapshot);bad[key]=dict(path=str(root/'unsupported.json'),sha256='a'*64,kind=kind)
                    with self.assertRaises((ValueError,IntegrityError)):protocols._validate_qualification_v2(parent,bad)
                # A later immutable child requires a new capture; it cannot
                # rewrite the membership authority of the historical snapshot.
                child=copy.deepcopy(config);child.update(replication_id=3,artifact_root=str(Path(tmp).resolve()/'child3'),protocol_path=str(links/'protocol-3.json'),
                    replication=dict(is_replication=True,parent_run_id=config['run_id'],parent_replication_id=0,parent_configuration_hash=digest(config)))
                with provisioned(child,parent=file_reference(config['protocol_path'])):
                    (links/'link-3.json').write_bytes(canonical(dict(schema_version=1,replication_id=3,protocol=file_reference(child['protocol_path']))))
                self.assertEqual([r['replication_id'] for r in protocols._validate_qualification_v2(parent,snapshot)['outcomes']],[0,2,10])
                fresh=protocols._capture_qualification_v2(parent,output=root/'qualification-later.json',operation_references=[])
                self.assertEqual([r['replication_id'] for r in protocols._validate_qualification_v2(parent,fresh)['outcomes']],[0,2,3,10])
                (root/'inference.json').write_text('{}')
                with self.assertRaises((ValueError,IntegrityError)):protocols._capture_qualification_v2(parent,output=root/'invalid.json',operation_references=[])
                with self.assertRaises((ValueError,IntegrityError,GateError)):protocols.load_trajectory_inference(parent,linked_children=[])
                with self.assertRaises(GateError):protocols.run_trajectory_phase(config,protocol=parent)
