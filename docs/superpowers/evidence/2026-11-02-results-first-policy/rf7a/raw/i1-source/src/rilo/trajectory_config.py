"""Strict prospective paired-training configuration, validated before draws.

Templates have unallocated registry IDs, rates and protected sample sizes. Draft
validation is for planning only. Fixture identity survives a scope-flag change.
Every nested object is closed; the report documents the JSON key contract.
"""
import copy
import json
from pathlib import Path
import re

from .circuits import JsonObject
from .configuration import read_json
from .execution_policy import results_first_policy, policy_for_config, memory_policy, storage_policy
from .generators import _seed_word
from .trajectory_tasks import STAGES, trajectory_seed_manifest

LOCAL_IDS = tuple(f'{family}_{suffix}' for suffix in ('raw','normalized')
                  for family in ('gd','left','right','symmetric'))
ALL_METHOD_IDS = LOCAL_IDS + ('dense_flow','one_metric_factor','anchor','collapse',
                             'trace_exponential','dense_gd','dense_adam','dense_lbfgs',
                             'least_squares_qr','least_squares_svd')
PRIMARY_METHOD_IDS = ('right_raw','gd_raw')
SUITE_STARTS = {'development':6000000, 'pilot':7000000,
                'confirmatory':8000000, 'frontier':9000000}


def _method(method_id):
    value = dict(schema_version=1, method_id=method_id)
    if method_id in LOCAL_IDS:
        family, suffix = method_id.split('_')
        value.update(family=family, normalized=suffix=='normalized', weights=None,
                     rate=None, rate_scale='inverse_Lx')
    elif method_id in ('least_squares_qr','least_squares_svd'):
        value.update(family='direct', driver='gelsy' if method_id.endswith('qr') else 'gelsd',
                     cond=1e-12)
    elif method_id == 'dense_lbfgs':
        value.update(family='native_lbfgs', history_size=10, initial_inverse_scale=1.,
                     subsequent_inverse_scale='sTy_over_yTy', wolfe_c1=1e-4, wolfe_c2=.9,
                     max_search_iterations=20, alpha_max=64., ftol=None,
                     curvature_threshold=1e-12, curvature_policy='skip_and_record',
                     fallback=None, checkpoint_policy='completed_outer_transactions')
    elif method_id == 'dense_adam':
        value.update(family='native_adam', rate=None, rate_scale='absolute', beta1=.9,
                     beta2=.999, epsilon=1e-8, bias_correction=True,
                     weight_decay=0., amsgrad=False, backtracking=False)
    else:
        value.update(family='dense' if method_id=='dense_gd' else 'context',
                     rate=None, rate_scale='inverse_Lx')
        if method_id == 'collapse':
            value['mode'] = 'discard_extra_factors'
    return value


