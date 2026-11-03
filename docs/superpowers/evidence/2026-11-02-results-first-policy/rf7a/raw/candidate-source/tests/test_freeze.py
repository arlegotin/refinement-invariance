"""Fully bound temporary protocols fail closed before protected draws."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from rilo.analysis import freeze_protocol, validate_frozen_run
from rilo.artifacts import SuiteKey, RowKey, save_checkpoint, IntegrityError
from rilo.configuration import strata
from rilo.generators import generate_case
from rilo.provenance import build_provenance, file_hash, digest
from rilo.rules import MethodConfig
from rilo.tuning import select_local_rules, fixed_methods
from tests.test_runner import tiny_config


def stage_evidence(path,provenance,stage,*,elapsed_ns=100,peak=1000,allowance=1000000):
    from rilo.runner import SELECTION_COST_BOUNDARY,PILOT_COST_BOUNDARY
    cost=dict(schema_version=1,elapsed_ns=elapsed_ns,whole_run_peak_rss_bytes=peak,
        memory_admission=dict(allowance_bytes=allowance),memory_budget_satisfied=peak<=allowance,
        boundary=SELECTION_COST_BOUNDARY if stage=='selection' else PILOT_COST_BOUNDARY,
        **{f'{stage}_artifact_hash':file_hash(path)})
    save_checkpoint(path.parent/f'{stage}-cost.json',dict(schema_version=1,provenance=provenance,**{f'{stage}_cost':cost}),{})


def admission_evidence(path,provenance,stage,config):
    from types import SimpleNamespace
    from rilo.runner import _publish_completed_admission,_storage_bytes
    from rilo.artifacts import load_checkpoint
    owner=SimpleNamespace(root=path.parent,provenance=provenance)
    state,_=load_checkpoint(path.parent/f'{stage}-cost.json',provenance);cost=state[f'{stage}_cost']
    gate=dict(schema_version=1,status='passed',failure_code=None,failure_reason=None,memory_budget_satisfied=True,
        memory_allowance_bytes=cost['memory_admission']['allowance_bytes'],whole_run_peak_rss_bytes=cost['whole_run_peak_rss_bytes'],
        current_process_peak_rss_bytes=cost['whole_run_peak_rss_bytes'],storage_budget_satisfied=True,
        storage_used_bytes=_storage_bytes(path.parent),storage_budget_bytes=config['resources']['storage_budget_bytes'])
    _publish_completed_admission(config,owner,stage,path,gate,cost['elapsed_ns'],True,0)


def protocol_fixture(root,*,distinct=True,limited=False):
    """Real selection/checkpoint/provenance codecs; only calibration data are synthetic."""
    from rilo.analysis import calibrate_pilot,summarize_pairs,stage_resource_binding
    from rilo.artifacts import SuiteStore
    from tests.test_analysis import sd_criterion,bootstrap_budget,rng_spec,forecast
    config=tiny_config(root);settings=config.pop('selection');config.update(phase='confirmatory',suite_ids=list(range(3)))
    candidate=MethodConfig('synthetic_candidate','mixed',(.2,.7,.1),False).to_json()
    comparator=fixed_methods()[2].to_json()
    if not distinct:candidate=comparator
    config['method_configs']=list({m['method_id']:m for m in (candidate,comparator)}.values())
    provenance,evidence=build_provenance(config)
    development=copy.deepcopy(config);development.update(phase='development',suite_ids=[0],artifact_root=str(root/'development'))
    development['selection']=settings
    dev_provenance,_=build_provenance(development)
    cases=[generate_case(s,run_id=config['run_id'],replication_id=config['replication_id'],phase='development',suite_id=0) for s in strata(config)]
    selected=select_local_rules(cases,tau_tune=1e-6,budget=dict(max_q=8,max_evaluations=1000,max_wall_seconds=10.))
    # Synthetic development artifact explicitly fixes the comparison before pilot.
    selected.update(candidate=candidate,comparator=comparator,distinct_candidate=distinct,
                    no_comparison_reason=None if distinct else 'coefficient equality')
    selection_path=root/'development'/'selection.json'
    save_checkpoint(selection_path,dict(schema_version=1,provenance=dev_provenance,selection=selected),{})
    binding=dict(artifact=str(selection_path),sha256=file_hash(selection_path),provenance=dev_provenance)
    pilot_config=copy.deepcopy(config);pilot_config.update(phase='pilot',suite_ids=list(range(100,128)),artifact_root=str(root/'pilot'))
    pilot_config['pilot']=dict(h=.1,sd_precision_criterion=sd_criterion(),bootstrap_calibration_budget=bootstrap_budget(),
        resource_forecast=dict(h_values=[.05,.1],confirmation_resources=copy.deepcopy(config['resources'])),selection=binding)
    pilot_provenance,_=build_provenance(pilot_config)
    resources=forecast()
    if limited:resources['runtime_budget_seconds']=1.
    data=np.linspace(-.02,.02,28) if distinct else np.zeros(28)
    data=data[:14]
    result=calibrate_pilot(data,h=.1,criterion=sd_criterion(),rng_spec=rng_spec('pilot'),
                          budget=bootstrap_budget(),resource_forecast=resources)
    if not distinct:result.update(planning_status='no_distinct_candidate',sd_upper=0.)
    used=pilot_config['suite_ids'][:14]
    with SuiteStore(Path(pilot_config['artifact_root']),pilot_provenance) as store:
        for suite,difference in zip(used,data):
            keys={RowKey(config['run_id'],config['replication_id'],'pilot',suite,f"s{s['stratum_id']:03d}-d0",method['method_id'],int(mass))
                  for s in strata(config) for method in config['method_configs'] for mass in config['population']['mass_map']}
            rows=[dict(**{k:v for k,v in key.to_json().items() if k!='schema_version'},stratum_id=int(key.case_id[1:4]),
                data_repetition_id=0,gradient_norm=1.,status='ok',residual_relative=.5+float(difference) if key.method_id==candidate['method_id'] else .5)
                for key in sorted(keys)]
            store.commit_suite(SuiteKey(config['run_id'],config['replication_id'],'pilot',suite),rows,keys)
        paired=summarize_pairs(store,dict(pilot_config,suite_ids=used),candidate['method_id'],comparator['method_id'])
    result.update(pilot_config=pilot_config,config_hash=digest(pilot_config),selection_artifact_hash=binding['sha256'],
        suite_ids=used,paired_summary=paired,paired_summary_hash=digest(paired),distinct_candidate=distinct,
        no_comparison_reason=selected['no_comparison_reason'],calibration_resamples_actual=result['bootstrap_resamples'])
    pilot_path=root/'pilot'/'pilot.json'
    save_checkpoint(pilot_path,dict(schema_version=1,provenance=pilot_provenance,pilot=result),{})
    stage_evidence(selection_path,dev_provenance,'selection')
    stage_evidence(pilot_path,pilot_provenance,'pilot')
    admission_evidence(selection_path,dev_provenance,'selection',development)
    admission_evidence(pilot_path,pilot_provenance,'pilot',pilot_config)
    expected=[]
    for suite in config['suite_ids']:
        for s in strata(config):
            for method in config['method_configs']:
                for mass in config['population']['mass_map']:
                    expected.append(RowKey(config['run_id'],config['replication_id'],'confirmatory',suite,f"s{s['stratum_id']:03d}-d0",method['method_id'],int(mass)).to_json())
    draft=dict(schema_version=1,protocol_scope='exploratory_fixture',state='draft',freeze_hash=None,config=config,provenance=provenance,
        source_revision=evidence['git_revision'],selection=binding,
        primary=dict(candidate_id=candidate['method_id'],comparator_id=comparator['method_id'],metric='suite_mean_r',independent_unit='suite_index',
                     distinct_candidate=distinct,no_comparison_reason=selected['no_comparison_reason']),planned_n=3,h=.1,sd_upper=result['sd_upper'],
        sd_precision_criterion=sd_criterion(),pilot=dict(artifact=str(pilot_path),sha256=file_hash(pilot_path),provenance=pilot_provenance),
        planning_status=result['planning_status'],tau_tune=1e-6,missing_failure_policy='retain_all_planned_rows_block_unqualified_comparison_v1',
        confidence=.95,interval_type='paired_student_t',bootstrap=dict(rng_spec=rng_spec(),budget=bootstrap_budget(),master_seed=20261031,
            namespace='bootstrap',bit_generator='PCG64',seed_derivation='SeedSequence_words_v1',
            percentiles=[.025,.975],endpoint_mc_target_fraction=.1),expected_row_keys=expected)
    draft['resource_evidence']=dict(selection=stage_resource_binding(binding,'selection'),
        pilot=stage_resource_binding(draft['pilot'],'pilot'))
    return freeze_protocol(draft,root/'frozen.json')


class FreezeTests(unittest.TestCase):
    def test_seal_is_self_hashed_immutable_and_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);protocol=protocol_fixture(root);path=root/'frozen.json';before=path.read_bytes()
            unsigned=copy.deepcopy(protocol);unsigned['freeze_hash']=None
            self.assertEqual(protocol['freeze_hash'],digest(unsigned))
            self.assertEqual(freeze_protocol(protocol,path),protocol);self.assertEqual(path.read_bytes(),before)
            changed=copy.deepcopy(protocol);changed.update(state='draft',freeze_hash=None,h=.09)
            with self.assertRaises((ValueError,IntegrityError)):freeze_protocol(changed,path)
            self.assertEqual(path.read_bytes(),before)

    def test_every_missing_field_and_hash_drift_reject_without_rng(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=protocol_fixture(Path(tmp));config=protocol['config'];actual=protocol['provenance']
            with patch('rilo.generators.child_rng',side_effect=AssertionError('protected RNG consumed')):
                validate_frozen_run(config,protocol,actual)
                for field in protocol:
                    bad=copy.deepcopy(protocol);del bad[field]
                    if field!='freeze_hash':
                        bad['freeze_hash']=None;bad['freeze_hash']=digest(bad)
                    with self.subTest(missing=field),self.assertRaises(ValueError):validate_frozen_run(config,bad,actual)
                for field in actual:
                    if field=='schema_version':continue
                    bad=dict(actual);bad[field]='f'*64
                    with self.subTest(drift=field),self.assertRaises(ValueError):validate_frozen_run(config,protocol,bad)
                bad=copy.deepcopy(config);bad['suite_ids']=[99]
                with self.assertRaises(ValueError):validate_frozen_run(bad,protocol,actual)
                for field in ('candidate_id','metric','distinct_candidate'):
                    bad=copy.deepcopy(protocol);del bad['primary'][field]
                    bad['freeze_hash']=None;bad['freeze_hash']=digest(bad)
                    with self.subTest(missing=field),self.assertRaises(ValueError):validate_frozen_run(config,bad,actual)

    def test_selection_and_pilot_artifact_drift_fail_before_rng(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=protocol_fixture(Path(tmp))
            for binding in ('selection','pilot'):
                path=Path(protocol[binding]['artifact']);before=path.read_bytes();path.write_bytes(before+b' ')
                with self.subTest(binding=binding),patch('rilo.generators.child_rng',side_effect=AssertionError('draw')),self.assertRaises(ValueError):
                    validate_frozen_run(protocol['config'],protocol,protocol['provenance'])
                path.write_bytes(before)

    def test_freeze_rejects_fabricated_current_identity_and_nested_unknown_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);protocol=protocol_fixture(root)
            variants=[]
            for section,key,value in [('provenance','source_tree_hash','f'*64),('bootstrap','bogus',1),('primary','bogus',1),('sd_precision_criterion','bogus',1)]:
                draft=copy.deepcopy(protocol);draft.update(state='draft',freeze_hash=None);draft[section][key]=value;variants.append(draft)
            for i,draft in enumerate(variants):
                with self.subTest(i=i),self.assertRaises(ValueError):freeze_protocol(draft,root/f'bad-{i}.json')
            self.assertFalse(any(root.glob('bad-*.json')))

    def test_no_candidate_and_resource_limited_branches_seal_without_claim(self):
        from rilo.analysis import analyze_suites
        from rilo.artifacts import SuiteStore
        for distinct,limited,status in [(False,False,'no_distinct_candidate'),(True,True,'resource_limited')]:
            with self.subTest(status=status),tempfile.TemporaryDirectory() as tmp:
                protocol=protocol_fixture(Path(tmp),distinct=distinct,limited=limited)
                with SuiteStore(Path(protocol['config']['artifact_root']),protocol['provenance']) as store:
                    result=analyze_suites(store,protocol,'confirmatory')
                self.assertEqual(result['claim_status'],status)
                self.assertFalse(result['robust_superiority'])

    def test_freeze_requires_completed_pilot_stage_cost_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);protocol=protocol_fixture(root)
            # The primary artifact alone cannot fabricate historical compute/admission.
            cost_path=Path(protocol['pilot']['artifact']).parent/'pilot-cost.json'
            if cost_path.exists():cost_path.unlink()
            draft=copy.deepcopy(protocol);draft.update(state='draft',freeze_hash=None)
            with self.assertRaises(ValueError):freeze_protocol(draft,root/'incomplete.json')

    def test_production_config_requires_full_main_population_and_fixture_cannot_be_promoted(self):
        from rilo.configuration import validate_config,read_json
        root_path=Path(__file__).resolve().parents[1]
        config=read_json(root_path/'configs/development.json');config['execution_scope']='production'
        self.assertEqual(validate_config(config)['population']['name'],'main_v1')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);protocol=protocol_fixture(root)
            tiny=copy.deepcopy(protocol['config']);tiny['execution_scope']='production'
            with self.assertRaises(ValueError):validate_config(tiny)
            draft=copy.deepcopy(protocol);draft.update(state='draft',freeze_hash=None,protocol_scope='production_main')
            with self.assertRaises(ValueError):freeze_protocol(draft,root/'promoted.json')
            self.assertFalse((root/'promoted.json').exists())

    def test_nested_missing_freeze_fields_fail_even_with_recomputed_seal(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=protocol_fixture(Path(tmp))
            sections=[('bootstrap',),('bootstrap','rng_spec'),('bootstrap','budget'),('provenance',),('selection',),('pilot',),
                ('sd_precision_criterion',),('config','numerics'),('config','timing'),('config','resources'),('config','population')]
            with patch('rilo.generators.child_rng',side_effect=AssertionError('protected RNG consumed')):
                for section in sections:
                    original=protocol
                    for name in section:original=original[name]
                    for field in original:
                        bad=copy.deepcopy(protocol);target=bad
                        for name in section:target=target[name]
                        del target[field];bad['freeze_hash']=None;bad['freeze_hash']=digest(bad)
                        with self.subTest(section=section,missing=field),self.assertRaises(ValueError):
                            validate_frozen_run(bad['config'],bad,protocol['provenance'])

    def test_expected_row_seed_words_reject_boolean_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol=protocol_fixture(Path(tmp))
            for field in ('run_id','suite_id','schema_version'):
                bad=copy.deepcopy(protocol);bad['expected_row_keys'][0][field]=bool(bad['expected_row_keys'][0][field])
                bad['freeze_hash']=None;bad['freeze_hash']=digest(bad)
                with self.subTest(field=field),self.assertRaises(ValueError):validate_frozen_run(bad['config'],bad,bad['provenance'])

    def test_freeze_rejects_pilot_policy_changed_after_calibration(self):
        from rilo.artifacts import load_checkpoint
        for policy in ('h','sd_precision_criterion'):
            with self.subTest(policy=policy),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);protocol=protocol_fixture(root);binding=protocol['pilot'];path=Path(binding['artifact'])
                state,_=load_checkpoint(path,binding['provenance'])
                if policy=='h':state['pilot']['h']=.2
                else:state['pilot']['sd_precision_criterion']['relative_half_width']=1.
                draft=copy.deepcopy(protocol);draft.update(state='draft',freeze_hash=None)
                draft[policy]=copy.deepcopy(state['pilot'][policy])
                save_checkpoint(path,state,{});draft['pilot']['sha256']=file_hash(path)
                stage_evidence(path,binding['provenance'],'pilot')
                with self.assertRaises(ValueError):freeze_protocol(draft,root/'retrospective.json')

    def test_seal_rejects_changed_retained_resource_sidecars(self):
        from rilo.artifacts import load_checkpoint
        for stage in ('selection','pilot'):
            with self.subTest(stage=stage),tempfile.TemporaryDirectory() as tmp:
                protocol=protocol_fixture(Path(tmp));binding=protocol[stage];root=Path(binding['artifact']).parent
                path=root/f'{stage}-cost.json';state,arrays=load_checkpoint(path,binding['provenance'])
                state[f'{stage}_cost']['elapsed_ns']=987654321
                save_checkpoint(path,state,arrays)
                with patch('rilo.generators.child_rng',side_effect=AssertionError('protected draw')),self.assertRaises(ValueError):
                    validate_frozen_run(protocol['config'],protocol,protocol['provenance'])

    def test_freeze_requires_explicit_completed_selection_and_pilot_admission(self):
        for stage in ('selection','pilot'):
            with self.subTest(stage=stage),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);protocol=protocol_fixture(root)
                receipt=Path(protocol[stage]['artifact']).parent/f'{stage}-admission.json'
                if receipt.exists():receipt.unlink()
                draft=copy.deepcopy(protocol);draft.update(state='draft',freeze_hash=None)
                with patch('rilo.generators.child_rng',side_effect=AssertionError('protected draw')),self.assertRaises(ValueError):
                    freeze_protocol(draft,root/'incomplete-admission.json')

    def test_elapsed_cost_cannot_claim_feasible_without_completed_admission(self):
        for stage in ('selection','pilot'):
            with self.subTest(stage=stage),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);protocol=protocol_fixture(root);binding=protocol[stage]
                stage_evidence(Path(binding['artifact']),binding['provenance'],stage,elapsed_ns=10**18)
                draft=copy.deepcopy(protocol);draft.update(state='draft',freeze_hash=None)
                with self.assertRaises(ValueError):freeze_protocol(draft,root/'impossible-time.json')

    def test_completed_admission_and_failure_bytes_are_frozen(self):
        from rilo.artifacts import load_checkpoint
        for stage in ('selection','pilot'):
            for sidecar in ('admission','failure'):
                with self.subTest(stage=stage,sidecar=sidecar),tempfile.TemporaryDirectory() as tmp:
                    protocol=protocol_fixture(Path(tmp),limited=True);binding=protocol[stage];root=Path(binding['artifact']).parent
                    receipt=root/f'{stage}-admission.json';state,arrays=load_checkpoint(receipt,binding['provenance'])
                    if sidecar=='admission':
                        state['completed_admission']['accounted_experiment_ns']+=1000
                        save_checkpoint(receipt,state,arrays)
                    else:
                        gate=copy.deepcopy(state['completed_admission']['resource_gate'])
                        gate.update(status='resource_blocked',failure_code='RESOURCE_BLOCKED',failure_reason='synthetic retained peak',
                                    whole_run_peak_rss_bytes=2_000_000,memory_budget_satisfied=False)
                        failure=dict(resource_gate=gate,runtime_budget_satisfied=True,accounted_experiment_ns=100,boundary='synthetic completed failure')
                        save_checkpoint(root/'resource-failure.json',dict(schema_version=1,provenance=binding['provenance'],resource_failure=failure),{})
                    with patch('rilo.generators.child_rng',side_effect=AssertionError('protected draw')),self.assertRaises(ValueError):
                        validate_frozen_run(protocol['config'],protocol,protocol['provenance'])

    def test_completed_admission_independently_checks_upstream_resource_outcome(self):
        from rilo.analysis import stage_resource_binding
        from rilo.artifacts import load_checkpoint
        for stage in ('selection','pilot'):
            for issue in ('runtime','omitted_cost','memory','storage','budget'):
                with self.subTest(stage=stage,issue=issue),tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp);protocol=protocol_fixture(root);binding=protocol[stage];directory=Path(binding['artifact']).parent
                    cost_path=directory/f'{stage}-cost.json';cost_state,_=load_checkpoint(cost_path,binding['provenance'])
                    receipt_path=directory/f'{stage}-admission.json';state,_=load_checkpoint(receipt_path,binding['provenance'])
                    outcome=state['completed_admission']
                    if issue in ('runtime','omitted_cost'):
                        cost_state[f'{stage}_cost']['elapsed_ns']=10**18
                        save_checkpoint(cost_path,cost_state,{})
                        outcome['cost_hash']=file_hash(cost_path)
                        if issue=='runtime':outcome['accounted_experiment_ns']=10**18
                    elif issue=='memory':outcome['resource_gate']['whole_run_peak_rss_bytes']=2_000_000
                    elif issue=='storage':outcome['resource_gate']['storage_used_bytes']=outcome['config']['resources']['storage_budget_bytes']+1
                    else:outcome['config']['resources']['runtime_budget_seconds']=1e20
                    save_checkpoint(receipt_path,state,{})
                    draft=copy.deepcopy(protocol);draft.update(state='draft',freeze_hash=None)
                    # Refresh outer hashes: rejection must come from semantic consistency.
                    draft['resource_evidence'][stage]=stage_resource_binding(binding,stage)
                    with patch('rilo.generators.child_rng',side_effect=AssertionError('protected draw')),self.assertRaises(ValueError):
                        freeze_protocol(draft,root/'inconsistent-resource.json')


    def test_new_field_protocol_dispatch_stays_closed_before_legacy_readers(self):
        from rilo.analysis import _validate_protocol
        from rilo.study import prospective_settings
        from rilo.configuration import validate_config
        settings=prospective_settings()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);protocol=protocol_fixture(root)
            old=copy.deepcopy(protocol)
            protocol.update(schema_version=2,execution_policy=settings['execution_policy'],state='draft',freeze_hash=None)
            protocol['config'].update(schema_version=2,execution_policy=settings['execution_policy'],resources=settings['resources'])
            protocol['bootstrap']['budget']=settings['bootstrap_budget']
            validate_config(protocol['config'])
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
                 patch('rilo.generators.child_rng',side_effect=AssertionError('RNG')):
                with self.assertRaisesRegex(ValueError,'results.first.*closed|integration'):_validate_protocol(protocol,sealed=False)
                # A schema-only wrapper cannot promote capped configuration/evidence.
                bad=copy.deepcopy(old);bad.update(schema_version=2,execution_policy=settings['execution_policy'])
                bad['freeze_hash']=None;bad['freeze_hash']=digest(bad)
                with self.assertRaises(ValueError):_validate_protocol(bad,sealed=True)

    def test_legacy_protocol_rejects_a_results_first_bootstrap_budget(self):
        from rilo.analysis import _validate_protocol
        from rilo.study import prospective_settings
        with tempfile.TemporaryDirectory() as tmp:
            protocol=protocol_fixture(Path(tmp))
            protocol['bootstrap']['budget']=prospective_settings()['bootstrap_budget']
            protocol['freeze_hash']=None;protocol['freeze_hash']=digest(protocol)
            with self.assertRaises(ValueError):_validate_protocol(protocol,sealed=True)

    def test_protocol_config_and_bootstrap_versions_reject_before_legacy_readers(self):
        from rilo.analysis import _validate_protocol
        from rilo.study import prospective_settings
        settings=prospective_settings()
        with tempfile.TemporaryDirectory() as tmp:
            old=protocol_fixture(Path(tmp));new_config=copy.deepcopy(old['config'])
            new_config.update(schema_version=2,execution_policy=settings['execution_policy'],resources=settings['resources'])
            cases=[]
            legacy_new_config=copy.deepcopy(old);legacy_new_config['config']=new_config
            cases.append(('protocol1_config2',legacy_new_config))
            new_old_config=copy.deepcopy(old);new_old_config.update(schema_version=2,execution_policy=settings['execution_policy'])
            new_old_config['bootstrap']['budget']=settings['bootstrap_budget']
            cases.append(('protocol2_config1',new_old_config))
            legacy_new_budget=copy.deepcopy(old);legacy_new_budget['bootstrap']['budget']=settings['bootstrap_budget']
            cases.append(('protocol1_new_budget',legacy_new_budget))
            new_old_budget=copy.deepcopy(old);new_old_budget.update(schema_version=2,execution_policy=settings['execution_policy'])
            new_old_budget['config']=new_config
            cases.append(('protocol2_old_budget',new_old_budget))
            for name,protocol in cases:
                protocol['provenance']['configuration_hash']=digest(protocol['config'])
                protocol['freeze_hash']=None;protocol['freeze_hash']=digest(protocol)
                with self.subTest(name=name), \
                     patch('rilo.analysis.selection_binding',side_effect=AssertionError('legacy selection reader')), \
                     patch('rilo.analysis._bound_stage',side_effect=AssertionError('legacy stage/resource reader')), \
                     patch('rilo.analysis._bound_artifact',side_effect=AssertionError('legacy artifact reader')), \
                     patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
                     patch('rilo.analysis.child_rng',side_effect=AssertionError('RNG')),self.assertRaises(ValueError):
                    _validate_protocol(protocol,sealed=True)
