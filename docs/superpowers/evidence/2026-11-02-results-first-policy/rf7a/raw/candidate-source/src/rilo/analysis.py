"""Fixed suite-level paired inference, pilot precision and immutable protocols.

Intervals are approximate population intervals. Bootstrap MC precision describes
computation only; empirical degeneracy cannot certify population certainty.
"""
import copy
from collections import defaultdict
import math
from pathlib import Path
import re
from time import perf_counter
from types import SimpleNamespace

import numpy as np
from scipy.stats import t

from .artifacts import (SuiteKey, RowKey, SuiteStore, IntegrityError, load_checkpoint,
                        _atomic_write, _locked)
from .circuits import Array, JsonObject
from .configuration import fields, positive, validate_config, strata
from .generators import child_rng, _seed_word
from .metrics import aggregate_suite, ROW_KEY_FIELDS
from .provenance import canonical, digest, file_hash, build_provenance
from .rules import MethodConfig
from .tuning import equivalent_rules
from .execution_policy import validate_execution_policy, field_bootstrap_budget, require_execution_supported

HASH_KEYS={'source_tree_hash','configuration_hash','generator_hash','dependencies_hash','environment_hash'}
FAILURE_POLICY='retain_all_planned_rows_block_unqualified_comparison_v1'
PILOT_FIELDS={'schema_version','h','sd','sd_upper','degenerate','used_suites','available_suites','sd_precision_satisfied',
    'sd_precision_criterion','sd_history','planning_status','required_n','precision_compute_curve','resource_forecast',
    'bootstrap_resamples','precision_simulation','interpretation','config_hash','selection_artifact_hash','suite_ids',
    'paired_summary','paired_summary_hash','distinct_candidate','no_comparison_reason','pilot_config','calibration_resamples_actual'}
PROTOCOL_FIELDS={'schema_version','protocol_scope','state','freeze_hash','config','provenance','source_revision',
    'selection','primary','planned_n','h','sd_upper','sd_precision_criterion','pilot','planning_status',
    'tau_tune','missing_failure_policy','confidence','interval_type','bootstrap','expected_row_keys','resource_evidence'}


def _differences(values):
    a=np.asarray(values)
    if a.dtype.kind not in 'fi' or a.ndim!=1 or len(a)<2:
        raise ValueError('at least two one-dimensional finite suite differences are required')
    a=a.astype(np.float64)
    if not np.isfinite(a).all(): raise ValueError('nonfinite suite differences')
    return a


def _moments(a):
    """Scale before squaring, and distinguish exact equality from lost variance."""
    scale=float(np.max(np.abs(a)))
    if scale==0: return 0.,0.,True
    scaled=a/scale
    mean=math.fsum(float(v)/len(a) for v in scaled)*scale
    degenerate=bool(np.all(a==a[0]))
    sd=0. if degenerate else float(np.std(scaled,ddof=1))*scale
    if not math.isfinite(mean) or not math.isfinite(sd) or (not degenerate and sd==0):
        raise ValueError('NUMERICAL_UNRESOLVED: suite variance outside float64 resolution')
    return mean,sd,degenerate


def paired_interval(differences:Array,confidence:float=.95)->JsonObject:
    a=_differences(differences)
    positive(confidence,'confidence')
    if confidence>=1: raise ValueError('confidence must be below one')
    mean,sd,degenerate=_moments(a)
    half=float(t.ppf((1+confidence)/2,len(a)-1))*(sd/math.sqrt(len(a)))
    if not all(math.isfinite(x) for x in (half,mean-half,mean+half)) or (not degenerate and half==0):
        raise ValueError('NUMERICAL_UNRESOLVED: interval outside float64 resolution')
    return dict(n=len(a),mean=mean,sd=sd,half_width=half,lower=mean-half,upper=mean+half,
                confidence=float(confidence),degenerate=degenerate,interval_type='paired_student_t')


def choose_suite_count(sd_upper:float,h:float,*,minimum:int=2)->int:
    positive(sd_upper,'upper SD',zero=True);positive(h,'h');positive(minimum,'minimum',integer=True)
    limit=2**32-1
    if minimum<2 or minimum>limit: raise ValueError('minimum must be in [2,2**32)')
    if sd_upper==0:return minimum
    # Seed IDs bound the design; reject impossible precision before iteration.
    if math.log(sd_upper)-math.log(h)>math.log(math.sqrt(limit)/1.96):
        raise ValueError('precision requires more than the available suite seed IDs')
    ratio=sd_upper/h
    start=max(minimum,int(math.ceil((1.96*ratio)**2)))
    def fits(n):return float(t.ppf(.975,n-1))*(sd_upper/math.sqrt(n))<=h
    low=minimum-1;high=min(start,limit)
    while not fits(high):
        low=high
        if high==limit:raise ValueError('precision exceeds available suite seed IDs')
        high=min(limit,2*high)
    while high-low>1:
        middle=(low+high)//2
        if fits(middle):high=middle
        else:low=middle
    return high


def validate_rng_spec(spec):
    fields(spec,{'run_id','replication_id','phase','suite_id','stratum_id','data_repetition_id','stream_id'},'bootstrap RNG specification')
    if spec['phase'] not in ('development','pilot','confirmatory','stress','trajectories'):raise ValueError('unknown bootstrap data phase')
    for name,value in spec.items():
        if name!='phase':_seed_word(value,name)


def validate_bootstrap_budget(budget):
    if isinstance(budget,dict) and 'completion_policy' in budget:
        from .trajectory_config import _closed
        _closed(budget,field_bootstrap_budget(),'bootstrap budget')
        return
    fields(budget,{'batch_resamples','min_batches','max_batches','max_resamples','max_wall_seconds','max_memory_bytes'},'bootstrap budget')
    for name in ('batch_resamples','min_batches','max_batches','max_resamples','max_memory_bytes'):positive(budget[name],name,integer=True)
    positive(budget['max_wall_seconds'],'bootstrap runtime')
    if budget['min_batches']<3 or budget['max_batches']<budget['min_batches'] or budget['max_resamples']>=2**32:
        raise ValueError('bootstrap requires at least three independent batches and bounded repetition IDs')