def _legacy_default_config(root: Path, stage: str) -> JsonObject:
    """Full prospective production template; does not allocate IDs or draw."""
    if not isinstance(stage,str) or stage not in STAGES:
        raise ValueError('unknown trajectory stage')
    root = Path(root)
    count = {'development':2, 'pilot':28, 'confirmatory':0, 'frontier':4}[stage]
    method_ids = PRIMARY_METHOD_IDS if stage in ('pilot','confirmatory') else ALL_METHOD_IDS
    return dict(
        schema_version=1, kind='trajectory_config_v1', phase='trajectories', stage=stage,
        row_schema='trajectory_v1', run_id=None, replication_id=None,
        suite_ids=list(range(SUITE_STARTS[stage],SUITE_STARTS[stage]+count)),
        method_configs=[_method(m) for m in method_ids],
        population=dict(name='trajectory_population_v1', manifest='data/manifests/trajectory_population.json',
                        fixture_id=None, independent_unit='suite_id', data_repetitions=1,
                        batch_size_multiplier=4, weighting='equal_strata'),
        seed_maps=trajectory_seed_manifest(), stratum_ids=list(range(32)),
        aliases={'selected_blend':'right_raw'},
        initial=dict(factor_count=2, factors='identity', masses=[.5,.5], dense_product='identity'),
        batch_policy=dict(mode='fixed_full_batch', column_order='fixed', reserved_order_stream=1),
        rewrites=dict(milestones=[4,16,48], conditions=[2.,10.,2.], factor='rightmost',
                      split='B=S;C=solve(S,A)', mass_policy='halve_parent', stream_id=2,
                      orientation='SO(n)', spectrum='logspace_geometric_mean_one',
                      shared_across_methods=True, dense_policy='sham_preserve_W_and_state',
                      boundary='accepted_outer_boundary_after_gradient_milestone',
                      old_gradient_policy='reuse_next_ordinary_gradient', event_once=True),
        horizon=dict(gradient_evaluations=128, native_gradient_hard_cap=128,
                     accepted_model_policy='last_accepted_at_or_before_budget',
                     checkpoint_interval=32, curve_chunk_points=64),
        numerics=dict(backend='cpu', dtype='float64', fixture_rtol=1e-11, fixture_atol=1e-13,
                      armijo=dict(c1=1e-4, contraction=.5, max_trials=24, eta_min_multiplier=2.**-40,
                                  eta_scale='inverse_Lx', loss_tolerance_eps_multiplier=32.),
                      convergence=dict(relative_gradient_tolerance=1e-10,
                                       scale='max(1,initial_gradient_norm)',
                                       trace_nonzero_gradient_status='control_stall'),
                      factor_endpoint=dict(sigma_min=1e-10, relative_sigma_min=1e-7,
                                           record_determinant_signs=True, record_additive_sign_jumps=True),
                      context_solve=dict(max_condition_times_eps=1e-8, max_backward_residual=1e-11,
                                         check_solved_prefixes_suffixes=True),
                      rewrite=dict(max_scaled_product_error=1e-8, backward_multiplier=64.,
                                   backward_bound='64*eps*n*(depth+2)*(1+cond(S))',
                                   backward_denominator='norm(P)*(norm(A)+norm(B)*norm(C))*norm(Q)',
                                   local_denominator='norm(A)+norm(B)*norm(C)',
                                   zero_policy='zero_over_zero_is_zero;nonzero_over_zero_is_failure'),
                      eta_controls=dict(exponents=list(range(-4,-15,-1)), effective_time_divisors=[1,2,4]),
                      invalid_trial_policy='reject_without_state_mutation',
                      native_dense_domain='finite_unrestricted_matrices'),
        tuning=dict(suite_count=2, objective='training_loss_auc', arms='both_equally',
                    normalization='max(L(I),0.01*norm(Y)**2/(2*b),1e-12)',
                    initial_exponents=[-8,-6,-4,-2,0,2,4], expansion_step=2,
                    exponent_bounds=[-16,8], refinement_rounds=2, max_settings_per_profile=15,
                    max_seconds_per_profile=180., adam_beta1=[0.,.9], adam_beta2=[.99,.999],
                    tie_tolerance=1e-6,
                    tie_break=['fewer_failed_runs','fewer_loss_plus_gradient_evaluations',
                               'fewer_rejected_trials','lower_rate','lexicographic_moments'],
                    unresolved_boundary_policy='record_unresolved_and_block_unqualified_comparison',
                    retune_after_development=False),
        statistics=dict(confidence=.95, independent_unit='suite_id', primary='A_right_R-A_gd_raw_R',
                        auc_normalization='target_signal', auc_budgets='1_through_H',
                        h=.02, materiality=.01, min_n=8, max_n=32, fixed_n=None,
                        primary_interval='paired_student_t', sensitivity='whole_suite_percentile_bootstrap',
                        secondary_endpoints=['final_risk','AUC_difference_in_differences'],
                        required_primary_methods=['right_raw','gd_raw'],
                        pilot=dict(initial_suites=14,max_suites=28,expansion_reason='SD_precision_only',
                                   sd_confidence=.95,relative_sd_half_width=.4,bootstrap_resamples=2000),
                        bootstrap=dict(resamples_per_batch=2000,min_batches=4,max_batches=20,
                                       max_resamples=40000,max_seconds=120.,memory_bytes=64*2**20,
                                       endpoint_mc_h_fraction=.1),
                        targets=dict(risk_signal_fractions=[1e-2,1e-4],train_fractions=[1e-2,1e-4],
                                     train_floor_multiplier=1e-12,
                                     train_formula='L_LS+max(1e-12*max(1,L(I)),fraction*max(0,L(I)-L_LS))',
                                     censor_nonattainment=True),
                        failure_policy='complete_planned_denominator;primary_failure_blocks_inference',
                        positive_policy='both_primary_upper_bounds_below_zero;resolved_precision;complete_rows',
                        replication_policy='independent_seeds_same_N_settings;all_eligible_agree'),
        timing=dict(order_namespace='timing_order',stream_id=20,workers=1,clock='perf_counter_ns',
                    cost_windows=['data','gradient','objective_trial','context','rewrite','io','evaluator','report']),
        resources=dict(memory_budget_bytes=4*2**30,storage_budget_bytes=8*2**30,
                       runtime_budget_seconds=14400.,physical_memory_fraction=.5,available_memory_fraction=.7,
                       reserve_suite_cost_multiplier=1.5,reserve_equal_n_replication=True,
                       report_budget_seconds=600.,audit_budget_seconds=600.,
                       profiling=dict(enabled=False,stage='development',suite_ids=[10000000]),
                       admission_policy='measured_peak_and_cost_reservations_v1',
                       accounting='cumulative_nonoverlapping_scientific_execution'),
        selection_binding=dict(receipt_path=None,receipt_sha256=None,selected_rates_hash=None),
        protocol_path=str(root/'protocol'/'trajectories.json'),
        replication=dict(is_replication=False,parent_run_id=None,parent_replication_id=None,
                         parent_configuration_hash=None),
        registry_path=str(root/'data'/'manifests'/'registry.json'),
        artifact_root=str(root/'runs'/'trajectories'/stage),execution_scope='production')


