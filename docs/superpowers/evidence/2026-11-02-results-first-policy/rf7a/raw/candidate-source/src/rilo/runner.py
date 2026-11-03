"""Validated exploratory measurements, immutable snapshots and exactly-once suites.

Production/protected phases remain closed until their protocol gates exist.
Local adapters cannot receive a CircuitSnapshot; contextual kernels are separate.
"""
from dataclasses import replace
import math
from pathlib import Path
import shutil
import resource
import sys
import subprocess
from time import perf_counter_ns

import numpy as np

from . import context
from .artifacts import (IntegrityError, RowKey, SuiteKey, SuiteStore, load_checkpoint,
                        save_checkpoint, _read)
from .circuits import Circuit, snapshot, represented_velocity, JsonObject
from .configuration import (load_config, validate_config, strata, method_config)
from .generators import Case, child_rng, generate_case
from .metrics import Measurement, aggregate_suite, measure, ROW_KEY_FIELDS
from .profiling import collect_profiles
from .provenance import build_provenance, write_evidence, file_hash
from .rules import direction, rule_metadata
from .tuning import select_local_rules, content_hash, fixed_methods
from .case_failures import numerical_setup_error, case_failure, failure_rows, validate_failure_rows
from .execution_policy import policy_for_config, validate_execution_policy


class GateError(RuntimeError):
    """A scientific numerical/resource gate remains unresolved (CLI exit 4)."""


def local_directions(factors, local_grads, config):
    """Strict factor-local API: factors, corresponding old gradients, fixed config."""
    if len(factors)!=len(local_grads): raise ValueError('one local gradient per factor')
    return [direction(A,G,config) for A,G in zip(factors,local_grads)]


def _tuple(key):
    return tuple(getattr(key,name) for name in ROW_KEY_FIELDS)


def _key(config,suite_id):
    if suite_id not in config['suite_ids']: raise ValueError('suite_id not prospectively configured')
    return SuiteKey(config['run_id'],config['replication_id'],config['phase'],suite_id)


def _expected(config,key,case_ids=None):
    ids=case_ids if case_ids is not None else [f"s{s['stratum_id']:03d}-d0" for s in strata(config)]
    return {RowKey(key.run_id,key.replication_id,key.phase,key.suite_id,c,m['method_id'],int(mass))
            for c in ids for m in config['method_configs'] for mass in config['population']['mass_map']}


def _registry_admits(config):
    path=Path(config['registry_path'])
    if not path.is_file(): raise ValueError('run/replication IDs must be allocated in the registry before drawing')
    registry=_read(path,'registry')
    # The artifact registry validator also enforces contiguous allocation history.
    from .artifacts import _registry
    try: registry=_registry(registry)
    except ValueError as error: raise IntegrityError(f'invalid allocated-ID registry: {error}') from error
    record=next((r for r in registry['runs'] if r['run_id']==config['run_id']),None)
    if record is None or config['replication_id'] >= record['next_replication_id']:
        raise ValueError('run/replication IDs have not been allocated')


def _phase_admits(config):
    from .execution_policy import require_execution_supported
    require_execution_supported(config)
    if config['phase'] not in ('development','pilot'):
        raise ValueError('phase is gated until selection, freeze, stress or trajectory implementation')
    _registry_admits(config)


def _memory_admission(config,discovery):
    if not policy_for_config(config).wall_clock_termination:
        from .resource_provision import memory_admission, active_resource_provision, _require_resource_provision_v2
        measured=memory_admission(discovery)
        provision=_require_resource_provision_v2(active_resource_provision(config),config=config)
        measured['allowance_bytes']=min(measured['allowance_bytes'],provision['memory']['allowance_bytes'])
        return measured
    hardware=discovery['hardware']
    physical=hardware['physical_memory_bytes']['value']
    available=hardware['available_memory_bytes']['value']
    allowances=[config['resources']['memory_budget_bytes']]
    if isinstance(physical,int) and physical>0: allowances.append(physical//2)
    if isinstance(available,int) and available>0: allowances.append(int(.7*available))
    return {'allowance_bytes':min(allowances),'configured_bytes':config['resources']['memory_budget_bytes'],
            'physical_memory_bytes':physical,'available_memory_bytes':available,
            'policy':'min(configured conservative allowance, half physical RAM, 0.7 available estimate); missing probes use configured allowance'}


def _whole_peak():
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024))


def _storage_bytes(root):
    return sum(p.stat().st_size for p in root.rglob('*') if p.is_file())


def _storage_admits(config,root):
    if not policy_for_config(config).wall_clock_termination:
        from .resource_provision import active_resource_provision, _require_resource_provision_v2, observe_resources
        try:
            provision=_require_resource_provision_v2(active_resource_provision(config),config=config,live=True)
            return sum(fs['occupied_bytes'] for fs in observe_resources(provision)['filesystems'])
        except ValueError as error:raise GateError(str(error)) from error
    planned=sum(len(_expected(config,_key(config,suite))) for suite in config['suite_ids'])
    floor=planned*1200  # prospective conservative minimum terminal-row storage estimate
    occupied=_storage_bytes(root)
    if max(floor,occupied)>config['resources']['storage_budget_bytes']:
        raise GateError('configured storage budget cannot admit planned terminal artifacts or existing run bytes')
    if shutil.disk_usage(root).free<config['resources']['storage_budget_bytes']:
        raise GateError('configured storage allowance exceeds measured free space')
    return occupied


def _final_resources(config,root,calibration,discovery,selection_cost=None,prior_failure=None,prior_admission=None):
    if not policy_for_config(config).wall_clock_termination:
        return _final_resources_results_first(config,root,calibration,discovery,selection_cost,prior_failure)
    # Publication and recovery allocate/serialize another complete row collection.
    # Observe after those boundaries and retain the completed suites on overrun.
    reasons=[]
    try:
        occupied=_storage_admits(config,root);storage_satisfied=True
    except GateError as error:
        occupied=_storage_bytes(root);storage_satisfied=False;reasons.append(str(error))
    allowance=min(calibration['memory_admission']['allowance_bytes'],_memory_admission(config,discovery)['allowance_bytes'])
    current_peak=_whole_peak();final_peak=current_peak
    if selection_cost is not None:
        allowance=min(allowance,selection_cost['memory_admission']['allowance_bytes'])
        final_peak=max(final_peak,selection_cost['whole_run_peak_rss_bytes'])
    for previous in (prior_failure,prior_admission):
        if previous is not None:
            allowance=min(allowance,previous['resource_gate']['memory_allowance_bytes'])
            final_peak=max(final_peak,previous['resource_gate']['whole_run_peak_rss_bytes'])
    memory_satisfied=final_peak<=allowance
    if not memory_satisfied: reasons.append('final observed whole-run memory peak exceeds effective allowance')
    return {'schema_version':1,'status':'resource_blocked' if reasons else 'passed',
            'failure_code':'RESOURCE_BLOCKED' if reasons else None,'failure_reason':'; '.join(reasons) or None,
            'memory_budget_satisfied':memory_satisfied,'memory_allowance_bytes':allowance,
            'whole_run_peak_rss_bytes':final_peak,'current_process_peak_rss_bytes':current_peak,'storage_budget_satisfied':storage_satisfied,
            'storage_used_bytes':occupied,'storage_budget_bytes':config['resources']['storage_budget_bytes']}


def _calibration(config,store,discovery):
    path=store.root/'calibration.json'
    if not path.exists() and not policy_for_config(config).wall_clock_termination:_storage_admits(config,store.root)
    if path.exists():
        state,arrays=load_checkpoint(path,store.provenance)
        if set(state)!={'schema_version','provenance','calibration'} or arrays:
            raise IntegrityError('invalid calibration checkpoint schema')
        calibration=state['calibration']
    else:
        try: calibration=collect_profiles(config)
        except (OSError,subprocess.SubprocessError) as error:
            raise GateError(f'fresh-process memory calibration unresolved: {error}') from error
        calibration['memory_admission']=_memory_admission(config,discovery)
        save_checkpoint(path,dict(schema_version=1,provenance=store.provenance,calibration=calibration),{})
    try:
        if type(calibration['elapsed_ns']) is not int or calibration['elapsed_ns']<0: raise ValueError('elapsed_ns')
        if type(calibration['memory_admission']['allowance_bytes']) is not int or calibration['memory_admission']['allowance_bytes']<=0: raise ValueError('memory allowance')
        if calibration['schema_version']!=1 or calibration['policy']!='representative_dimension_ladder_v1': raise ValueError('policy')
        if set(calibration['profiles'])!={m['method_id'] for m in config['method_configs']}: raise ValueError('method coverage')
        for records in calibration['profiles'].values():
            if [r['dimension'] for r in records]!=config['timing']['rss_dimensions']: raise ValueError('dimension coverage')
            if any(type(r['peak_rss_bytes']) is not int or r['peak_rss_bytes']<=0 for r in records): raise ValueError('peak')
    except (KeyError,TypeError,ValueError) as error: raise IntegrityError(f'invalid RSS calibration: {error}') from error
    return calibration