def bootstrap_interval(differences:Array,*,rng_spec:JsonObject,h:float,budget:JsonObject,
                       samples_sink=None)->JsonObject:
    if isinstance(budget,dict) and 'completion_policy' in budget:
        validate_bootstrap_budget(budget)
        raise ValueError('results-first bootstrap is closed pending RF7 integration')
    a=_differences(differences);validate_rng_spec(rng_spec);validate_bootstrap_budget(budget);positive(h,'h')
    _,_,degenerate=_moments(a)
    started=perf_counter();means=[];batches=[];mc=[None,None];reason=None
    scale=max(float(np.max(np.abs(a))),1e-300);scaled=a/scale
    for batch in range(budget['max_batches']):
        size=budget['batch_resamples']
        if len(means)+size>budget['max_resamples']:reason='resample_budget';break
        # Includes input, draw/index scratch, pooled samples and batch endpoints.
        if 32*len(a)+32*(len(means)+size)+64*(batch+1)>budget['max_memory_bytes']:reason='memory_budget';break
        block=[]
        for _ in range(size):
            if perf_counter()-started>=budget['max_wall_seconds']:reason='runtime_budget';break
            repetition=len(means)+len(block)
            rng,_=child_rng('bootstrap',**rng_spec,repetition_id=repetition)
            draw=scaled[rng.integers(0,len(a),size=len(a))]
            block.append(float(np.mean(draw))*scale)
        means.extend(block)
        if len(block)!=size:break
        batches.append(np.quantile(block,[.025,.975]).tolist())
        if len(batches)>=budget['min_batches']:
            mc=[_moments(np.asarray([row[k] for row in batches]))[1]/math.sqrt(len(batches)) for k in (0,1)]
            if all(x<h/10 for x in mc):break
    endpoints=np.quantile(means,[.025,.975]).tolist() if means else [None,None]
    satisfied=len(batches)>=budget['min_batches'] and all(x is not None and x<h/10 for x in mc)
    if samples_sink is not None:
        retained=np.array(means,dtype=np.float64);retained.setflags(write=False)
        samples_sink(retained)
    return dict(lower=endpoints[0],upper=endpoints[1],confidence=.95,interval_type='percentile_bootstrap',
        n=len(a),degenerate=degenerate,resampling_unit='whole_paired_suite',resamples=len(means),batches=len(batches),
        batch_endpoints=batches,endpoint_mc_se=mc,endpoint_mc_target=h/10,mc_precision_satisfied=satisfied,
        mc_estimator='independent_batch_endpoint_sample_sd_over_sqrt_batches_approximation',
        status='resolved' if satisfied else 'mc_precision_unresolved',resource_reason=None if satisfied else reason or 'batch_budget',
        rng_spec=copy.deepcopy(rng_spec),repetition_range=[0,len(means)-1] if means else None)


class _EndpointMoments:
    """Two scaled Welford accumulators; state does not grow with batch count."""
    def __init__(self):
        self.count=0;self.scale=np.zeros(2);self.mean=np.zeros(2);self.m2=np.zeros(2)
        self.minimum=np.full(2,np.inf);self.maximum=np.full(2,-np.inf)
    def add(self,values):
        self.count+=1
        for k,x in enumerate(values):
            self.minimum[k]=min(self.minimum[k],x);self.maximum[k]=max(self.maximum[k],x)
            if abs(x)>self.scale[k]:
                factor=self.scale[k]/abs(x);self.mean[k]*=factor;self.m2[k]*=factor*factor;self.scale[k]=abs(x)
            scaled=x/self.scale[k] if self.scale[k] else 0.
            delta=scaled-self.mean[k];self.mean[k]+=delta/self.count
            self.m2[k]+=delta*(scaled-self.mean[k])
    def standard_errors(self):
        if self.count<2:return [None,None]
        result=[math.sqrt(max(float(v),0.)/(self.count-1)/self.count)*float(s) for v,s in zip(self.m2,self.scale)]
        if not all(math.isfinite(x) for x in result) or any(result[k]==0 and self.minimum[k]!=self.maximum[k] for k in (0,1)):
            raise ValueError('NUMERICAL_UNRESOLVED: endpoint MC moments')
        return result


def bootstrap_interval_results_first(differences,*,rng_spec:dict,h:float,
    samples,batch_resamples:int,min_batches:int=4,boundary=None)->dict:
    """Complete whole independent batches until both endpoint MC errors resolve.

    The owner supplies physical-resource boundaries. No elapsed, sign, pooled
    interval or materiality observation enters the stopping predicate.
    """
    from .bootstrap_samples import BootstrapSamples
    if type(samples) is not BootstrapSamples:raise TypeError('owned BootstrapSamples required')
    validate_rng_spec(rng_spec);positive(h,'h')
    positive(batch_resamples,'batch resamples',integer=True);positive(min_batches,'minimum batches',integer=True)
    if min_batches<4:raise ValueError('results-first bootstrap requires minimum four batches')
    if samples.identity['rng_spec']!=rng_spec:raise IntegrityError('bootstrap RNG identity mismatch')
    if samples.batches or samples._sealed or samples._pending is not None:raise IntegrityError('bootstrap helper requires a fresh closed-start operation')
    # Inspect shape before coercing: no unbounded conversion/index/draw scratch.
    if not isinstance(differences,np.ndarray) or differences.ndim!=1:raise ValueError('bounded one-dimensional input array required')
    working=40*len(differences)+48*batch_resamples+32768
    if working>samples.memory_bytes:raise MemoryError('bootstrap input/index/draw scratch exceeds working allowance')
    samples.working_bytes=max(samples.working_bytes,working)
    samples._boundary=boundary
    a=_differences(differences);_,_,degenerate=_moments(a)
    scale=max(float(np.max(np.abs(a))),1e-300);scaled=a/scale
    moments=_EndpointMoments()
    def check(label):
        if boundary is not None:boundary(label)
    while True:
        check('bootstrap_batch_begin')
        start=samples.count
        token=samples.begin_batch(samples.identity,start,count=batch_resamples)
        block=np.empty(batch_resamples,dtype=np.float64)
        for offset in range(batch_resamples):
            rng,_=child_rng('bootstrap',**rng_spec,repetition_id=start+offset)
            draw=scaled[rng.integers(0,len(a),size=len(a))]
            block[offset]=float(np.mean(draw))*scale
        check('bootstrap_batch_publication')
        ref=samples.append_batch(block,repetition_start=start)
        samples.commit_batch(token,ref)
        moments.add(np.quantile(block,[.025,.975]))
        mc=moments.standard_errors()
        if samples.batches>=min_batches and all(x<h/10 for x in mc):break
    del block,draw
    check('bootstrap_pooled_percentiles')
    endpoints=samples.percentiles((.025,.975))
    check('bootstrap_sample_seal')
    ref=samples.seal()
    return dict(schema_version=2,lower=endpoints[0],upper=endpoints[1],confidence=.95,interval_type='percentile_bootstrap',
        n=len(a),degenerate=degenerate,resampling_unit='whole_paired_suite',resamples=samples.count,batches=samples.batches,
        samples=ref,endpoint_mc_se=mc,endpoint_mc_target=h/10,mc_precision_satisfied=True,
        mc_estimator='independent_batch_endpoint_sample_sd_over_sqrt_batches_approximation',
        status='resolved',resource_reason=None,rng_spec=copy.deepcopy(rng_spec),repetition_range=[0,samples.count-1])