def default_config(root: Path, stage: str, *, policy='results_first') -> JsonObject:
    """Unallocated prospective template, with explicit historical conformance."""
    if policy not in ('results_first','legacy_capped'):
        raise ValueError('unknown execution policy constructor')
    config=_legacy_default_config(root,stage)
    if policy=='legacy_capped':return config
    root=Path(root)
    config.update(schema_version=2,kind='trajectory_config_v2',execution_policy=results_first_policy(),
                  protocol_path=str(root/'protocol'/'results-first'/f'trajectories-{stage}.json'),
                  artifact_root=str(root/'runs'/'trajectories'/'results-first'/stage))
    tuning=config['tuning']
    for key in ('max_settings_per_profile','max_seconds_per_profile','unresolved_boundary_policy'):del tuning[key]
    tuning.update(completion_policy='complete_prespecified_grammar_v1',
                  boundary_policy='diagnostic_finite_domain_comparison_v1')
    stats=config['statistics'];del stats['max_n']
    stats['bootstrap']=dict(completion_policy='endpoint_mc_precision_v1',resamples_per_batch=2000,min_batches=4,
                           memory_bytes=67108864,endpoint_mc_h_fraction=.1)
    stats['pilot']=dict(initial_suites=14,expansion_factor=2,suite_range=[7000000,8000000],
                       expansion_reason='SD_precision_only',sd_confidence=.95,relative_sd_half_width=.4,
                       bootstrap_resamples=2000)
    # The immutable base config declares the initial prefix; later SD-only
    # extension receipts authorize further prefixes without changing this hash.
    if stage=='pilot':config['suite_ids']=list(range(7000000,7000014))
    config['resources']=dict(memory_policy=memory_policy(),storage_policy=storage_policy(),
        reserve_suite_cost_multiplier=1.5,reserve_equal_n_replication=True,
        profiling=config['resources']['profiling'],admission_policy='measured_resources_results_first_v1',
        accounting='cumulative_nonoverlapping_scientific_execution')
    return config


