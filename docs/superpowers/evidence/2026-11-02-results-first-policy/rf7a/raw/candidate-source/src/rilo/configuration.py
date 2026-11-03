"""Strict version-one exploratory runtime configuration, before any data draw."""
import copy
import json
import math
from pathlib import Path

from .circuits import JsonObject
from .generators import main_strata, population_manifest, _seed_word
from .rules import MethodConfig
from .execution_policy import policy_for_config, field_resources, field_bootstrap_budget, require_execution_supported

CONTEXT_METHODS = ('dense_flow', 'one_metric_factor', 'one_metric_gram')
BOUNDARIES = 'validated_local_or_context_kernel; snapshot_and_diagnostics_separate_v1'
POLICY = {'name': 'condition_dimension_roundoff_v1', 'multiplier': 128., 'maximum_bound': 1e-6}
COMMON = {'schema_version','phase','run_id','replication_id','suite_ids','method_configs',
          'population','numerics','timing','resources','artifact_root','execution_scope','registry_path'}


def strict_object(pairs):
    result = {}
    for key,value in pairs:
        if key in result: raise ValueError(f'duplicate JSON field {key}')
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(), object_pairs_hook=strict_object,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f'nonfinite JSON {value}')))


def fields(value, expected, name):
    if not isinstance(value,dict) or set(value) != set(expected):
        raise ValueError(f'{name} requires exactly {sorted(expected)}')


def positive(value, name, *, integer=False, zero=False):
    numeric=not isinstance(value,bool) and isinstance(value,int if integer else (int,float))
    try:
        finite=numeric and math.isfinite(value)
    except OverflowError:
        finite=False
    if not finite or value < 0 or (not zero and value == 0):
        raise ValueError(f'{name} must be a finite {"nonnegative" if zero else "positive"} number within float64 range')


def method_config(value):
    if isinstance(value,dict) and value.get('family') == 'context':
        fields(value, {'schema_version','method_id','family','weights','normalized'}, 'context method')
        if type(value['schema_version']) is not int or value['schema_version'] != 1 or value['method_id'] not in CONTEXT_METHODS or value['weights'] is not None or value['normalized'] is not False:
            raise ValueError('invalid contextual method configuration')
        return None
    return MethodConfig.from_json(value)