def field_bootstrap_interval(differences,*,rng_spec,h,budget,samples=None,boundary=None):
    """Explicit field policy dispatch; the old capped algorithm remains exact."""
    validate_bootstrap_budget(budget)
    if 'completion_policy' not in budget:
        if samples is not None:raise ValueError('legacy field bootstrap uses its historical sample sink')
        return bootstrap_interval(differences,rng_spec=rng_spec,h=h,budget=budget)
    return bootstrap_interval_results_first(differences,rng_spec=rng_spec,h=h,samples=samples,
        batch_resamples=budget['batch_resamples'],min_batches=budget['min_batches'],boundary=boundary)


def validate_sd_criterion(criterion):
    fields(criterion,{'initial_suites','max_suites','relative_half_width','confidence','sd_resamples','stream_id'},'SD precision criterion')
    for name in ('initial_suites','max_suites','sd_resamples'):positive(criterion[name],name,integer=True)
    positive(criterion['relative_half_width'],'relative SD half-width');_seed_word(criterion['stream_id'],'SD stream')
    if criterion['initial_suites']<2 or criterion['max_suites']<criterion['initial_suites'] or criterion['confidence']!=.95:
        raise ValueError('SD criterion requires at least two initial suites and 95% bootstrap bounds')
    _seed_word(criterion['max_suites'],'maximum pilot suites')
    _seed_word(criterion['stream_id']+1,'pilot simulation stream')


def validate_forecast(forecast):
    fields(forecast,{'h_values','measured_suite_seconds','measured_suite_bytes','measured_peak_rss_bytes',
        'fixed_seconds','fixed_bytes','runtime_budget_seconds','storage_budget_bytes','memory_budget_bytes'},'resource forecast')
    if not isinstance(forecast['h_values'],list) or not forecast['h_values']:raise ValueError('precision curve needs targets')
    for h in forecast['h_values']:positive(h,'curve h')
    for name in set(forecast)-{'h_values'}:positive(forecast[name],name,zero=name.startswith('fixed_'))


def calibrate_pilot(differences:Array,*,h:float,criterion:JsonObject,rng_spec:JsonObject,
                    budget:JsonObject,resource_forecast:JsonObject)->JsonObject:
    if isinstance(budget,dict) and 'completion_policy' in budget:
        validate_bootstrap_budget(budget)
        raise ValueError('results-first pilot calibration is closed pending RF7 integration')
    a=_differences(differences);positive(h,'pilot h');validate_sd_criterion(criterion)
    validate_rng_spec(rng_spec);validate_bootstrap_budget(budget);validate_forecast(resource_forecast)
    if rng_spec['phase']!='pilot':raise ValueError('SD calibration requires disjoint pilot RNG phase')
    started=perf_counter();history=[];total=0;upper=None;precision=False;sd=None;degenerate=False
    last=min(len(a),criterion['max_suites'])
    sizes=[];size=criterion['initial_suites']
    while size<=last:
        sizes.append(size)
        if size==last:break
        size=min(last,2*size)
    for n in sizes:
        sample=a[:n];_,sd,degenerate=_moments(sample);draws=[]
        scale=float(np.max(np.abs(sample))) or 1.
        for _ in range(criterion['sd_resamples']):
            if total>=budget['max_resamples'] or perf_counter()-started>=budget['max_wall_seconds'] or 32*n+32*(len(draws)+1)>budget['max_memory_bytes']:break
            spec=dict(rng_spec,stream_id=criterion['stream_id'],suite_id=n)
            rng,_=child_rng('bootstrap',**spec,repetition_id=total)
            draw=sample[rng.integers(0,n,size=n)]/scale
            draws.append(float(np.std(draw,ddof=1))*scale);total+=1
        complete=len(draws)==criterion['sd_resamples']
        bounds=np.quantile(draws,[.025,.975]).tolist() if draws else [None,None]
        upper=max(sd,bounds[1]) if complete else None
        relative=(bounds[1]-bounds[0])/(2*sd) if complete and sd>0 else None
        precision=complete and not degenerate and relative<=criterion['relative_half_width']
        history.append(dict(n=n,sd=sd,sd_interval=bounds,relative_half_width=relative,
                            sd_resamples=len(draws),precision_satisfied=precision))
        if precision or not complete:break
    curve=[];planning='sd_precision_unresolved';required=None
    if precision:
        for target in sorted(set(resource_forecast['h_values']+[h])):
            try:count=choose_suite_count(upper,target)
            except ValueError:
                curve.append(dict(h=target,required_n=None,forecast_seconds=None,forecast_bytes=None,feasible=False));continue
            seconds=resource_forecast['fixed_seconds']+count*resource_forecast['measured_suite_seconds']
            size=resource_forecast['fixed_bytes']+count*resource_forecast['measured_suite_bytes']
            feasible=seconds<=resource_forecast['runtime_budget_seconds'] and size<=resource_forecast['storage_budget_bytes'] and resource_forecast['measured_peak_rss_bytes']<=resource_forecast['memory_budget_bytes']
            curve.append(dict(h=target,required_n=count,forecast_seconds=seconds,forecast_bytes=size,feasible=feasible))
        chosen=next(row for row in curve if row['h']==h);required=chosen['required_n']
        planning='feasible' if chosen['feasible'] else 'resource_limited'
    simulation=dict(suite_count=required,requested=criterion['sd_resamples'],completed=0,
        fraction_half_width_at_most_h=None,empirical_mean_in_interval_fraction=None,
        population_coverage_guaranteed=False,status='unresolved')
    widths=[];covers=[]
    if precision and required is not None and 32*required<=budget['max_memory_bytes']:
        empirical_mean,_,_=_moments(a[:history[-1]['n']])
        for _ in range(criterion['sd_resamples']):
            if total>=budget['max_resamples'] or perf_counter()-started>=budget['max_wall_seconds']:break
            spec=dict(rng_spec,stream_id=criterion['stream_id']+1)
            rng,_=child_rng('bootstrap',**spec,repetition_id=total)
            draw=a[:history[-1]['n']][rng.integers(0,history[-1]['n'],size=required)]
            interval=paired_interval(draw)
            widths.append(interval['half_width']<=h)
            covers.append(interval['lower']<=empirical_mean<=interval['upper']);total+=1
        simulation.update(completed=len(widths),status='complete' if len(widths)==criterion['sd_resamples'] else 'resource_unresolved',
            fraction_half_width_at_most_h=sum(widths)/len(widths) if widths else None,
            empirical_mean_in_interval_fraction=sum(covers)/len(covers) if covers else None)
    return dict(schema_version=1,h=h,sd=sd,sd_upper=upper,degenerate=degenerate,used_suites=history[-1]['n'] if history else 0,
                available_suites=len(a),sd_precision_satisfied=precision,sd_precision_criterion=copy.deepcopy(criterion),
                sd_history=history,planning_status=planning,required_n=required,precision_compute_curve=curve,
                resource_forecast=copy.deepcopy(resource_forecast),bootstrap_resamples=total,precision_simulation=simulation,
                interpretation='pilot calibration only; empirical bootstrap does not establish population coverage or practical importance')