# Values with runtime allocation or a deliberately bounded fixture miniature.
VARIABLE_PATHS = {'run_id','replication_id','suite_ids','stratum_ids','execution_scope',
                  'population.name','population.fixture_id',
                  'horizon.gradient_evaluations','horizon.native_gradient_hard_cap',
                  'rewrites.milestones','statistics.fixed_n',
                  'statistics.pilot.initial_suites','statistics.pilot.max_suites','statistics.pilot.suite_range',
                  'statistics.pilot.bootstrap_resamples',
                  'statistics.bootstrap.resamples_per_batch','statistics.bootstrap.min_batches',
                  'statistics.bootstrap.max_batches','statistics.bootstrap.max_resamples',
                  'selection_binding.receipt_path','selection_binding.receipt_sha256',
                  'selection_binding.selected_rates_hash','replication.is_replication',
                  'replication.parent_run_id','replication.parent_replication_id',
                  'replication.parent_configuration_hash','protocol_path','registry_path','artifact_root',
                  'resources.profiling.enabled',
                  'method_configs.*.rate','method_configs.*.beta1','method_configs.*.beta2'}


def _closed(value, template, path=''):
    if path in VARIABLE_PATHS:
        return
    if isinstance(template,dict):
        if not isinstance(value,dict) or set(value) != set(template):
            raise ValueError(f'{path or "configuration"} requires exactly {sorted(template)}')
        for key, expected in template.items():
            _closed(value[key],expected,f'{path}.{key}' if path else key)
    elif isinstance(template,list):
        if not isinstance(value,list) or len(value) != len(template):
            raise ValueError(f'{path} has wrong length')
        for actual, expected in zip(value,template):
            _closed(actual,expected,f'{path}.*')
    elif type(value) is not type(template) or value != template:
        # JSON numeric equality permits integral literals for a fixed float, but
        # never bools for numbers or nonintegral values for integer settings.
        if not (type(template) is float and type(value) in (int,float) and value == template):
            raise ValueError(f'{path} differs from the frozen setting')


def _integer(value, name, minimum=1):
    if type(value) is not int or value < minimum:
        raise ValueError(f'{name} must be an integer >= {minimum}')


def _ids(value, name, *, maximum=None):
    if not isinstance(value,list) or not value:
        raise ValueError(f'{name} must be a nonempty array')
    for item in value:
        _seed_word(item,name)
        if maximum is not None and item >= maximum:
            raise ValueError(f'{name} index outside frozen population')
    if len(value) != len(set(value)):
        raise ValueError(f'{name} must be unique')


def _hash(value, name, optional=False):
    if optional and value is None:
        return
    if not isinstance(value,str) or re.fullmatch('[0-9a-f]{64}',value) is None:
        raise ValueError(f'{name} must be a lowercase SHA256')


def _path(value, name, optional=False):
    if optional and value is None:
        return
    if not isinstance(value,str) or not value.strip():
        raise ValueError(f'{name} must name a path')