def _update(circuit,snap,method,local):
    if local is not None: return local_directions(circuit.factors,snap.local_grads,local)
    return context.update_directions(circuit,snap,method['method_id'])


def _diagnostic(circuit,snap,method,local):
    if local is None: return context.directions(circuit,snap,method['method_id'])
    metadata=rule_metadata(local)
    metadata.update(update_information_access=metadata['information_access'],
                    diagnostic_information_access=['factors','global_gradient','global_product','prefix_factors','suffix_factors','local_gradients'])
    return local_directions(circuit.factors,snap.local_grads,local),metadata


def _finite_norm(array):
    result=float(np.linalg.norm(array))
    if not math.isfinite(result): raise ValueError('NUMERICAL_UNRESOLVED: nonfinite diagnostic norm')
    return result


def _base_row(config,key,case,method,mass_id):
    return dict(schema_version=1,**{n:getattr(key,n) for n in ('run_id','replication_id','phase','suite_id')},
                case_id=case.case_id,method_id=method['method_id'],mass_id=mass_id,
                stratum_id=case.stratum_id,data_repetition_id=case.data_repetition_id,
                mass_fraction=config['population']['mass_map'][str(mass_id)],seed_material=list(case.seed_material),
                prescribed_condition_pair=list(case.prescribed_condition_pair),realized_conditions=case.realized_conditions,
                method_config=method)


def _measure_method(config,key,case,parent,ps,split,ss,method,mass_id,setup_ns,profile,admission):
    method_started=perf_counter_ns()
    row=_base_row(config,key,case,method,mass_id); local=method_config(method)
    row['timing']={'clock':'perf_counter_ns','setup_ns':setup_ns,'setup_scope':'shared once per case; repeated metadata is not additive',
                   'warmup_ns':0,'diagnostics_ns':0,'repetitions':[],
                   'update_boundary':'factor-local validation+arithmetic' if local else 'context arithmetic; admitted immutable snapshot',
                   'excluded_from_update':['snapshot construction','diagnostic SVDs/residuals','metrics','RSS subprocess calibration']}
    row['memory_profile']=profile
    row['backward_scaled_residual']=None; row['condition_aware_error_bound']=None
    row['local_update_norms']=None
    row['method_metadata']=(rule_metadata(local) if local else {'schema_version':1,'method_id':method['method_id'],
        'category':'contextual_exact_control','candidate_eligible':False,
        'update_information_access':['snapshot'],'diagnostic_information_access':['snapshot']})
    if local is not None:
        row['method_metadata'].update(update_information_access=row['method_metadata']['information_access'],
                                      diagnostic_information_access=['global_gradient','global_product','factors','snapshot'])
    try:
        if admission is not None:
            result=Measurement('resource_blocked',failure_code='RESOURCE_BLOCKED',failure_reason=admission)
        else:
            start=perf_counter_ns()
            reference,metadata=_diagnostic(parent,ps,method,local)
            split_reference,split_metadata=_diagnostic(split,ss,method,local)
            row['method_metadata']=metadata
            row['context_diagnostics']={'parent':metadata,'split':split_metadata} if local is None else None
            row['timing']['diagnostics_ns']+=perf_counter_ns()-start
            start=perf_counter_ns()
            for _ in range(config['timing']['warmup']):
                _update(parent,ps,method,local); _update(split,ss,method,local)
            row['timing']['warmup_ns']=perf_counter_ns()-start
            for repetition in range(config['timing']['repeats']):
                rng,words=child_rng('timing_order',run_id=key.run_id,replication_id=key.replication_id,phase=key.phase,
                    suite_id=key.suite_id,stratum_id=case.stratum_id,repetition_id=repetition+1,
                    mass_id=mass_id,stream_id=config['timing']['stream_id'])
                representation_order=rng.permutation(2).tolist(); outputs={}; timings={}
                for index in representation_order:
                    circuit,snap=((parent,ps),(split,ss))[index]
                    start=perf_counter_ns();outputs[index]=_update(circuit,snap,method,local);timings[index]=perf_counter_ns()-start
                p,s=outputs[0],outputs[1]
                row['timing']['repetitions'].append(dict(repetition_id=repetition,parent_update_ns=timings[0],split_update_ns=timings[1],
                    representation_order=['parent' if i==0 else 'split' for i in representation_order],order_seed_material=words))
            start=perf_counter_ns()
            for actual,expected in zip(p+s,reference+split_reference):
                if not np.allclose(actual,expected,rtol=config['numerics']['fixture_rtol'],atol=config['numerics']['fixture_atol']):
                    raise ValueError('NUMERICAL_UNRESOLVED: timed and diagnostic routes disagree')
            # represented_velocity applies sign/mass once; metrics consume positive outputs.
            P=-represented_velocity(parent,ps,p); S=-represented_velocity(split,ss,s)
            result=measure(case.G,P,S)
            row['local_update_norms']={'parent':[_finite_norm(a) for a in p], 'split':[_finite_norm(a) for a in s]}
            terms=[_finite_norm(P)]+[float(m)*_finite_norm(ss.prefix[i]@a@ss.suffix[i+1]) for i,(m,a) in enumerate(zip(split.masses,s))]
            denominator=math.fsum(terms)
            row['backward_scaled_residual']=result.residual_absolute/denominator if denominator and result.residual_absolute is not None else None
            policy=config['numerics']['condition_aware_error_policy']
            bound=policy['multiplier']*np.finfo(float).eps*case.n*max(case.realized_conditions.values())**2
            row['condition_aware_error_bound']=float(bound)
            # This bound diagnoses the reach of arithmetic; it is never a new equality tolerance.
            if bound>policy['maximum_bound']:
                result=replace(result,status='numerical_unresolved',failure_code='NUMERICAL_UNRESOLVED',
                                   failure_reason='prospective dimension/condition roundoff bound exceeds numerical policy')
            row['timing']['diagnostics_ns']+=perf_counter_ns()-start
    except (ValueError,FloatingPointError,np.linalg.LinAlgError,OverflowError) as error:
        result=Measurement('numerical_unresolved',failure_code='NUMERICAL_UNRESOLVED',failure_reason=str(error))
    row['timing']['total_method_ns']=perf_counter_ns()-method_started
    row['timing']['total_method_scope']='includes validation, warmup, updates and diagnostics, including failed trials'
    row.update(result.to_json())
    return row


def _restore(config,key,state,arrays):
    failed='failed_case' in state
    expected_fields={'schema_version','provenance','suite_key','next_case','rows','elapsed_ns'}|({'failed_case'} if failed else {'last_case'})
    try:
        if set(state)!=expected_fields or SuiteKey.from_json(state['suite_key'])!=key: raise ValueError('checkpoint fields/key')
        if type(state['schema_version']) is not int or state['schema_version']!=1:raise ValueError('checkpoint schema version')
        if type(state['elapsed_ns']) is not int or state['elapsed_ns']<0: raise ValueError('elapsed_ns')
        position=state['next_case']; population=strata(config)
        if type(position) is not int or not 1<=position<=len(population): raise ValueError('iterator position')
        if failed:
            if arrays:raise ValueError('failed case checkpoint must not contain matrices or derived caches')
            validate_failure_rows(config,key,population[position-1],state['failed_case'],state['rows'])
        else:
            case=Case.from_json(state['last_case'])
            if case.stratum_id!=population[position-1]['stratum_id']: raise ValueError('last case does not match iterator')
            if set(arrays)!={'B','C','G','W','masses'}: raise ValueError('checkpoint arrays')
            for name in ('B','C','G'):
                if not np.array_equal(arrays[name],getattr(case,name)): raise ValueError('checkpoint case array differs')
            circuit=Circuit([arrays['B'],arrays['C']],arrays['masses'])
            rebuilt=snapshot(circuit,arrays['G'])  # never deserialize/trust derived prefix/suffix caches
            if not np.allclose(rebuilt.W,arrays['W'],rtol=config['numerics']['fixture_rtol'],atol=config['numerics']['fixture_atol']):
                raise ValueError('checkpoint stored W differs from reconstructed factors')
            _,seeds=child_rng(config['phase'],run_id=key.run_id,replication_id=key.replication_id,phase=key.phase,
                              suite_id=key.suite_id,stratum_id=case.stratum_id)
            if tuple(seeds)!=case.seed_material: raise ValueError('checkpoint case seed mismatch')
        expected=_expected(config,key,[f"s{s['stratum_id']:03d}-d0" for s in population[:position]])
        aggregate_suite(state['rows'],expected_keys={_tuple(k) for k in expected})
        by_case={}
        for row in state['rows']:by_case.setdefault(row['case_id'],[]).append(row)
        for stratum in population[:position]:
            group=by_case[f"s{stratum['stratum_id']:03d}-d0"]
            descriptors=[row['case_setup_failure'] for row in group if 'case_setup_failure' in row]
            if descriptors:validate_failure_rows(config,key,stratum,descriptors[0],group)
            elif any('realized_conditions' in row and row['realized_conditions'] is None for row in group):
                raise ValueError('failed case rows lack terminal identity evidence')
        return position,state['rows'],state['elapsed_ns']
    except (ValueError,TypeError,KeyError) as error: raise IntegrityError(f'invalid working case checkpoint: {error}') from error