def _provenance(value):
    fields(value,{'schema_version'}|HASH_KEYS,'scientific provenance')
    if type(value['schema_version']) is not int or value['schema_version']!=1:raise ValueError('provenance version')
    for name in HASH_KEYS:
        if not isinstance(value[name],str) or not re.fullmatch('[0-9a-f]{64}',value[name]):raise ValueError(f'invalid {name}')


def _bound_artifact(binding,kind):
    fields(binding,{'artifact','sha256','provenance'},f'{kind} binding');_provenance(binding['provenance'])
    if not isinstance(binding['artifact'],str) or not binding['artifact'].strip():raise ValueError('artifact path required')
    path=Path(binding['artifact'])
    if not path.is_file() or path.is_symlink() or file_hash(path)!=binding['sha256']:raise ValueError(f'{kind} artifact missing or hash changed')
    state,arrays=load_checkpoint(path,binding['provenance'])
    fields(state,{'schema_version','provenance',kind},f'{kind} checkpoint')
    if arrays:raise ValueError(f'{kind} checkpoint unexpectedly contains arrays')
    return state[kind]


def stage_resource_binding(binding,stage):
    """Explicit draft input: exact completed upstream cost/admission/failure bytes."""
    if stage not in ('selection','pilot'):raise ValueError('unknown upstream resource stage')
    root=Path(binding['artifact']).parent
    paths={name:root/filename for name,filename in (
        ('cost_sha256',f'{stage}-cost.json'),('admission_sha256',f'{stage}-admission.json'),
        ('resource_failure_sha256','resource-failure.json'))}
    result={}
    for name,path in paths.items():
        if path.is_symlink():raise ValueError('resource evidence must not be a symlink')
        if not path.is_file():
            if name!='resource_failure_sha256':raise ValueError(f'{stage} lacks completed resource evidence')
            result[name]=None
        else:result[name]=file_hash(path)
    return result


def _bound_stage(binding,stage,evidence):
    # Use the runner's existing retained-stage and sticky-failure codecs.
    from .runner import _stage_cost, _resource_failure, _completed_admission, SELECTION_COST_BOUNDARY, PILOT_COST_BOUNDARY
    fields(evidence,{'cost_sha256','admission_sha256','resource_failure_sha256'},f'{stage} frozen resource evidence')
    if evidence!=stage_resource_binding(binding,stage):raise ValueError(f'{stage} frozen resource evidence drift')
    owner=SimpleNamespace(root=Path(binding['artifact']).parent,provenance=binding['provenance'])
    cost=_stage_cost(owner,Path(binding['artifact']),stage,
                     SELECTION_COST_BOUNDARY if stage=='selection' else PILOT_COST_BOUNDARY)
    failure=_resource_failure(owner)
    admission=_completed_admission(owner,stage,Path(binding['artifact']))
    return cost,failure,admission


def selection_binding(binding,methods):
    selection=_bound_artifact(binding,'selection')
    candidate=MethodConfig.from_json(selection['candidate']);comparator=MethodConfig.from_json(selection['comparator'])
    configured={m['method_id']:m for m in methods}
    if configured.get(candidate.method_id)!=candidate.to_json() or configured.get(comparator.method_id)!=comparator.to_json():
        raise ValueError('methods differ from explicitly bound development selection')
    identities=selection['case_identities']
    if not isinstance(identities,list) or not identities:raise ValueError('development case identities required')
    seen=set()
    for identity in identities:
        fields(identity,{'case_id','seed_material'},'development case identity')
        words=identity['seed_material']
        if not isinstance(words,list) or len(words)!=11:raise ValueError('full eleven-word development seed identity required')
        for word in words:_seed_word(word,'development seed word')
        if words[0]!=20261031 or words[1]!=1 or words[4]!=1 or words[7:]!=[0,0,0,0] or identity['case_id']!=f's{words[6]:03d}-d0':
            raise ValueError('selection artifact is not development-only base data')
        if tuple(words) in seen:raise ValueError('duplicate development seed identity')
        seen.add(tuple(words))
    distinct=not equivalent_rules(candidate,comparator)
    if type(selection['distinct_candidate']) is not bool or selection['distinct_candidate']!=distinct:raise ValueError('selection distinctness differs from coefficients')
    if not distinct and not selection['no_comparison_reason']:raise ValueError('no-candidate branch requires reason')
    return selection