def validate_trajectory_config(config: JsonObject, *, expected_stage=None,
                               allow_draft: bool = False) -> JsonObject:
    """Validate a closed config and return owned finite JSON; never allocate/draw."""
    if not isinstance(config,dict) or not isinstance(config.get('stage'),str) or config['stage'] not in STAGES:
        raise ValueError('unknown trajectory stage')
    if type(allow_draft) is not bool:
        raise ValueError('allow_draft must be boolean')
    try:
        owned = json.loads(json.dumps(config,allow_nan=False))
    except (ValueError,TypeError,OverflowError) as error:
        raise ValueError('configuration must be finite JSON') from error
    # Reject tuples/nonstring keys and other Python-only values as well.
    def json_only(value):
        if type(value) is dict:
            if any(type(k) is not str for k in value): raise ValueError('JSON keys must be strings')
            for item in value.values(): json_only(item)
        elif type(value) is list:
            for item in value: json_only(item)
        elif value is not None and type(value) not in (str,int,float,bool):
            raise ValueError('configuration must contain only JSON types')
    json_only(config)
    config = owned; stage = config['stage']
    policy_for_config(config)
    new=config['schema_version']==2
    template = default_config(Path('.'),stage,policy='results_first' if new else 'legacy_capped')
    _closed(config,template)
    if expected_stage is not None and stage != expected_stage:
        raise ValueError('trajectory stage differs from command stage')
    fixture = config['execution_scope'] == 'fixture'
    if config['execution_scope'] not in ('production','fixture'):
        raise ValueError('unknown trajectory execution scope')
    profiling=config['resources']['profiling']['enabled']
    if type(profiling) is not bool or (profiling and ((fixture and not new) or stage != 'development')):
        raise ValueError('profiling is an explicit development calibration mode; legacy requires production')
    population = config['population']
    expected_name = 'trajectory_fixture_v1' if fixture else 'trajectory_population_v1'
    if population['name'] != expected_name or population['fixture_id'] != ('paired_fixture_v1' if fixture else None):
        raise ValueError('fixture population identity cannot be promoted by a scope flag')
    for key in ('run_id','replication_id'):
        if config[key] is None and allow_draft: continue
        _seed_word(config[key],key)
    _ids(config['stratum_ids'],'stratum_ids',maximum=32)
    if not fixture and config['stratum_ids'] != list(range(32)):
        raise ValueError('production requires all 32 ordered strata')
    suites=config['suite_ids']
    if not (allow_draft and suites == [] and stage=='confirmatory'):
        _ids(suites,'suite_ids')
    if fixture:
        if any(s >= 6000000 for s in suites):
            raise ValueError('fixture suites must stay outside reserved actual ranges')
    else:
        if profiling:
            expected_suites=config['resources']['profiling']['suite_ids']
        elif stage=='confirmatory':
            count = config['statistics']['fixed_n']
            if count is None and allow_draft: count=0
            elif type(count) is not int or not 8 <= count <= (1000000 if new else 32):
                raise ValueError('protected production fixed N exceeds confirmation namespace capacity' if new else
                                 'protected production requires fixed N in [8,32]')
            expected_suites=list(range(SUITE_STARTS[stage],SUITE_STARTS[stage]+count))
        else:
            count={'development':2,'pilot':14 if new else 28,'frontier':4}[stage]
            expected_suites=list(range(SUITE_STARTS[stage],SUITE_STARTS[stage]+count))
        if suites != expected_suites:
            raise ValueError('production suite IDs must use the prespecified reserved range')
    for method in config['method_configs']:
        if 'rate' in method:
            rate=method['rate']
            if rate is None and allow_draft: pass
            elif type(rate) not in (int,float) or rate <= 0:
                raise ValueError('runtime methods require positive selected rates')
        if method['method_id']=='dense_adam':
            if type(method['beta1']) not in (int,float) or method['beta1'] not in (0.,.9):
                raise ValueError('Adam beta1 outside fixed profile grid')
            if type(method['beta2']) not in (int,float) or method['beta2'] not in (.99,.999):
                raise ValueError('Adam beta2 outside fixed profile grid')
    h=config['horizon']; rewrites=config['rewrites']; stats=config['statistics']
    expected_h=8 if fixture else 128
    if h['gradient_evaluations'] != expected_h or type(h['gradient_evaluations']) is not int:
        raise ValueError('fixture horizon8 / production horizon128 required')
    if h['native_gradient_hard_cap'] != expected_h or type(h['native_gradient_hard_cap']) is not int:
        raise ValueError('native gradient cap must match fixed horizon')
    if rewrites['milestones'] != ([1,3,5] if fixture else [4,16,48]) or any(type(x) is not int for x in rewrites['milestones']):
        raise ValueError('incorrect fixed rewrite milestones')
    pilot=stats['pilot']; boot=stats['bootstrap']
    if new:
        if fixture:
            if (type(stats['fixed_n']) is not int or stats['fixed_n']!=2 or
                    type(pilot['initial_suites']) is not int or pilot['initial_suites']!=2 or len(suites)!=2):
                raise ValueError('fixture requires fixed N2 and initial pilot2')
            interval=pilot['suite_range']
            if (type(interval) is not list or len(interval)!=2 or
                    any(type(v) is not int for v in interval) or not 0<=interval[0]<interval[1]<=6000000 or
                    any(not interval[0]<=v<interval[1] for v in suites)):
                raise ValueError('fixture pilot suite range must contain its suites wholly below6000000')
            if stage=='pilot' and suites!=list(range(interval[0],interval[0]+pilot['initial_suites'])):
                raise ValueError('pilot initial suites must be the exact contiguous prefix')
            for value,name in ((pilot['bootstrap_resamples'],'pilot bootstrap'),(boot['resamples_per_batch'],'bootstrap batch')):
                _integer(value,name)
                if value>2000:raise ValueError('fixture bootstrap work unit exceeds production')
        else:
            if (pilot!=template['statistics']['pilot'] or
                    type(pilot['initial_suites']) is not int or type(pilot['bootstrap_resamples']) is not int or
                    any(type(v) is not int for v in pilot['suite_range'])):
                raise ValueError('production pilot settings are frozen')
            if boot!=template['statistics']['bootstrap'] or type(boot['resamples_per_batch']) is not int:
                raise ValueError('production bootstrap settings are frozen')
            if stage!='confirmatory' and stats['fixed_n'] is not None:
                raise ValueError('fixed N applies to protected confirmation only')
        # These paths were variable in historical fixtures; the new minimum is fixed.
        if type(boot['min_batches']) is not int or boot['min_batches']!=4:
            raise ValueError('results-first bootstrap requires four initial batches')
    else:
        if fixture:
            if (type(stats['fixed_n']) is not int or stats['fixed_n'] != 2
                    or type(pilot['initial_suites']) is not int or pilot['initial_suites'] != 2
                    or type(pilot['max_suites']) is not int or pilot['max_suites'] != 2):
                raise ValueError('fixture requires fixed N2 and pilot initial/max2')
            if len(suites) != 2:
                raise ValueError('fixture requires two suites')
            for name in ('bootstrap_resamples',): _integer(pilot[name],f'pilot.{name}',2)
            if pilot['bootstrap_resamples'] > 2000: raise ValueError('fixture SD budget exceeds production')
            for name in ('resamples_per_batch','min_batches','max_batches','max_resamples'):
                _integer(boot[name],f'bootstrap.{name}',2)
            if (boot['min_batches'] > boot['max_batches'] or boot['max_batches'] > 20
                    or boot['resamples_per_batch'] > 2000 or boot['max_resamples'] > 40000
                    or boot['resamples_per_batch']*boot['min_batches'] > boot['max_resamples']):
                raise ValueError('invalid bounded fixture bootstrap budget')
        else:
            for key in ('initial_suites','max_suites','bootstrap_resamples'):
                if type(pilot[key]) is not int or pilot[key] != template['statistics']['pilot'][key]:
                    raise ValueError('production pilot settings are frozen')
            if boot != template['statistics']['bootstrap'] or any(type(boot[k]) is not int for k in ('resamples_per_batch','min_batches','max_batches','max_resamples')):
                raise ValueError('production bootstrap settings are frozen')
            if stage != 'confirmatory' and stats['fixed_n'] is not None:
                raise ValueError('fixed N applies to protected confirmation only')
    for key in ('protocol_path','registry_path','artifact_root'):
        _path(config[key],key)
    binding=config['selection_binding']
    optional = allow_draft or stage=='development'
    _path(binding['receipt_path'],'selection receipt',optional)
    for key in ('receipt_sha256','selected_rates_hash'):
        _hash(binding[key],key,optional)
    if any(v is None for v in binding.values()) and any(v is not None for v in binding.values()):
        raise ValueError('selection binding is all allocated or all unallocated')
    replication=config['replication']
    if type(replication['is_replication']) is not bool:
        raise ValueError('replication marker must be boolean')
    if replication['is_replication']:
        if stage != 'confirmatory': raise ValueError('replication uses confirmatory stage/phase word3')
        for key in ('parent_run_id','parent_replication_id'): _seed_word(replication[key],key)
        _hash(replication['parent_configuration_hash'],'parent_configuration_hash')
        if config['replication_id'] is not None and config['replication_id'] == replication['parent_replication_id']:
            raise ValueError('replication requires a fresh replication ID')
    elif any(replication[k] is not None for k in ('parent_run_id','parent_replication_id','parent_configuration_hash')):
        raise ValueError('non-replication cannot carry parent identities')
    return config


def load_trajectory_config(path: Path, *, expected_stage=None, allow_draft=False) -> JsonObject:
    return validate_trajectory_config(read_json(path),expected_stage=expected_stage,allow_draft=allow_draft)