def run_suite(config:JsonObject,suite_id:int,store:SuiteStore)->JsonObject:
    config=validate_config(config);_phase_admits(config)
    provenance,evidence=build_provenance(config)
    if provenance!=store.provenance: raise IntegrityError('store scientific provenance differs from current source/configuration/environment')
    if config['phase']=='pilot':_pilot_source_admits(config,provenance)
    if not evidence['discovery']['capabilities']['passed']: raise GateError('required CPU float64 capability checks failed')
    _storage_admits(config,store.root)
    write_evidence(store.root,evidence)
    summary=_execute_suite(config,suite_id,store,evidence['discovery'])
    calibration=_calibration(config,store,evidence['discovery'])
    store.recover()
    gate=_final_resources(config,store.root,calibration,evidence['discovery'])
    if gate['status']=='resource_blocked': raise GateError(f"RESOURCE_BLOCKED: {gate['failure_reason']}")
    return summary


def _retained_case_time(config,store):
    elapsed=0
    for suite in config['suite_ids']:
        path=store.root/f'working-{suite}.json'
        if path.exists():
            state,_=load_checkpoint(path,store.provenance)
            value=state.get('elapsed_ns')
            if type(value) is not int or value<0: raise IntegrityError('invalid retained case time')
            elapsed+=value
    return elapsed


def _execute_suite(config,suite_id,store,discovery,budget_clock=None,case_cache=None):
    key=_key(config,suite_id)
    expected=_expected(config,key)
    if not policy_for_config(config).wall_clock_termination:
        try:return aggregate_suite(store.load_suite(key),expected_keys={_tuple(k) for k in expected})
        except KeyError:pass
    calibration=_calibration(config,store,discovery)
    _storage_admits(config,store.root)
    memory_allowance=min(calibration['memory_admission']['allowance_bytes'],_memory_admission(config,discovery)['allowance_bytes'])
    try:
        rows=store.load_suite(key)
        return aggregate_suite(rows,expected_keys={_tuple(k) for k in expected})
    except KeyError: pass
    checkpoint=store.root/f'working-{suite_id}.json'
    rows=[]; position=0; elapsed=0
    if checkpoint.exists():
        state,arrays=load_checkpoint(checkpoint,store.provenance)
        position,rows,elapsed=_restore(config,key,state,arrays)
    start=perf_counter_ns()
    for stratum in strata(config)[position:]:
        setup_start=perf_counter_ns()
        case=(case_cache or {}).get((suite_id,stratum['stratum_id']))
        stage='generation'
        try:
            with np.errstate(over='raise',invalid='raise',divide='raise'):
                if case is None:
                    case=generate_case(stratum,run_id=key.run_id,replication_id=key.replication_id,phase=key.phase,suite_id=key.suite_id)
                stage='setup'
                parent=Circuit([case.B@case.C],[1.]); ps=snapshot(parent,case.G)
                split_template=Circuit([case.B,case.C],[.5,.5]); ss=snapshot(split_template,case.G)
        except (ValueError,FloatingPointError,np.linalg.LinAlgError,OverflowError,ZeroDivisionError) as error:
            if not numerical_setup_error(error):raise
            failure=case_failure(config,key,stratum,stage,error)
            rows.extend(failure_rows(config,key,failure,perf_counter_ns()-setup_start,calibration['profiles']))
            position+=1
            save_checkpoint(checkpoint,dict(schema_version=1,provenance=store.provenance,suite_key=key.to_json(),
                next_case=position,rows=rows,failed_case=failure,elapsed_ns=elapsed+perf_counter_ns()-start),{})
            _storage_admits(config,store.root)
            continue
        setup_ns=perf_counter_ns()-setup_start
        for mass,mass_fraction in config['population']['mass_map'].items():
            split=Circuit([case.B,case.C],[mass_fraction,1-mass_fraction])
            order_rng,seeds=child_rng('timing_order',run_id=key.run_id,replication_id=key.replication_id,phase=key.phase,
                suite_id=key.suite_id,stratum_id=case.stratum_id,mass_id=int(mass),stream_id=config['timing']['stream_id'])
            order=order_rng.permutation(len(config['method_configs'])).tolist()
            for slot,index in enumerate(order):
                method=config['method_configs'][index]; profile=calibration['profiles'][method['method_id']]
                admission=None
                if max(max(r['peak_rss_bytes'] for r in profile),_whole_peak())>memory_allowance:
                    admission='measured representative or whole-run RSS exceeds conservative memory admission allowance'
                spent_ns=(elapsed+perf_counter_ns()-start+calibration['elapsed_ns']) if budget_clock is None else (budget_clock[1]+perf_counter_ns()-budget_clock[0])
                if policy_for_config(config).wall_clock_termination and spent_ns/1e9 > config['resources']['runtime_budget_seconds']:
                    admission='measured experiment time exceeds configured runtime budget'
                row=_measure_method(config,key,case,parent,ps,split,ss,method,int(mass),setup_ns,profile,admission)
                row['resource_admission']={'memory_allowance_bytes':memory_allowance,'runtime_accounted_ns_before_trial':spent_ns}
                row['timing'].update(order_seed_material=seeds,order_slot=slot,method_order=[config['method_configs'][i]['method_id'] for i in order])
                rows.append(row)
        position+=1
        save_checkpoint(checkpoint,dict(schema_version=1,provenance=store.provenance,suite_key=key.to_json(),
            next_case=position,rows=rows,last_case=case.to_json(),elapsed_ns=elapsed+perf_counter_ns()-start),
            {'B':case.B,'C':case.C,'G':case.G,'W':ss.W,'masses':np.array([.5,.5])})
        _storage_admits(config,store.root)
    store.commit_suite(key,rows,expected)
    return aggregate_suite(rows,expected_keys={_tuple(k) for k in expected})


SELECTION_COST_BOUNDARY = ('preparation through Case/cache construction, hashes, metadata and durable selection.json publication; '
                           'excludes publication of selection-cost.json cost evidence to avoid recursive self-accounting')


def _selection_cost(store,selection_path):
    return _stage_cost(store,selection_path,'selection',SELECTION_COST_BOUNDARY)


def _stage_cost(store,artifact_path,stage,boundary):
    path=store.root/f'{stage}-cost.json'
    if not path.exists(): raise IntegrityError(f'published {stage} lacks completed stage cost/admission evidence')
    state,arrays=load_checkpoint(path,store.provenance)
    try:
        if set(state)!={'schema_version','provenance',f'{stage}_cost'} or arrays: raise ValueError('checkpoint fields')
        cost=state[f'{stage}_cost']
        expected={'schema_version','elapsed_ns','boundary','whole_run_peak_rss_bytes','memory_admission',
                  'memory_budget_satisfied',f'{stage}_artifact_hash'}
        if not isinstance(cost,dict) or set(cost)!=expected or type(cost['schema_version']) is not int or cost['schema_version']!=1:
            raise ValueError('cost fields/schema')
        if type(cost['elapsed_ns']) is not int or cost['elapsed_ns']<0: raise ValueError('elapsed_ns')
        if type(cost['whole_run_peak_rss_bytes']) is not int or cost['whole_run_peak_rss_bytes']<=0: raise ValueError('peak RSS')
        admission=cost['memory_admission']
        if (not isinstance(admission,dict) or type(admission.get('allowance_bytes')) is not int
                or admission['allowance_bytes']<=0): raise ValueError('memory admission')
        if (type(cost['memory_budget_satisfied']) is not bool or cost['memory_budget_satisfied']!=
                (cost['whole_run_peak_rss_bytes']<=admission['allowance_bytes'])): raise ValueError('memory admission outcome')
        if cost['boundary']!=boundary or cost[f'{stage}_artifact_hash']!=file_hash(artifact_path):
            raise ValueError('cost boundary/selection binding')
        return cost
    except (ValueError,TypeError,KeyError) as error:
        raise IntegrityError(f'invalid {stage} stage evidence: {error}') from error


def _resource_failure(store):
    path=store.root/'resource-failure.json'
    if not path.exists(): return None
    state,arrays=load_checkpoint(path,store.provenance)
    try:
        if set(state)!={'schema_version','provenance','resource_failure'} or arrays: raise ValueError('checkpoint fields')
        failure=state['resource_failure']
        if set(failure)!={'resource_gate','runtime_budget_satisfied','accounted_experiment_ns','boundary'}:
            raise ValueError('failure fields')
        gate=failure['resource_gate']
        if gate['status']!='resource_blocked' or gate['failure_code']!='RESOURCE_BLOCKED': raise ValueError('failure classification')
        if type(failure['runtime_budget_satisfied']) is not bool: raise ValueError('runtime outcome')
        if type(failure['accounted_experiment_ns']) is not int or failure['accounted_experiment_ns']<0: raise ValueError('elapsed_ns')
        for key in ('whole_run_peak_rss_bytes','memory_allowance_bytes'):
            if type(gate[key]) is not int or gate[key]<=0: raise ValueError(key)
        return failure
    except (ValueError,TypeError,KeyError) as error:
        raise IntegrityError(f'invalid retained resource failure: {error}') from error