def expected_row_keys(config):
    return [RowKey(config['run_id'],config['replication_id'],config['phase'],suite,
            f"s{s['stratum_id']:03d}-d0",method['method_id'],int(mass)).to_json()
            for suite in config['suite_ids'] for s in strata(config)
            for method in config['method_configs'] for mass in config['population']['mass_map']]


def _validate_protocol_contract(protocol):
    """Closed version/config/budget dispatch before discovery or artifact readers."""
    version=protocol.get('schema_version') if isinstance(protocol,dict) else None
    if type(version) is not int or version not in (1,2):raise ValueError('protocol version')
    new=version==2
    fields(protocol,PROTOCOL_FIELDS|({'execution_policy'} if new else set())|
           ({'replication'} if 'replication' in protocol else set()),'protocol')
    canonical(protocol)
    config=validate_config(protocol['config'],expected_phase='confirmatory')
    if config['schema_version']!=version:raise ValueError('protocol/config version mismatch')
    boot=protocol['bootstrap']
    fields(boot,{'rng_spec','budget','percentiles','endpoint_mc_target_fraction',
        'master_seed','namespace','bit_generator','seed_derivation'},'bootstrap policy')
    if new:
        policy=validate_execution_policy(protocol['execution_policy'])
        from .execution_policy import policy_for_config
        if policy_for_config(config)!=policy:raise ValueError('protocol/config policy mismatch')
        from .trajectory_config import _closed
        _closed(boot['budget'],field_bootstrap_budget(),'bootstrap budget')
    else:
        if isinstance(boot['budget'],dict) and 'completion_policy' in boot['budget']:
            raise ValueError('legacy protocol requires the original capped bootstrap shape')
        validate_bootstrap_budget(boot['budget'])
    return config