def validate_config(config, *, expected_phase=None, allow_draft=False):
    if isinstance(config,dict) and 'kind' in config:
        if config['kind'] not in ('trajectory_config_v1','trajectory_config_v2'):raise ValueError('unknown explicit configuration kind')
        if expected_phase not in (None,'trajectories'):raise ValueError('trajectory config requires trajectories phase')
        from .trajectory_config import validate_trajectory_config
        return validate_trajectory_config(config,allow_draft=allow_draft)
    phase=config.get('phase') if isinstance(config,dict) else None
    additions={'selection'} if phase=='development' else {'pilot'} if phase=='pilot' else {'stress'} if phase=='stress' else set()
    policy_for_config(config)
    new=config['schema_version']==2
    if type(allow_draft) is not bool:raise ValueError('allow_draft must be boolean')
    fields(config, COMMON | additions | ({'execution_policy'} if new else set()), 'configuration')
    # A JSON round trip owns nested inputs and rejects nonfinite values anywhere.
    config = json.loads(json.dumps(config,allow_nan=False))
    if type(config['schema_version']) is not int or config['schema_version'] not in (1,2): raise ValueError('unsupported schema_version')
    if config['phase'] not in ('development','pilot','confirmatory','stress','trajectories'): raise ValueError('unknown phase')
    if expected_phase is not None and config['phase'] != expected_phase: raise ValueError('config phase differs from command phase')
    if config['execution_scope'] not in ('exploratory','production'): raise ValueError('unknown execution scope')
    for key in ('run_id','replication_id'):
        if new and allow_draft and config[key] is None:continue
        _seed_word(config[key],key)
    unallocated_confirmation=new and allow_draft and phase=='confirmatory'
    suites=config['suite_ids']
    if not (unallocated_confirmation and suites is None):
        if not isinstance(suites,list) or not suites or any(_seed_word(s,'suite_id') != s for s in suites) or len(set(suites)) != len(suites): raise ValueError('suite_ids must be unique and nonempty')
    methods=config['method_configs']
    if unallocated_confirmation and methods is None:methods=[]
    elif not isinstance(methods,list) or not methods: raise ValueError('method_configs must be nonempty')
    for m in methods: method_config(m)
    if len({m['method_id'] for m in methods}) != len(methods): raise ValueError('method IDs must be unique')
    for key in ('artifact_root','registry_path'):
        if not isinstance(config[key],str) or not config[key].strip(): raise ValueError(f'{key} must name a path')
    p=config['population']; manifest=population_manifest()
    base={'name','independent_unit','manifest','stratum_weights','mass_map','mass_weights','data_repetitions','dimension_map','regime_map','gradient_family_map','namespace_map','stream_map','condition_map'}
    if isinstance(p,dict) and p.get('name') == 'tiny_main_subset_v1': base |= {'stratum_ids'}
    fields(p,base,'population')
    stress_reference=phase=='stress' and p['name']=='stress_v1'
    if (p['name'] not in ('main_v1','tiny_main_subset_v1') and not stress_reference) or p['independent_unit'] != 'suite_id': raise ValueError('unknown population')
    if config['execution_scope']=='production' and p['name']!='main_v1' and not stress_reference:
        raise ValueError('production requires the full main population; tiny subsets are exploratory fixtures')
    if p['manifest'] != 'data/manifests/main_population.json': raise ValueError('unexpected population manifest')
    for key in ('mass_map','mass_weights','dimension_map','regime_map','gradient_family_map','namespace_map','stream_map','condition_map'):
        if json.dumps(p[key],sort_keys=True) != json.dumps(manifest[key],sort_keys=True): raise ValueError(f'frozen population {key} changed')
    positive(p['data_repetitions'],'data_repetitions',integer=True)
    if p['data_repetitions'] != 1: raise ValueError('version-one population has one data repetition')
    ids=p.get('stratum_ids',list(range(270)))
    if not isinstance(ids,list) or not ids or any(type(i) is not int or i not in range(270) for i in ids) or len(set(ids)) != len(ids): raise ValueError('stratum_ids must be unique frozen indices')
    weights=p['stratum_weights']
    if not isinstance(weights,list): raise ValueError('stratum_weights must be a numeric array')
    for weight in weights: positive(weight,'stratum weight')
    if weights != [1/len(ids)]*len(ids): raise ValueError('population requires frozen equal stratum weights')
    n=config['numerics']; fields(n, {'backend','dtype','fixture_rtol','fixture_atol','condition_aware_error_policy'},'numerics')
    if n['backend'] != 'cpu' or n['dtype'] != 'float64': raise ValueError('only CPU float64 is admitted')
    if n['fixture_rtol'] != 1e-11 or n['fixture_atol'] != 1e-13: raise ValueError('fixture tolerances are fixed')
    if n['condition_aware_error_policy'] != POLICY: raise ValueError('unknown/unresolved condition-aware policy')
    t=config['timing']; fields(t,{'warmup','repeats','order_namespace','stream_id','measurement_boundaries','rss_dimensions'},'timing')
    positive(t['warmup'],'warmup',integer=True); positive(t['repeats'],'repeats',integer=True)
    if t['order_namespace'] != 'timing_order' or t['measurement_boundaries'] != BOUNDARIES: raise ValueError('unknown timing policy')
    _seed_word(t['stream_id'],'timing stream')
    dims=t['rss_dimensions']; required={main_strata()[i]['n'] for i in ids}
    if not isinstance(dims,list) or any(type(d) is not int or d not in (2,8,32) for d in dims) or len(set(dims)) != len(dims) or not required <= set(dims): raise ValueError('RSS ladder must cover all population dimensions')
    r=config['resources']
    if new:
        # Reuse the strict fixed-value walker, including numeric/bool distinctions.
        from .trajectory_config import _closed
        _closed(r,field_resources(),'resources')
    else:
        fields(r,{'memory_budget_bytes','storage_budget_bytes','runtime_budget_seconds','admission_policy'},'resources')
        for key in ('memory_budget_bytes','storage_budget_bytes'): positive(r[key],key,integer=True)
        positive(r['runtime_budget_seconds'],'runtime_budget_seconds')
        if r['admission_policy'] != 'measured_representative_peak_with_conservative_allowance_v1': raise ValueError('unknown resource admission policy')
    if phase=='development':
        selection=config['selection']
        if new:
            fields(selection,{'tau_tune','resolution_justification','completion_policy'},'selection')
            if type(selection['tau_tune']) not in (int,float) or selection['tau_tune']!=1e-6:
                raise ValueError('results-first tuning tolerance is frozen')
            if selection['completion_policy']!='two_consecutive_refinements_v1':raise ValueError('unknown tuning completion policy')
        else:
            fields(selection,{'tau_tune','resolution_justification','max_q','max_evaluations','max_wall_seconds'},'selection')
            for key in ('tau_tune','max_wall_seconds'): positive(selection[key],key)
            for key in ('max_q','max_evaluations'): positive(selection[key],key,integer=True)
            if selection['max_q']<8 or selection['max_evaluations']<8: raise ValueError('selection must admit q=8 and all eight fixed scores')
        if not isinstance(selection['resolution_justification'],str) or not selection['resolution_justification'].strip():
            raise ValueError('selection resolution justification is required')
    if phase=='pilot':
        from .analysis import (validate_sd_criterion,validate_bootstrap_budget,selection_binding)
        pilot=config['pilot']
        fields(pilot,{'h','sd_precision_criterion','bootstrap_calibration_budget','resource_forecast','selection'},'pilot')
        positive(pilot['h'],'pilot h')
        validate_sd_criterion(pilot['sd_precision_criterion'])
        if new:
            _closed(pilot['bootstrap_calibration_budget'],field_bootstrap_budget(),'bootstrap budget')
        else:
            if isinstance(pilot['bootstrap_calibration_budget'],dict) and 'completion_policy' in pilot['bootstrap_calibration_budget']:
                raise ValueError('legacy pilot requires the original capped bootstrap shape')
            validate_bootstrap_budget(pilot['bootstrap_calibration_budget'])
        criterion=pilot['sd_precision_criterion']
        if len(config['suite_ids'])!=criterion['max_suites']:raise ValueError('pilot suite IDs must cover prospective maximum')
        forecast=pilot['resource_forecast'];fields(forecast,{'h_values','confirmation_resources'},'pilot resource forecast')
        if not isinstance(forecast['h_values'],list) or not forecast['h_values']:raise ValueError('precision targets required')
        for target in forecast['h_values']:positive(target,'precision target')
        resources=forecast['confirmation_resources'];fields(resources,set(r),'confirmation resource budget')
        if new:
            _closed(resources,field_resources(),'resources')
        else:
            for name in ('memory_budget_bytes','storage_budget_bytes'):positive(resources[name],name,integer=True)
            positive(resources['runtime_budget_seconds'],'confirmation runtime')
            if resources['admission_policy']!=r['admission_policy']:raise ValueError('confirmation admission policy')
        if new:require_execution_supported(config)
        selection_binding(pilot['selection'],config['method_configs'])
    if phase=='stress':
        from .robustness import validate_stress
        validate_stress(config['stress'])
        if any(m['family'] not in ('gd','left','right','symmetric','mixed') for m in methods):raise ValueError('stress independent oracle requires calibrated blend methods')
    return config


def load_config(path: Path, *, expected_phase: str | None = None, allow_draft=False) -> JsonObject:
    return validate_config(read_json(path),expected_phase=expected_phase,allow_draft=allow_draft)


def strata(config):
    all_strata=main_strata()
    return tuple(copy.deepcopy(all_strata[i]) for i in config['population'].get('stratum_ids',range(270)))