ADMISSION_BOUNDARY = ('completed final admission after primary artifact, cost evidence and suite publication; '
                      'excludes preparation, publication and verification of this immutable bookkeeping receipt; '
                      'retained failure evidence publication follows its own excluded boundary')


def _runtime_satisfied(elapsed_ns,seconds):
    numerator,denominator=float(seconds).as_integer_ratio()
    return elapsed_ns*denominator<=numerator*1_000_000_000


def _completed_admission(store,stage,artifact_path):
    """Validate a durable observed outcome independently of its claimed flags."""
    from .provenance import digest
    from .resource_inventory import InventoryResourceError
    path=store.root/f'{stage}-admission.json'
    if not path.is_file() or path.is_symlink():raise IntegrityError(f'{stage} lacks completed final admission evidence')
    state,arrays=load_checkpoint(path,store.provenance)
    try:
        if set(state)!={'schema_version','provenance','completed_admission'} or arrays:raise ValueError('checkpoint schema')
        outcome=state['completed_admission']
        if isinstance(outcome,dict) and outcome.get('schema_version')==2:
            return _read_completed_admission_results_first(store,stage,artifact_path,outcome)
        expected={'schema_version','stage','config','artifact_hash','cost_hash','resource_failure_hash','resource_gate',
                  'runtime_budget_satisfied','accounted_experiment_ns','retained_case_processing_ns','retained_calibration_ns','boundary'}
        if not isinstance(outcome,dict) or set(outcome)!=expected or type(outcome['schema_version']) is not int or outcome['schema_version']!=1:
            raise ValueError('admission schema')
        phase={'selection':'development','pilot':'pilot','confirmation':'confirmatory'}[stage]
        config=validate_config(outcome['config'],expected_phase=phase)
        if (outcome['stage']!=stage or outcome['boundary']!=ADMISSION_BOUNDARY or
            Path(config['artifact_root']).resolve()!=store.root.resolve() or digest(config)!=store.provenance['configuration_hash']):
            raise ValueError('upstream configuration/boundary binding')
        if outcome['artifact_hash']!=file_hash(artifact_path) or outcome['cost_hash']!=file_hash(store.root/f'{stage}-cost.json'):
            raise ValueError('primary/stage cost binding')
        cost=_stage_cost(store,artifact_path,stage,_stage_boundary(stage))
        for name in ('accounted_experiment_ns','retained_case_processing_ns','retained_calibration_ns'):
            if type(outcome[name]) is not int or outcome[name]<0:raise ValueError(name)
        if outcome['accounted_experiment_ns']<cost['elapsed_ns']+outcome['retained_case_processing_ns']+outcome['retained_calibration_ns']:
            raise ValueError('accounted time omits retained stage/case/calibration cost')
        resources=config['resources'];gate=outcome['resource_gate']
        names={'schema_version','status','failure_code','failure_reason','memory_budget_satisfied','memory_allowance_bytes',
               'whole_run_peak_rss_bytes','current_process_peak_rss_bytes','storage_budget_satisfied','storage_used_bytes','storage_budget_bytes'}
        if not isinstance(gate,dict) or set(gate)!=names or type(gate['schema_version']) is not int or gate['schema_version']!=1:
            raise ValueError('resource gate schema')
        for name in ('memory_allowance_bytes','whole_run_peak_rss_bytes','current_process_peak_rss_bytes','storage_used_bytes','storage_budget_bytes'):
            if type(gate[name]) is not int or gate[name]<(0 if name=='storage_used_bytes' else 1):raise ValueError(name)
        if (gate['memory_allowance_bytes']>min(resources['memory_budget_bytes'],cost['memory_admission']['allowance_bytes']) or
            gate['whole_run_peak_rss_bytes']<max(cost['whole_run_peak_rss_bytes'],gate['current_process_peak_rss_bytes']) or
            gate['storage_budget_bytes']!=resources['storage_budget_bytes']):raise ValueError('resource observations/budgets inconsistent')
        for name in ('memory_budget_satisfied','storage_budget_satisfied'):
            if type(gate[name]) is not bool:raise ValueError(name)
        if gate['memory_budget_satisfied']!=(gate['whole_run_peak_rss_bytes']<=gate['memory_allowance_bytes']):raise ValueError('memory outcome inconsistent')
        if gate['storage_budget_satisfied'] and gate['storage_used_bytes']>resources['storage_budget_bytes']:raise ValueError('storage outcome inconsistent')
        runtime=_runtime_satisfied(outcome['accounted_experiment_ns'],resources['runtime_budget_seconds'])
        if type(outcome['runtime_budget_satisfied']) is not bool or outcome['runtime_budget_satisfied']!=runtime:raise ValueError('runtime outcome inconsistent')
        failure_hash=outcome['resource_failure_hash']
        if (store.root/'resource-failure.json').exists() != (failure_hash is not None):raise ValueError('completed failure presence changed')
        if failure_hash is not None:
            if not isinstance(failure_hash,str) or file_hash(store.root/'resource-failure.json')!=failure_hash:raise ValueError('completed failure binding')
            failure=_resource_failure(store)
            if failure is None or failure['accounted_experiment_ns']>outcome['accounted_experiment_ns']:raise ValueError('completed failure time inconsistent')
        if gate['status']=='passed':
            if not (runtime and gate['memory_budget_satisfied'] and gate['storage_budget_satisfied']) or failure_hash is not None or gate['failure_code'] is not None or gate['failure_reason'] is not None:
                raise ValueError('claimed pass contradicts completed resource observations')
        elif gate['status']=='resource_blocked':
            if gate['failure_code']!='RESOURCE_BLOCKED' or not isinstance(gate['failure_reason'],str) or not gate['failure_reason'].strip() or failure_hash is None:
                raise ValueError('blocked outcome lacks explicit completed failure evidence')
        else:raise ValueError('unknown completed admission outcome')
        return outcome
    except InventoryResourceError:
        raise
    except (ValueError,TypeError,KeyError,OSError) as error:
        raise IntegrityError(f'invalid {stage} completed admission: {error}') from error


def _publish_completed_admission(config,store,stage,artifact_path,gate,accounted_ns,within_runtime,calibration_ns):
    path=store.root/f'{stage}-admission.json'
    if path.exists():return _completed_admission(store,stage,artifact_path)
    if not policy_for_config(config).wall_clock_termination:
        return _publish_admission_results_first(config,store,stage,artifact_path,gate,accounted_ns,calibration_ns)
    failure_path=store.root/'resource-failure.json'
    outcome=dict(schema_version=1,stage=stage,config=config,artifact_hash=file_hash(artifact_path),
        cost_hash=file_hash(store.root/f'{stage}-cost.json'),resource_failure_hash=file_hash(failure_path) if failure_path.exists() else None,
        resource_gate=gate,runtime_budget_satisfied=within_runtime,accounted_experiment_ns=accounted_ns,
        retained_case_processing_ns=_retained_case_time(config,store),retained_calibration_ns=calibration_ns,boundary=ADMISSION_BOUNDARY)
    save_checkpoint(path,dict(schema_version=1,provenance=store.provenance,completed_admission=outcome),{})
    return _completed_admission(store,stage,artifact_path)