def _validate_protocol(protocol,*,sealed):
    config=_validate_protocol_contract(protocol)
    require_execution_supported(config)
    if protocol['state'] not in ('draft','sealed') or (sealed and protocol['state']!='sealed'):raise ValueError('sealed protocol required')
    if protocol['state']=='sealed':
        unsigned=copy.deepcopy(protocol);unsigned['freeze_hash']=None
        if protocol['freeze_hash']!=digest(unsigned):raise ValueError('freeze self-hash mismatch')
    elif protocol['freeze_hash'] is not None:raise ValueError('draft cannot carry a seal')
    _provenance(protocol['provenance'])
    if protocol['protocol_scope']=='production_main':
        if config['execution_scope']!='production' or config['population']['name']!='main_v1' or len(strata(config))!=270:
            raise ValueError('production freeze requires production scope and the full 270-stratum/810-cell main population')
    elif protocol['protocol_scope']!='exploratory_fixture' or config['execution_scope']!='exploratory':
        raise ValueError('temporary freezes require explicit exploratory_fixture scope')
    if protocol['provenance']['configuration_hash']!=digest(config):raise ValueError('configuration hash mismatch')
    if not isinstance(protocol['source_revision'],str) or not re.fullmatch('[0-9a-f]{40,64}',protocol['source_revision']):raise ValueError('source revision required')
    positive(protocol['planned_n'],'planned_n',integer=True)
    if protocol['planned_n']!=len(config['suite_ids']) or protocol['planned_n']<2:raise ValueError('fixed N differs from planned suite IDs')
    positive(protocol['h'],'h');positive(protocol['tau_tune'],'tau_tune')
    if protocol['sd_upper'] is not None:positive(protocol['sd_upper'],'upper pilot SD',zero=True)
    validate_sd_criterion(protocol['sd_precision_criterion'])
    primary=protocol['primary'];fields(primary,{'candidate_id','comparator_id','metric','independent_unit','distinct_candidate','no_comparison_reason'},'primary comparison')
    fields(protocol['resource_evidence'],{'selection','pilot'},'frozen upstream resource evidence')
    if primary['metric']!='suite_mean_r' or primary['independent_unit']!='suite_index' or type(primary['distinct_candidate']) is not bool:raise ValueError('invalid suite-level primary comparison')
    selection=selection_binding(protocol['selection'],config['method_configs'])
    selection_cost,selection_failure,selection_admission=_bound_stage(protocol['selection'],'selection',protocol['resource_evidence']['selection'])
    if any(primary[name]!=selection[key] for name,key in [('distinct_candidate','distinct_candidate'),('no_comparison_reason','no_comparison_reason')]):raise ValueError('selection decision changed')
    if primary['candidate_id']!=selection['candidate']['method_id'] or primary['comparator_id']!=selection['comparator']['method_id'] or protocol['tau_tune']!=selection['tau_tune']:raise ValueError('selected comparison or tuning tolerance changed')
    pilot=_bound_artifact(protocol['pilot'],'pilot')
    fields(pilot,PILOT_FIELDS,'pilot calibration result')
    pilot_cost,pilot_failure,pilot_admission=_bound_stage(protocol['pilot'],'pilot',protocol['resource_evidence']['pilot'])
    for binding in (protocol['selection'],protocol['pilot']):
        if any(binding['provenance'][name]!=protocol['provenance'][name] for name in HASH_KEYS-{'configuration_hash'}):
            raise ValueError('development/pilot scientific identity differs from freeze')
    if pilot.get('selection_artifact_hash')!=protocol['selection']['sha256']:raise ValueError('pilot did not bind this development selection')
    pilot_config=validate_config(pilot['pilot_config'],expected_phase='pilot')
    validate_forecast(pilot['resource_forecast'])
    if type(pilot['schema_version']) is not int or pilot['schema_version']!=1 or type(pilot['sd_precision_satisfied']) is not bool or type(pilot['degenerate']) is not bool:
        raise ValueError('invalid pilot calibration schema/flags')
    if Path(pilot_config['artifact_root']).resolve()!=Path(protocol['pilot']['artifact']).parent.resolve():raise ValueError('pilot artifact root changed')
    if pilot['paired_summary_hash']!=digest(pilot['paired_summary']):raise ValueError('pilot paired summary hash changed')
    if pilot['suite_ids']!=pilot_config['suite_ids'][:len(pilot['suite_ids'])] or len(pilot['suite_ids'])<pilot_config['pilot']['sd_precision_criterion']['initial_suites']:
        raise ValueError('pilot suite prefix changed')
    if pilot['distinct_candidate']!=primary['distinct_candidate'] or pilot['no_comparison_reason']!=primary['no_comparison_reason']:
        raise ValueError('pilot selected a different comparison')
    summary=pilot['paired_summary'];used=len(pilot['suite_ids'])
    if (summary['planned_suites']!=used or summary['completed_suites']!=used or
        summary['planned_rows']!=used*len(strata(pilot_config))*3*len(pilot_config['method_configs']) or
        {row['stratum_id'] for row in summary['per_stratum']}!={s['stratum_id'] for s in strata(pilot_config)}):
        raise ValueError('pilot summaries differ from complete planned population')
    positive(pilot['calibration_resamples_actual'],'actual pilot resamples',integer=True,zero=True)
    if pilot['calibration_resamples_actual']>pilot_config['pilot']['bootstrap_calibration_budget']['max_resamples']:raise ValueError('pilot calibration exceeded resample budget')
    if digest(pilot_config)!=protocol['pilot']['provenance']['configuration_hash'] or pilot['config_hash']!=digest(pilot_config):raise ValueError('pilot config provenance changed')
    if pilot_config['pilot']['selection']!=protocol['selection']:raise ValueError('pilot selection binding differs')
    if any(pilot_config['pilot'][name]!=pilot[name] for name in ('h','sd_precision_criterion')):
        raise ValueError('pilot precision policy differs from prospectively configured calibration')
    if any(pilot_config[name]!=config[name] for name in ('population','numerics','timing')):
        raise ValueError('pilot population/numerics/timing differ from frozen confirmation')
    if protocol['protocol_scope']=='production_main':
        if pilot_config['execution_scope']!='production' or pilot_config['pilot']['sd_precision_criterion']['initial_suites']<14:
            raise ValueError('production freeze requires production pilot starting with at least fourteen suites')
        grouped={}
        for identity in selection['case_identities']:
            words=identity['seed_material'];grouped.setdefault(tuple(words[2:6]),set()).add(words[6])
        if any(ids!=set(range(270)) for ids in grouped.values()):raise ValueError('production development selection must cover all 270 strata per suite')
    limited=(selection_failure is not None or pilot_failure is not None or
             selection_admission['resource_gate']['status']!='passed' or pilot_admission['resource_gate']['status']!='passed')
    effective='resource_limited' if limited else pilot['planning_status']
    if pilot['sd_upper']!=protocol['sd_upper'] or pilot['sd_precision_criterion']!=protocol['sd_precision_criterion'] or pilot['h']!=protocol['h'] or effective!=protocol['planning_status']:raise ValueError('pilot calibration changed')
    if protocol['planning_status'] not in ('feasible','resource_limited','sd_precision_unresolved','no_distinct_candidate','missing_or_failed_primary_rows'):raise ValueError('unresolved planning branch')
    if primary['distinct_candidate'] and protocol['planning_status']=='feasible':
        if (not pilot['sd_precision_satisfied'] or pilot['degenerate'] or protocol['sd_upper'] is None or
            summary['complete_pairs']!=used or summary['failure_rows'] or summary['missing_suites']):raise ValueError('pilot SD precision or primary rows unresolved')
        if protocol['planned_n']<choose_suite_count(protocol['sd_upper'],protocol['h']):raise ValueError('fixed N does not achieve planned precision')
        forecast=pilot['resource_forecast'];resources=config['resources'];n=protocol['planned_n']
        if (forecast['fixed_seconds']+n*forecast['measured_suite_seconds']>resources['runtime_budget_seconds'] or
            forecast['fixed_bytes']+n*forecast['measured_suite_bytes']>resources['storage_budget_bytes'] or
            max(forecast['measured_peak_rss_bytes'],pilot_cost['whole_run_peak_rss_bytes'])>resources['memory_budget_bytes']):
            raise ValueError('planned confirmation exceeds measured resource forecast')
    if protocol['missing_failure_policy']!=FAILURE_POLICY or protocol['confidence']!=.95 or protocol['interval_type']!='paired_student_t':raise ValueError('inference policy changed')
    boot=protocol['bootstrap'];validate_rng_spec(boot['rng_spec'])
    if boot['rng_spec']['phase']!='confirmatory' or any(boot['rng_spec'][k]!=config[k] for k in ('run_id','replication_id')) or boot['percentiles']!=[.025,.975] or boot['endpoint_mc_target_fraction']!=.1:raise ValueError('bootstrap seed or precision policy changed')
    if type(boot['master_seed']) is not int or boot['master_seed']!=20261031 or boot['namespace']!='bootstrap' or boot['bit_generator']!='PCG64' or boot['seed_derivation']!='SeedSequence_words_v1':raise ValueError('bootstrap seed derivation changed')
    expected=expected_row_keys(config)
    if not isinstance(protocol['expected_row_keys'],list):raise ValueError('expected row keys must be a list')
    for row in protocol['expected_row_keys']:RowKey.from_json(row)
    if protocol['expected_row_keys']!=expected:raise ValueError('expected row keys differ from frozen population')
    if 'replication' in protocol:
        link=protocol['replication'];fields(link,{'parent_artifact','parent_sha256','parent_freeze_hash'},'replication link')
        from .configuration import read_json
        path=Path(link['parent_artifact'])
        if path.is_symlink() or file_hash(path)!=link['parent_sha256']:raise ValueError('replication parent bytes changed')
        parent=read_json(path);_validate_protocol(parent,sealed=True)
        if parent['freeze_hash']!=link['parent_freeze_hash']:raise ValueError('replication parent seal changed')
        if config['replication_id']<=parent['config']['replication_id'] or config['artifact_root']==parent['config']['artifact_root']:
            raise ValueError('replication requires fresh independent identity/root')
        expected_child=copy.deepcopy(parent);expected_child.pop('replication',None)
        expected_child['config'].update(replication_id=config['replication_id'],artifact_root=config['artifact_root'])
        expected_child['bootstrap']['rng_spec']['replication_id']=config['replication_id']
        for field in PROTOCOL_FIELDS-{'state','freeze_hash','provenance','source_revision','expected_row_keys'}:
            if protocol[field]!=expected_child[field]:raise ValueError('replication changed frozen scientific settings')
        if any(protocol['provenance'][key]!=parent['provenance'][key] for key in HASH_KEYS-{'configuration_hash'}):raise ValueError('replication scientific provenance changed')
    return config