def _selection(config,store,discovery):
    """Publish/reuse a provenance-bound development decision before suite draws.

    A fresh selection shares its exact Cases with measurement. On resume the
    sealed checkpoint and prospective seed identities suffice; no redraw occurs.
    """
    stage_started=perf_counter_ns()
    if not (store.root/'selection.json').exists() and not policy_for_config(config).wall_clock_termination:_storage_admits(config,store.root)
    expected=[]
    for suite in config['suite_ids']:
        for stratum in strata(config):
            _,words=child_rng('development',run_id=config['run_id'],replication_id=config['replication_id'],
                             phase='development',suite_id=suite,stratum_id=stratum['stratum_id'])
            expected.append(dict(case_id=f"s{stratum['stratum_id']:03d}-d0",seed_material=words))
    path=store.root/'selection.json'
    if path.exists():
        state,arrays=load_checkpoint(path,store.provenance)
        if set(state)!={'schema_version','provenance','selection'} or arrays:
            raise IntegrityError('invalid selection checkpoint schema')
        result=state['selection']
        if (not isinstance(result,dict) or result.get('case_identities')!=expected
                or result.get('configured_methods')!=config['method_configs']
                or result.get('configured_methods_hash')!=content_hash(config['method_configs'])):
            raise IntegrityError('selection case/method binding differs')
        if not policy_for_config(config).wall_clock_termination:
            from .tuning import validate_results_first_selection
            validate_results_first_selection(result,config['selection']['tau_tune'])
        return result,{},_selection_cost(store,path)
    if (store.root/'selection-cost.json').exists(): raise IntegrityError('selection cost evidence lacks selection artifact')
    configured={m['method_id']:m for m in config['method_configs']}
    if any(configured.get(m.method_id)!=m.to_json() for m in fixed_methods()):
        raise ValueError('development selection requires all eight declared fixed comparator configurations')
    boundary=None
    if not policy_for_config(config).wall_clock_termination:
        def boundary(*,additional_memory_bytes=0):
            _storage_admits(config,store.root)
            if _whole_peak()+additional_memory_bytes>_memory_admission(config,discovery)['allowance_bytes']:
                raise GateError('measured RSS plus next lattice exceeds memory allowance')
        boundary()
    cases=[generate_case(stratum,run_id=config['run_id'],replication_id=config['replication_id'],
                         phase='development',suite_id=suite)
           for suite in config['suite_ids'] for stratum in strata(config)]
    selection=config['selection']
    result=select_local_rules(cases,tau_tune=selection['tau_tune'],
        budget=({k:selection[k] for k in ('max_q','max_evaluations','max_wall_seconds')}
            if policy_for_config(config).wall_clock_termination else {'completion_policy':selection['completion_policy']}),
        **({'boundary':boundary} if boundary is not None else {}))
    result.update(configured_methods=config['method_configs'],configured_methods_hash=content_hash(config['method_configs']),
                  suite_keys=[_key(config,s).to_json() for s in config['suite_ids']],
                  resolution_justification=selection['resolution_justification'],
                  candidate_metadata=rule_metadata(method_config(result['candidate'])),
                  comparator_metadata=rule_metadata(method_config(result['comparator'])))
    save_checkpoint(path,dict(schema_version=1,provenance=store.provenance,selection=result),{})
    cache={(c.seed_material[5],c.stratum_id):c for c in cases}
    # Sample only after preparation, hashing, metadata and primary publication.
    # Publishing this observation is a separate bounded bookkeeping boundary.
    selection_hash=file_hash(path)
    peak=_whole_peak();admission=_memory_admission(config,discovery)
    cost=dict(schema_version=1,elapsed_ns=perf_counter_ns()-stage_started,boundary=SELECTION_COST_BOUNDARY,
              whole_run_peak_rss_bytes=peak,memory_admission=admission,
              memory_budget_satisfied=peak<=admission['allowance_bytes'],selection_artifact_hash=selection_hash)
    save_checkpoint(store.root/'selection-cost.json',dict(schema_version=1,provenance=store.provenance,selection_cost=cost),{})
    return result,cache,cost


def run_phase(config:JsonObject)->JsonObject:
    config=validate_config(config); _phase_admits(config)
    if config['phase']=='pilot':return _run_pilot(config)
    return _run_development(config)


def _run_development(config):
    """Operational component; public release remains guarded by run_phase."""
    config=validate_config(config,expected_phase='development');_registry_admits(config)
    started=perf_counter_ns(); provenance,evidence=build_provenance(config)
    if not evidence['discovery']['capabilities']['passed']: raise GateError('required CPU float64 capability checks failed')
    root=Path(config['artifact_root'])
    with SuiteStore(root,provenance) as store:
        evidence_path=write_evidence(root,evidence)
        if policy_for_config(config).wall_clock_termination or not (root/'selection-admission.json').exists():_storage_admits(config,root)
        historical_ns=_retained_case_time(config,store)
        if (root/'calibration.json').exists():
            calibration=_calibration(config,store,evidence['discovery']);historical_ns+=calibration['elapsed_ns']
        # Calibrate resources before constructing the development search cache.
        calibration=_calibration(config,store,evidence['discovery'])
        reused_selection=(root/'selection.json').exists()
        selection,case_cache,selection_cost=_selection(config,store,evidence['discovery'])
        if reused_selection: historical_ns+=selection_cost['elapsed_ns']
        prior_failure=_resource_failure(store)
        if policy_for_config(config).wall_clock_termination or not (root/'selection-admission.json').exists():_storage_admits(config,root)
        summaries=[_execute_suite(config,suite,store,evidence['discovery'],(started,historical_ns),case_cache) for suite in config['suite_ids']]
        retained_case_ns=_retained_case_time(config,store)
        calibration=_calibration(config,store,evidence['discovery'])
        manifest=store.recover()
        unresolved=any(m['status_counts'].get('resource_blocked',0) or m['status_counts'].get('numerical_unresolved',0)
                       for summary in summaries for m in summary['methods'].values())
        admission_reused=(root/'selection-admission.json').exists()
        resource_gate,invocation_ns,accounted_ns,within_runtime=_complete_admission(
            config,store,calibration,evidence['discovery'],selection_cost,prior_failure,started,historical_ns)
        admission=_publish_completed_admission(config,store,'selection',root/'selection.json',resource_gate,
            accounted_ns,within_runtime,calibration['elapsed_ns'])
        observed_storage=_storage_bytes(root)
    return dict(schema_version=config['schema_version'],phase=config['phase'],execution_scope=config['execution_scope'],passed=not unresolved and resource_gate['status']=='passed',
                protected_data_consumed=False,completed_suites=manifest['completed_suites'],summaries=summaries,
                provenance=provenance,provenance_evidence=evidence_path,total_invocation_ns=invocation_ns,
                selection=selection,selection_artifact=str(root/'selection.json'),selection_artifact_hash=file_hash(root/'selection.json'),
                selection_stage_resources=selection_cost,retained_selection_stage_ns=selection_cost['elapsed_ns'],
                prior_resource_failure=prior_failure,
                completed_admission=admission,completed_admission_artifact=str(root/'selection-admission.json'),
                completed_admission_hash=file_hash(root/'selection-admission.json'),
                completed_admission_reused=admission_reused,resource_gate_scope='archived_completed_experiment_admission',
                invocation_cost_scope='current invocation observation; excluded from archived experiment accounting on completed-admission reuse',
                accounted_experiment_ns=accounted_ns,
                retained_calibration_ns=calibration['elapsed_ns'],retained_case_processing_ns=retained_case_ns,
                recovery_cost_limit='uncheckpointed work cannot be recovered; historical selection elapsed excludes cost-evidence publication; completed admission failures persist; invocation/stage/case/calibration totals overlap and must not be summed',
                resource_gate=resource_gate,storage_used_bytes=observed_storage,
                **_field_resource_result(config,resource_gate,within_runtime),
                admission_boundary=ADMISSION_BOUNDARY if policy_for_config(config).wall_clock_termination else RESULTS_FIRST_ADMISSION_BOUNDARY,
                storage_observation_scope='current invocation storage observation; archived admission observations remain in resource_gate',
                whole_run_peak_rss_bytes=resource_gate['whole_run_peak_rss_bytes'],whole_run_peak_scope='observed at archived completed experiment admission; not current invocation or per-method incremental memory',
                cost_scope='includes discovery, calibration, setup, diagnostics, updates, checkpoint and publication')


def _complete_admission(config,store,calibration,discovery,stage_cost,prior_failure,started,historical_ns):
    root=store.root
    stage={'development':'selection','pilot':'pilot','confirmatory':'confirmation'}[config['phase']]
    previous=None
    if stage_cost is not None and (root/f'{stage}-admission.json').exists():
        previous=_completed_admission(store,stage,root/f'{stage}.json')
    if previous is not None:
        # This is the completed experiment's immutable decision, not a new trial.
        # A later reader's RSS/runtime cannot create retrospective failure evidence.
        return (dict(previous['resource_gate']),perf_counter_ns()-started,
                previous['accounted_experiment_ns'],previous.get('runtime_budget_satisfied'))
    if not policy_for_config(config).wall_clock_termination:
        return _complete_admission_results_first(config,store,calibration,discovery,stage_cost,prior_failure,started,historical_ns)
    resource_gate=_final_resources(config,root,calibration,discovery,stage_cost,prior_failure,previous)
    invocation_ns=perf_counter_ns()-started
    accounted_ns=historical_ns+invocation_ns
    if prior_failure is not None: accounted_ns=max(accounted_ns,prior_failure['accounted_experiment_ns'])
    within_runtime=_runtime_satisfied(accounted_ns,config['resources']['runtime_budget_seconds'])
    if prior_failure is not None and not prior_failure['runtime_budget_satisfied']: within_runtime=False
    if not within_runtime:
        resource_gate.update(status='resource_blocked',failure_code='RESOURCE_BLOCKED',
            failure_reason='; '.join(filter(None,[resource_gate['failure_reason'],'final accounted experiment time exceeds runtime budget'])))
    if prior_failure is not None:
        resource_gate.update(status='resource_blocked',failure_code='RESOURCE_BLOCKED',
                             failure_reason='; '.join(filter(None,[resource_gate['failure_reason'],'retained completed resource admission failure'])))
    if resource_gate['status']=='resource_blocked' and prior_failure is None:
        # Retain a completed failure even when caused by cost-evidence publication.
        # Its own publication is excluded; the already blocked outcome is final.
        failure=dict(resource_gate=resource_gate,runtime_budget_satisfied=within_runtime,accounted_experiment_ns=accounted_ns,
                     boundary='final admission after selection cost publication and suites; excludes publication of this failure evidence')
        save_checkpoint(root/'resource-failure.json',dict(schema_version=1,provenance=store.provenance,resource_failure=failure),{})
        resource_gate['storage_used_bytes']=_storage_bytes(root)
        if resource_gate['storage_used_bytes']>config['resources']['storage_budget_bytes']:
            resource_gate['storage_budget_satisfied']=False
    return resource_gate,invocation_ns,accounted_ns,within_runtime


PILOT_COST_BOUNDARY = ('suite summaries and pilot calibration segments, metadata, hashes and durable pilot.json publication; '
                       'excludes suite processing/RSS calibration accounted separately and pilot-cost.json evidence publication')

CONFIRMATION_COST_BOUNDARY = ('independent replication oracle when applicable, complete fixed-N paired summaries and both intervals, hashes and durable confirmation.json publication; '
    'excludes suite processing/RSS calibration accounted separately and confirmation-cost.json evidence publication')


def _stage_boundary(stage):
    return {'selection':SELECTION_COST_BOUNDARY,'pilot':PILOT_COST_BOUNDARY,'confirmation':CONFIRMATION_COST_BOUNDARY}[stage]


def run_confirmation(config:JsonObject,protocol:JsonObject)->JsonObject:
    from .protected import run_confirmation as execute
    return execute(config,protocol)


def confirm_replication(protocol:JsonObject,*,registry:Path)->JsonObject:
    from .protected import confirm_replication as execute
    return execute(protocol,registry=registry)


def run_robustness(config:JsonObject)->JsonObject:
    from .robustness import run_robustness as execute
    return execute(config)


def _pilot_source_admits(config,provenance):
    from .analysis import HASH_KEYS
    bound=config['pilot']['selection']['provenance']
    if any(bound[name]!=provenance[name] for name in HASH_KEYS-{'configuration_hash'}):
        raise ValueError('pilot development selection scientific source/generator/dependency/environment drift')


def _run_pilot(config):
    from .analysis import calibrate_pilot, summarize_pairs, selection_binding
    from .provenance import digest
    started=perf_counter_ns();provenance,evidence=build_provenance(config)
    _pilot_source_admits(config,provenance)
    if not evidence['discovery']['capabilities']['passed']:raise GateError('required CPU float64 capability checks failed')
    root=Path(config['artifact_root']);settings=config['pilot'];criterion=settings['sd_precision_criterion']
    selection=selection_binding(settings['selection'],config['method_configs'])
    candidate=selection['candidate']['method_id'];comparator=selection['comparator']['method_id']
    with SuiteStore(root,provenance) as store:
        evidence_path=write_evidence(root,evidence);_storage_admits(config,root)
        historical_ns=_retained_case_time(config,store)
        retained_calibration=(root/'calibration.json').exists()
        calibration=_calibration(config,store,evidence['discovery'])
        if retained_calibration:historical_ns+=calibration['elapsed_ns']
        path=root/'pilot.json';reused=path.exists();analysis_ns=0
        if reused:
            state,arrays=load_checkpoint(path,provenance)
            if set(state)!={'schema_version','provenance','pilot'} or arrays:raise IntegrityError('invalid pilot checkpoint')
            pilot=state['pilot'];cost=_stage_cost(store,path,'pilot',PILOT_COST_BOUNDARY)
            historical_ns+=cost['elapsed_ns']
            if pilot['selection_artifact_hash']!=settings['selection']['sha256'] or pilot['config_hash']!=digest(config):raise IntegrityError('pilot selection/config binding changed')
            used=pilot['suite_ids']
            if used!=config['suite_ids'][:len(used)] or len(used)<criterion['initial_suites']:raise IntegrityError('pilot suite prefix changed')
            paired=summarize_pairs(store,dict(config,suite_ids=used),candidate,comparator)
            if digest(paired)!=pilot['paired_summary_hash']:raise IntegrityError('pilot completed observations differ')
        else:
            if (root/'pilot-cost.json').exists():raise IntegrityError('pilot cost lacks primary artifact')
            count=criterion['initial_suites'];processed=0;calibration_resamples=0
            while True:
                for suite in config['suite_ids'][processed:count]:
                    _execute_suite(config,suite,store,evidence['discovery'],(started,historical_ns))
                used=config['suite_ids'][:count];processed=count;segment=perf_counter_ns()
                paired=summarize_pairs(store,dict(config,suite_ids=used),candidate,comparator)
                manifest=store.recover();suite_bytes=sum(entry['row_count'] and (root/entry['path']).stat().st_size for entry in manifest['suites'])
                target=settings['resource_forecast']['confirmation_resources']
                forecast=dict(h_values=settings['resource_forecast']['h_values'],
                    measured_suite_seconds=max(_retained_case_time(config,store)/1e9/count,1e-9),
                    measured_suite_bytes=max(suite_bytes/count,1),measured_peak_rss_bytes=_whole_peak(),
                    fixed_seconds=(calibration['elapsed_ns']+analysis_ns)/1e9,
                    fixed_bytes=max(0,_storage_bytes(root)-suite_bytes),
                    **{name:target[name] for name in ('runtime_budget_seconds','storage_budget_bytes','memory_budget_bytes')})
                if paired['complete_pairs']==count:
                    remaining=dict(settings['bootstrap_calibration_budget'])
                    remaining['max_resamples']-=calibration_resamples
                    remaining['max_wall_seconds']=max(1e-9,remaining['max_wall_seconds']-analysis_ns/1e9)
                    pilot=calibrate_pilot(np.asarray(paired['differences']),h=settings['h'],criterion=criterion,
                        rng_spec=dict(run_id=config['run_id'],replication_id=config['replication_id'],phase='pilot',suite_id=0,
                                      stratum_id=0,data_repetition_id=0,stream_id=0),
                        budget=remaining,resource_forecast=forecast)
                    calibration_resamples+=pilot['bootstrap_resamples']
                else:
                    pilot=dict(schema_version=1,h=settings['h'],sd=None,sd_upper=None,degenerate=False,used_suites=count,
                        available_suites=count,sd_precision_satisfied=False,sd_precision_criterion=criterion,sd_history=[],
                        planning_status='missing_or_failed_primary_rows',required_n=None,precision_compute_curve=[],
                        resource_forecast=forecast,bootstrap_resamples=0,precision_simulation=None,
                        interpretation='planned primary failures retained; calibration unresolved')
                analysis_ns+=perf_counter_ns()-segment
                if not selection['distinct_candidate']:
                    pilot.update(planning_status='no_distinct_candidate',sd_upper=0.);break
                if pilot['sd_precision_satisfied'] or count==criterion['max_suites'] or paired['complete_pairs']!=count:break
                if (calibration_resamples>=settings['bootstrap_calibration_budget']['max_resamples'] or
                    analysis_ns/1e9>=settings['bootstrap_calibration_budget']['max_wall_seconds']):break
                # Expand only for the prospectively recorded SD criterion, never effect sign.
                if historical_ns+perf_counter_ns()-started>config['resources']['runtime_budget_seconds']*1e9:break
                count=min(criterion['max_suites'],2*count)
            segment=perf_counter_ns()
            pilot.update(config_hash=digest(config),selection_artifact_hash=settings['selection']['sha256'],
                suite_ids=used,paired_summary=paired,paired_summary_hash=digest(paired),distinct_candidate=selection['distinct_candidate'],
                no_comparison_reason=selection['no_comparison_reason'],pilot_config=config,calibration_resamples_actual=calibration_resamples)
            save_checkpoint(path,dict(schema_version=1,provenance=provenance,pilot=pilot),{})
            artifact_hash=file_hash(path);peak=_whole_peak();admission=_memory_admission(config,evidence['discovery'])
            cost=dict(schema_version=1,elapsed_ns=analysis_ns+perf_counter_ns()-segment,boundary=PILOT_COST_BOUNDARY,
                whole_run_peak_rss_bytes=peak,memory_admission=admission,memory_budget_satisfied=peak<=admission['allowance_bytes'],
                pilot_artifact_hash=artifact_hash)
            save_checkpoint(root/'pilot-cost.json',dict(schema_version=1,provenance=provenance,pilot_cost=cost),{})
        manifest=store.recover();prior_failure=_resource_failure(store)
        admission_reused=(root/'pilot-admission.json').exists()
        gate,invocation_ns,accounted_ns,within_runtime=_complete_admission(config,store,calibration,evidence['discovery'],cost,
                                                                         prior_failure,started,historical_ns)
        admission=_publish_completed_admission(config,store,'pilot',path,gate,accounted_ns,within_runtime,calibration['elapsed_ns'])
        passed=gate['status']=='passed' and pilot['planning_status'] in ('feasible','no_distinct_candidate')
        return dict(schema_version=1,phase='pilot',execution_scope=config['execution_scope'],protected_data_consumed=False,passed=passed,
            completed_suites=manifest['completed_suites'],planned_maximum_suites=len(config['suite_ids']),pilot=pilot,
            pilot_artifact=str(path),pilot_artifact_hash=file_hash(path),pilot_stage_resources=cost,
            retained_pilot_stage_ns=cost['elapsed_ns'],provenance=provenance,provenance_evidence=evidence_path,
            total_invocation_ns=invocation_ns,accounted_experiment_ns=accounted_ns,runtime_budget_satisfied=within_runtime,
            retained_calibration_ns=calibration['elapsed_ns'],retained_case_processing_ns=_retained_case_time(config,store),
            prior_resource_failure=prior_failure,resource_gate=gate,
            completed_admission=admission,completed_admission_artifact=str(root/'pilot-admission.json'),
            completed_admission_hash=file_hash(root/'pilot-admission.json'),admission_boundary=ADMISSION_BOUNDARY,
            completed_admission_reused=admission_reused,resource_gate_scope='archived_completed_experiment_admission',
            invocation_cost_scope='current invocation observation; excluded from archived experiment accounting on completed-admission reuse',
            recovery_cost_limit='uncheckpointed interrupted work unavailable; stage excludes evidence publication; overlapping totals must not be summed')