def freeze_protocol(protocol:JsonObject,output:Path)->JsonObject:
    protocol=copy.deepcopy(protocol);_validate_protocol(protocol,sealed=False)
    actual,evidence=build_provenance(protocol['config'])
    if actual!=protocol['provenance']:raise ValueError('freeze differs from current scientific source/configuration/environment')
    if protocol['state']=='draft' and protocol['source_revision']!=evidence['git_revision']:
        raise ValueError('draft source revision differs from current git observation')
    protocol['state']='sealed';protocol['freeze_hash']=None;protocol['freeze_hash']=digest(protocol)
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with _locked(output.with_name(output.name+'.lock')):
        if output.is_symlink():raise ValueError('protocol must not be a symlink')
        if output.exists():
            from .configuration import read_json
            existing=read_json(output)
            # The CLI may seal a draft in place, but never replace a different seal.
            if existing==protocol:return protocol
            if existing!=dict(protocol,state='draft',freeze_hash=None):raise IntegrityError('existing protocol differs; append amendment and use a fresh linked freeze')
        _atomic_write(output,canonical(protocol),immutable=not output.exists())
    return protocol


def validate_frozen_run(config:JsonObject,protocol:JsonObject,actual_provenance:JsonObject)->None:
    frozen=_validate_protocol(protocol,sealed=True);actual=validate_config(config,expected_phase='confirmatory');_provenance(actual_provenance)
    if actual!=frozen or actual_provenance!=protocol['provenance']:raise ValueError('frozen configuration/source/generator/dependency/environment drift')


def summarize_pairs(store,config,candidate,comparator):
    """Retain complete denominators; a missing/stalled primary row blocks inference."""
    expected=expected_row_keys(config);summaries=[];missing=[];differences=[];group_means={candidate:[],comparator:[]};failures=[]
    per_stratum={s['stratum_id']:dict(stratum_id=s['stratum_id'],planned_rows=0,
        observed_rows=0,failure_rows=0,paired_differences=[]) for s in strata(config)}
    expected_by_suite=defaultdict(set)
    for row in expected:
        expected_by_suite[row['suite_id']].add(tuple(row[name] for name in ROW_KEY_FIELDS))
        if row['method_id'] in (candidate,comparator):per_stratum[int(row['case_id'][1:4])]['planned_rows']+=1
    for suite in config['suite_ids']:
        key=SuiteKey(config['run_id'],config['replication_id'],config['phase'],suite)
        try:rows=store.load_suite(key)
        except KeyError:missing.append(suite);continue
        summary=aggregate_suite(rows,expected_keys=expected_by_suite[suite]);summaries.append(summary)
        primary=[row for row in rows if row['method_id'] in (candidate,comparator)]
        groups=defaultdict(list)
        for row in primary:groups[row['stratum_id']].append(row)
        for sid,entry in per_stratum.items():
            group=groups[sid]
            entry['observed_rows']+=len(group);entry['failure_rows']+=sum(row['status']!='ok' for row in group)
            if group and all(row['status']=='ok' for row in group):
                first=[row['residual_relative'] for row in group if row['method_id']==candidate]
                second=[row['residual_relative'] for row in group if row['method_id']==comparator]
                entry['paired_differences'].append(math.fsum(first)/len(first)-math.fsum(second)/len(second))
        failures.extend({name:row.get(name) for name in (*ROW_KEY_FIELDS,'status','failure_code','failure_reason')} for row in primary if row['status']!='ok')
        first=summary['methods'][candidate];second=summary['methods'][comparator]
        # A zero-gradient or undefined row also prevents a complete primary pair.
        eligible=all(row['status']=='ok' for row in primary)
        if eligible:
            x=first['residual_relative_mean'];y=second['residual_relative_mean']
            if x is not None and y is not None:
                differences.append(x-y);group_means[candidate].append(x);group_means[comparator].append(y)
    for entry in per_stratum.values():
        values=entry['paired_differences'];entry['complete_pairs']=len(values)
        entry['mean_difference']=math.fsum(values)/len(values) if values else None
        entry['interpretation']='descriptive; incomplete pairs remain conditional and cannot support superiority'
    observed=sum(s['planned_rows'] for s in summaries)
    return dict(planned_suites=len(config['suite_ids']),completed_suites=len(summaries),missing_suites=missing,
        planned_rows=len(expected),primary_planned_rows=sum(row['method_id'] in (candidate,comparator) for row in expected),
        observed_rows=observed,missing_rows=len(expected)-observed,complete_pairs=len(differences),differences=differences,
        group_means={name:(math.fsum(values)/len(values) if values else None) for name,values in group_means.items()},
        failures=failures,failure_rows=len(failures),suite_summaries=summaries,per_stratum=list(per_stratum.values()))