def verify_theory(config:JsonObject)->JsonObject:
    from .validation import verify_theory as verify
    return verify(validate_config(config))


def validate_harness(config:JsonObject)->JsonObject:
    from .validation import validate_harness as verify
    return verify(validate_config(config))


def baseline_checks(config:JsonObject)->JsonObject:
    from .validation import baseline_checks as verify
    return verify(validate_config(config))


def run_twins(task, config, store):
    """Lazy paired-training export; config is an immutable strict TwinRequest."""
    from .trajectories import run_twins as implementation
    return implementation(task, config, store)


RESULTS_FIRST_ADMISSION_BOUNDARY = ('observed nonoverlapping invocation and retained-prior-work segments through primary/cost/suite publication; '
    'excludes operation-observation and terminal admission preparation/publication/verification; uncheckpointed interrupted work is unknown')


def _final_resources_results_first(config,root,calibration,discovery,stage_cost,prior_failure):
    from .resource_provision import active_resource_provision,_require_resource_provision_v2,observe_resources,source_manifest
    from .provenance import digest
    if prior_failure is not None:raise IntegrityError('cannot reinterpret a capped resource failure as results-first')
    ref=active_resource_provision(config);provision=_require_resource_provision_v2(ref,config=config)
    if provision['source_tree_hash']!=digest(source_manifest()):raise IntegrityError('resource provision source drift')
    observations=observe_resources(provision)
    allowance=min(provision['memory']['allowance_bytes'],calibration['memory_admission']['allowance_bytes'],_memory_admission(config,discovery)['allowance_bytes'])
    current=_whole_peak();peak=max(current,observations['whole_run_peak_rss_bytes'])
    if stage_cost is not None:
        allowance=min(allowance,stage_cost['memory_admission']['allowance_bytes']);peak=max(peak,stage_cost['whole_run_peak_rss_bytes'])
    memory=peak<=allowance;storage=observations['storage_satisfied']
    reasons=[]
    if not memory:reasons.append('observed RSS exceeds measured memory allowance')
    if not storage:reasons.append('observed storage exceeds provision or live free headroom')
    return dict(schema_version=2,status='resource_blocked' if reasons else 'passed',failure_code='RESOURCE_BLOCKED' if reasons else None,
        failure_reason='; '.join(reasons) or None,execution_policy=config['execution_policy'],resource_provision=ref,
        memory_satisfied=memory,storage_satisfied=storage,accounting_complete=False,
        memory_allowance_bytes=allowance,whole_run_peak_rss_bytes=peak,current_process_peak_rss_bytes=current,
        filesystems=observations['filesystems'])


def _validate_resource_gate_results_first(gate,config,*,cost=None):
    from .resource_provision import validate_resource_provision, _integer
    fields={'schema_version','status','failure_code','failure_reason','execution_policy','resource_provision','memory_satisfied',
        'storage_satisfied','accounting_complete','memory_allowance_bytes','whole_run_peak_rss_bytes','current_process_peak_rss_bytes','filesystems'}
    if not isinstance(gate,dict) or set(gate)!=fields or type(gate['schema_version']) is not int or gate['schema_version']!=2:raise ValueError('new resource gate schema')
    validate_execution_policy(gate['execution_policy'])
    if gate['execution_policy']!=config['execution_policy'] or gate['accounting_complete'] is not False:raise ValueError('resource accounting/policy')
    provision=validate_resource_provision(gate['resource_provision'],config=config)
    for name in ('memory_allowance_bytes','whole_run_peak_rss_bytes','current_process_peak_rss_bytes'):_integer(gate[name],name,minimum=1)
    if gate['memory_allowance_bytes']>provision['memory']['allowance_bytes'] or gate['whole_run_peak_rss_bytes']<gate['current_process_peak_rss_bytes']:raise ValueError('memory observations inconsistent')
    if cost is not None and (gate['memory_allowance_bytes']>cost['memory_admission']['allowance_bytes'] or gate['whole_run_peak_rss_bytes']<cost['whole_run_peak_rss_bytes']):raise ValueError('stage memory omitted')
    if not isinstance(gate['filesystems'],list) or len(gate['filesystems'])!=len(provision['filesystems']):raise ValueError('filesystem coverage')
    for observation,fs in zip(gate['filesystems'],provision['filesystems']):
        if set(observation)!={'device','occupied_bytes','free_bytes','remaining_planned_bytes','storage_satisfied'}:raise ValueError('filesystem observation schema')
        for name in ('device','occupied_bytes','free_bytes','remaining_planned_bytes'):_integer(observation[name],name)
        used=observation['occupied_bytes'];remaining=max(0,fs['planned_growth_bytes']-max(0,used-fs['occupied_bytes']))
        satisfied=used<=fs['envelope_bytes'] and observation['free_bytes']>=remaining+fs['free_bytes']-fs['permitted_growth_bytes']
        if observation['device']!=fs['device'] or observation['remaining_planned_bytes']!=remaining or type(observation['storage_satisfied']) is not bool or observation['storage_satisfied']!=satisfied:raise ValueError('filesystem outcome inconsistent')
    memory=gate['whole_run_peak_rss_bytes']<=gate['memory_allowance_bytes'];storage=all(o['storage_satisfied'] for o in gate['filesystems'])
    if type(gate['memory_satisfied']) is not bool or gate['memory_satisfied']!=memory or type(gate['storage_satisfied']) is not bool or gate['storage_satisfied']!=storage:raise ValueError('resource outcome inconsistent')
    reasons=[]
    if not memory:reasons.append('observed RSS exceeds measured memory allowance')
    if not storage:reasons.append('observed storage exceeds provision or live free headroom')
    if (gate['status'],gate['failure_code'],gate['failure_reason'])!=('resource_blocked' if reasons else 'passed','RESOURCE_BLOCKED' if reasons else None,'; '.join(reasons) or None):raise ValueError('resource status inconsistent')
    return provision


def _complete_admission_results_first(config,store,calibration,discovery,stage_cost,prior_failure,started,historical_ns,*,stage=None):
    from .provenance import digest
    stage=stage or {'development':'selection','pilot':'pilot','confirmatory':'confirmation'}[config['phase']]
    if stage not in ('selection','pilot','confirmation','frontier','stress'):raise ValueError('unknown field operation stage')
    path=store.root/f'{stage}-operation.json'
    if path.exists():raise IntegrityError('unsealed field operation observation; terminal tail is unknown')
    gate=_final_resources_results_first(config,store.root,calibration,discovery,stage_cost,prior_failure)
    invocation=perf_counter_ns()-started
    for value in (invocation,historical_ns):
        if type(value) is not int or value<0:raise ValueError('invalid observed operation duration')
    raw=dict(schema_version=2,stage=stage,configuration_hash=digest(config),source_tree_hash=store.provenance['source_tree_hash'],
        execution_policy=config['execution_policy'],resource_provision=gate['resource_provision'],resource_gate=gate,
        segments=[dict(name='retained_prior_work',elapsed_ns=historical_ns),dict(name='current_invocation',elapsed_ns=invocation)],
        observed_elapsed_ns=historical_ns+invocation,accounting_complete=False,boundary=RESULTS_FIRST_ADMISSION_BOUNDARY)
    save_checkpoint(path,dict(schema_version=1,provenance=store.provenance,operation=raw),{})
    return gate,invocation,historical_ns+invocation,None


def _publish_admission_results_first(config,store,stage,artifact_path,gate,accounted_ns,calibration_ns):
    from .resource_provision import _reference, InventoryResourceError
    outcome=dict(schema_version=2,stage=stage,config=config,execution_policy=config['execution_policy'],resource_provision=gate['resource_provision'],
        artifact_hash=file_hash(artifact_path),cost_hash=file_hash(store.root/f'{stage}-cost.json'),resource_gate=gate,
        operation_journal=_reference(store.root/f'{stage}-operation.json'),accounted_experiment_ns=accounted_ns,
        retained_case_processing_ns=_retained_case_time(config,store),retained_calibration_ns=calibration_ns,
        accounting_complete=False,boundary=RESULTS_FIRST_ADMISSION_BOUNDARY)
    # The terminal bookkeeping receipt is deliberately excluded from its own
    # clock. Keep its byte footprint bounded, without a fictitious time reserve.
    from .provenance import canonical
    if len(canonical(outcome))>65536:raise GateError('terminal field admission exceeds 64KiB')
    try:_read_completed_admission_results_first(store,stage,artifact_path,outcome)
    except InventoryResourceError as error:raise GateError(str(error)) from error
    _admit_terminal_field_receipt(config,store,outcome,gate)
    save_checkpoint(store.root/f'{stage}-admission.json',dict(schema_version=1,provenance=store.provenance,completed_admission=outcome),{})
    return _completed_admission(store,stage,artifact_path)


def _read_completed_admission_results_first(store,stage,artifact_path,outcome):
    from .provenance import digest
    from .resource_provision import _read_reference,_integer
    names={'schema_version','stage','config','execution_policy','resource_provision','artifact_hash','cost_hash','resource_gate',
        'operation_journal','accounted_experiment_ns','retained_case_processing_ns','retained_calibration_ns','accounting_complete','boundary'}
    if set(outcome)!=names or type(outcome['schema_version']) is not int or outcome['schema_version']!=2:raise ValueError('new admission schema')
    config=validate_config(outcome['config'],expected_phase={'selection':'development','pilot':'pilot','confirmation':'confirmatory'}[stage])
    if policy_for_config(config).wall_clock_termination:raise ValueError('new admission cannot wrap capped config')
    if outcome['stage']!=stage or digest(config)!=store.provenance['configuration_hash'] or Path(config['artifact_root']).resolve()!=store.root.resolve():raise ValueError('admission configuration binding')
    validate_execution_policy(outcome['execution_policy'])
    if outcome['execution_policy']!=config['execution_policy'] or outcome['boundary']!=RESULTS_FIRST_ADMISSION_BOUNDARY or outcome['accounting_complete'] is not False:raise ValueError('admission policy/accounting boundary')
    if outcome['artifact_hash']!=file_hash(artifact_path) or outcome['cost_hash']!=file_hash(store.root/f'{stage}-cost.json'):raise ValueError('admission artifact/cost binding')
    cost=_stage_cost(store,artifact_path,stage,_stage_boundary(stage));gate=outcome['resource_gate']
    if stage=='selection':
        from .tuning import validate_results_first_selection
        primary,arrays=load_checkpoint(artifact_path,store.provenance)
        if arrays or set(primary)!={'schema_version','provenance','selection'}:raise ValueError('selection checkpoint schema')
        validate_results_first_selection(primary['selection'],config['selection']['tau_tune'])
    provision=_validate_resource_gate_results_first(gate,config,cost=cost)
    if outcome['resource_provision']!=gate['resource_provision'] or provision['source_tree_hash']!=store.provenance['source_tree_hash']:raise ValueError('admission source/provision binding')
    _read_field_operation_journal(store,config,stage,outcome)
    for name in ('retained_case_processing_ns','retained_calibration_ns'):_integer(outcome[name],name)
    if outcome['accounted_experiment_ns']<cost['elapsed_ns']+outcome['retained_case_processing_ns']+outcome['retained_calibration_ns']:raise ValueError('observed elapsed omits retained work')
    if outcome['retained_case_processing_ns']!=_retained_case_time(config,store):raise ValueError('retained case accounting changed')
    return outcome


def _read_field_operation_journal(store,config,stage,outcome):
    from .provenance import digest
    from .resource_provision import _read_reference,_integer
    journal=outcome['operation_journal'];_read_reference(journal)
    if Path(journal['path'])!=store.root/f'{stage}-operation.json':raise ValueError('operation journal path')
    state,arrays=load_checkpoint(Path(journal['path']),store.provenance)
    if arrays or set(state)!={'schema_version','provenance','operation'}:raise ValueError('operation journal schema')
    raw=state['operation']
    fields={'schema_version','stage','configuration_hash','source_tree_hash','execution_policy','resource_provision','resource_gate','segments','observed_elapsed_ns','accounting_complete','boundary'}
    if set(raw)!=fields or type(raw['schema_version']) is not int or raw['schema_version']!=2:raise ValueError('operation schema')
    validate_execution_policy(raw['execution_policy'])
    if raw['accounting_complete'] is not False:raise ValueError('raw accounting flag type/value')
    for name in ('stage','execution_policy','resource_provision','resource_gate','accounting_complete','boundary'):
        if raw[name]!=outcome[name]:raise ValueError('raw resource observation mismatch')
    if raw['configuration_hash']!=digest(config) or raw['source_tree_hash']!=store.provenance['source_tree_hash']:raise ValueError('raw identity mismatch')
    segments=raw['segments']
    if not isinstance(segments,list) or len(segments)!=2:raise ValueError('operation segment coverage')
    for segment,name in zip(segments,('retained_prior_work','current_invocation')):
        if set(segment)!={'name','elapsed_ns'} or segment['name']!=name:raise ValueError('operation segment schema')
        _integer(segment['elapsed_ns'],'segment elapsed')
    _integer(outcome['accounted_experiment_ns'],'accounted experiment elapsed')
    _integer(raw['observed_elapsed_ns'],'observed elapsed')
    if outcome['accounted_experiment_ns']!=raw['observed_elapsed_ns'] or raw['observed_elapsed_ns']!=sum(s['elapsed_ns'] for s in segments):raise ValueError('operation elapsed mismatch')
    return raw


def _field_resource_result(config,gate,within_runtime):
    if policy_for_config(config).wall_clock_termination:
        return dict(runtime_budget_satisfied=within_runtime,memory_budget_satisfied=gate['memory_budget_satisfied'],storage_budget_satisfied=gate['storage_budget_satisfied'])
    _validate_resource_gate_results_first(gate,config)
    return dict(execution_policy=config['execution_policy'],memory_satisfied=gate['memory_satisfied'],storage_satisfied=gate['storage_satisfied'],accounting_complete=False)


def _admit_terminal_field_receipt(config,store,outcome,gate):
    """Prospective bounded terminal bytes, checked after substantial publication."""
    from .provenance import canonical
    from .resource_provision import _require_resource_provision_v2,observe_resources
    # Leave room inside the 64KiB bound for the checkpoint/provenance envelope.
    if len(canonical(outcome))+len(canonical(store.provenance))+4096>65536:raise GateError('terminal field receipt exceeds 64KiB')
    try:
        provision=_require_resource_provision_v2(gate['resource_provision'],config=config,live=True)
        observation=observe_resources(provision)
    except ValueError as error:raise GateError(str(error)) from error
    if max(_whole_peak(),observation['whole_run_peak_rss_bytes'])>gate['memory_allowance_bytes']:raise GateError('terminal receipt RSS exceeds allowance')
    device=store.root.stat().st_dev
    fs=next(f for f in provision['filesystems'] if f['device']==device)
    current=next(f for f in observation['filesystems'] if f['device']==device)
    if (current['occupied_bytes']+65536>fs['envelope_bytes'] or
        current['free_bytes']<65536+fs['free_bytes']-fs['permitted_growth_bytes']):raise GateError('terminal receipt lacks physical storage reserve')


def _field_operation_admission(config,store,stage,gate,accounted_ns):
    from .resource_provision import _reference
    outcome=dict(schema_version=2,stage=stage,execution_policy=config['execution_policy'],resource_provision=gate['resource_provision'],
        resource_gate=gate,operation_journal=_reference(store.root/f'{stage}-operation.json'),accounted_experiment_ns=accounted_ns,
        accounting_complete=False,boundary=RESULTS_FIRST_ADMISSION_BOUNDARY)
    _read_field_operation_admission(config,store,stage,outcome)
    return outcome


def _read_field_operation_admission(config,store,stage,outcome):
    from .provenance import digest
    names={'schema_version','stage','execution_policy','resource_provision','resource_gate','operation_journal','accounted_experiment_ns','accounting_complete','boundary'}
    if not isinstance(outcome,dict) or set(outcome)!=names or type(outcome['schema_version']) is not int or outcome['schema_version']!=2:raise ValueError('field operation admission schema')
    if policy_for_config(config).wall_clock_termination or digest(config)!=store.provenance['configuration_hash']:raise ValueError('new operation config mismatch')
    validate_execution_policy(outcome['execution_policy'])
    if outcome['stage']!=stage or outcome['execution_policy']!=config['execution_policy'] or outcome['accounting_complete'] is not False or outcome['boundary']!=RESULTS_FIRST_ADMISSION_BOUNDARY:raise ValueError('operation policy/accounting mismatch')
    gate=outcome['resource_gate'];provision=_validate_resource_gate_results_first(gate,config)
    if outcome['resource_provision']!=gate['resource_provision'] or provision['source_tree_hash']!=store.provenance['source_tree_hash']:raise ValueError('operation provision/source mismatch')
    _read_field_operation_journal(store,config,stage,outcome)
    return outcome