def analyze_suites(store:SuiteStore,protocol:JsonObject,phase:str,*,bootstrap_boundary=None)->JsonObject:
    if phase=='pilot':
        _validate_protocol(protocol,sealed=False)
        pilot=_bound_artifact(protocol['pilot'],'pilot')
        actual,_=build_provenance(pilot['pilot_config'])
        if actual!=store.provenance or actual!=protocol['pilot']['provenance']:raise ValueError('pilot analysis scientific provenance drift')
        paired=summarize_pairs(store,dict(pilot['pilot_config'],suite_ids=pilot['suite_ids']),protocol['primary']['candidate_id'],protocol['primary']['comparator_id'])
        if digest(paired)!=pilot['paired_summary_hash']:raise IntegrityError('pilot observations differ from calibration')
        return dict(schema_version=1,phase='pilot',pilot=pilot,claim_status='pilot_calibration_only',robust_superiority=False,
            production_claim_eligible=False,completed_suites=paired['completed_suites'],planned_suites=paired['planned_suites'],
            primary_interval=None,bootstrap_interval=None)
    if phase!='confirmatory':raise ValueError('unknown analysis phase')
    config=protocol['config'];validate_frozen_run(config,protocol,store.provenance)
    actual,_=build_provenance(config)
    if actual!=store.provenance:raise ValueError('analysis scientific provenance differs from frozen source')
    primary=protocol['primary'];result=summarize_pairs(store,config,primary['candidate_id'],primary['comparator_id'])
    result.update(schema_version=1,phase=phase,freeze_hash=protocol['freeze_hash'],primary_interval=None,
        bootstrap_interval=None,inference_sensitive=False,robust_superiority=False,claim_status='inconclusive',
        distinct_candidate=primary['distinct_candidate'],no_comparison_reason=primary['no_comparison_reason'],
        protocol_scope=protocol['protocol_scope'],production_claim_eligible=protocol['protocol_scope']=='production_main',
        confirmation_admission_sha256=None,confirmation_artifact_sha256=None)
    if not primary['distinct_candidate']:
        result['claim_status']='no_distinct_candidate';return result
    if protocol['planning_status']!='feasible':
        result['claim_status']=protocol['planning_status'];return result
    if result['complete_pairs']!=result['planned_suites']:
        result['claim_status']='missing_or_failed_primary_rows';return result
    if (store.root/'confirmation.json').exists():
        from .protected import retained_confirmation
        paired=summarize_pairs(store,config,primary['candidate_id'],primary['comparator_id'])
        inference=retained_confirmation(store,protocol,paired)['inference']
        interval=inference['primary_interval'];boot=inference['bootstrap_interval']
    else:
        interval=paired_interval(np.asarray(result['differences']),protocol['confidence'])
        budget=protocol['bootstrap']['budget'];samples=None
        if 'completion_policy' in budget:
            from .bootstrap_samples import BootstrapSamples
            samples=BootstrapSamples(store.root/'bootstrap-samples',identity=dict(configuration_hash=digest(config),
                source_tree_hash=store.provenance['source_tree_hash'],protocol_hash=protocol['freeze_hash'],
                endpoint='primary',rng_spec=protocol['bootstrap']['rng_spec']),memory_bytes=budget['max_memory_bytes'])
        boot=field_bootstrap_interval(np.asarray(result['differences']),rng_spec=protocol['bootstrap']['rng_spec'],
            h=protocol['h'],budget=budget,samples=samples,boundary=bootstrap_boundary)
    from .runner import _resource_failure
    retained_failure=_resource_failure(store)
    sensitive=boot['upper'] is not None and (interval['upper']<0)!=(boot['upper']<0)
    robust=interval['upper']<0 and boot['upper'] is not None and boot['upper']<0 and not sensitive and not interval['degenerate'] and not boot['degenerate'] and boot['mc_precision_satisfied']
    result.update(primary_interval=interval,bootstrap_interval=boot,inference_sensitive=sensitive,robust_superiority=robust,
        claim_status='robust_superiority' if robust else 'degenerate' if interval['degenerate'] else 'inference_sensitive' if sensitive else 'mc_precision_unresolved' if not boot['mc_precision_satisfied'] else 'no_superiority')
    if retained_failure is not None:
        result.update(claim_status='resource_limited',robust_superiority=False,retained_resource_failure=retained_failure)
    from .protected import confirmation_artifact
    from .runner import _completed_admission
    admission_path=store.root/'confirmation-admission.json'
    if admission_path.exists():
        paired=summarize_pairs(store,config,primary['candidate_id'],primary['comparator_id'])
        artifact=confirmation_artifact(store,protocol,paired)
        admission=_completed_admission(store,'confirmation',artifact)
        result.update(confirmation_admission_sha256=file_hash(admission_path),confirmation_artifact_sha256=file_hash(artifact))
        if admission['resource_gate']['status']!='passed':result.update(claim_status='resource_limited',robust_superiority=False)
    elif retained_failure is None:
        result.update(claim_status='confirmation_admission_unresolved',robust_superiority=False)
    if 'replication' in protocol:
        from .protected import completed_oracle
        oracle=completed_oracle(store,config)
        result['independent_oracle_sha256']=file_hash(store.root/'independent-oracle.json')
        if not oracle['passed']:result.update(claim_status='independent_oracle_failed',robust_superiority=False)
    return result


def resource_forecast_results_first(config, forecast, *, required_n):
    """Physical feasibility for a declared complete remaining-work forecast.

    Called before protected freeze by its owner; this does not authorize data or
    open the pilot/bootstrap routes. Seconds are descriptive, including at N>32.
    """
    from .resource_provision import _require_resource_provision_v2
    fields(forecast,{'h_values','measured_suite_seconds','measured_suite_bytes','measured_peak_rss_bytes',
        'fixed_seconds','fixed_bytes','resource_provision'},'results-first resource forecast')
    if not isinstance(forecast['h_values'],list) or not forecast['h_values']:raise ValueError('precision curve needs targets')
    for h in forecast['h_values']:positive(h,'curve h')
    for name in set(forecast)-{'h_values','resource_provision'}:positive(forecast[name],name,zero=name.startswith('fixed_'))
    provision=_require_resource_provision_v2(forecast['resource_provision'],config=config,live=True)
    plan=provision['planned_bytes']
    if required_n is None:
        if plan['stage']!='pre_pilot':raise ValueError('fixed-N provision cannot become provisional')
        return dict(status='provisional',required_n=None,forecast_seconds=None,forecast_bytes=None,
            feasible=None,resource_provision=forecast['resource_provision'],unknown=plan['unknown'],precision_work=plan['precision_work'])
    positive(required_n,'fixed N',integer=True)
    if plan['stage']!='protected' or plan['fixed_n']!=required_n:raise ValueError('complete fixed-N remaining-work provision required')
    frozen=config.get('statistics',{}).get('fixed_n') if 'kind' in config else (len(config['suite_ids']) if config['phase']=='confirmatory' else None)
    if frozen is not None and frozen!=required_n:raise ValueError('forecast cannot change frozen N')
    seconds=forecast['fixed_seconds']+required_n*forecast['measured_suite_seconds']
    size=forecast['fixed_bytes']+2*required_n*forecast['measured_suite_bytes']
    # Both confirmation and possible equal-N replication are retained. Precision
    # and publication estimates must be additional to that minimum data forecast.
    estimates={e['purpose']:e['bytes'] for e in plan['estimates']}
    data_estimate=estimates['confirmation']+estimates['equal_n_replication']
    feasible=(size<=data_estimate and forecast['measured_peak_rss_bytes']<=provision['memory']['allowance_bytes'])
    return dict(status='feasible' if feasible else 'resource_limited',required_n=required_n,
        forecast_seconds=seconds,forecast_bytes=size,feasible=feasible,resource_provision=forecast['resource_provision'],
        unknown=[],precision_work=plan['precision_work'])
