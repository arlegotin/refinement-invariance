"""Terminal case-setup evidence without inventing a successful Case or matrices."""
import numpy as np

from .configuration import fields, method_config
from .generators import child_rng
from .metrics import Measurement
from .provenance import canonical
from .rules import rule_metadata


def numerical_setup_error(error):
    if isinstance(error,(np.linalg.LinAlgError,FloatingPointError,OverflowError,ZeroDivisionError)):return True
    # Configuration/shape/seed and integrity errors must continue to fail closed.
    return isinstance(error,ValueError) and any(fragment in str(error) for fragment in (
        'nonfinite','must be finite','must be invertible','arithmetic produced',
        'condition, singular-value and norm metadata must be finite and positive'))


def failure_identity(config,key,stratum):
    _,seeds=child_rng(config['phase'],run_id=key.run_id,replication_id=key.replication_id,
        phase=key.phase,suite_id=key.suite_id,stratum_id=stratum['stratum_id'])
    return dict(schema_version=1,case_id=f"s{stratum['stratum_id']:03d}-d0",stratum=stratum,
                data_repetition_id=0,seed_material=seeds)


def case_failure(config,key,stratum,stage,error):
    return dict(failure_identity(config,key,stratum),stage=stage,error_type=type(error).__name__,
                failure_code='NUMERICAL_UNRESOLVED',failure_reason=f'{stage}: {type(error).__name__}: {error}')


def validate_failure(config,key,stratum,failure):
    fields(failure,{'schema_version','case_id','stratum','data_repetition_id','seed_material',
                    'stage','error_type','failure_code','failure_reason'},'failed case identity')
    if (failure['stage'] not in ('generation','setup') or failure['error_type'] not in
        ('LinAlgError','FloatingPointError','OverflowError','ZeroDivisionError','ValueError') or
        failure['failure_code']!='NUMERICAL_UNRESOLVED' or not isinstance(failure['failure_reason'],str) or
        not failure['failure_reason'].startswith(f"{failure['stage']}: {failure['error_type']}: ")):
        raise ValueError('failed case terminal classification')
    identity=failure_identity(config,key,stratum)
    if any(canonical(failure[name])!=canonical(value) for name,value in identity.items()):
        raise ValueError('failed case differs from prospective stratum/seed identity')


def failure_rows(config,key,failure,setup_ns,profiles):
    stratum=failure['stratum'];rows=[]
    for mass,fraction in config['population']['mass_map'].items():
        for method in config['method_configs']:
            local=method_config(method)
            metadata=rule_metadata(local) if local else dict(schema_version=1,method_id=method['method_id'],category='contextual_exact_control')
            row=dict(schema_version=1,run_id=key.run_id,replication_id=key.replication_id,phase=key.phase,suite_id=key.suite_id,
                case_id=failure['case_id'],method_id=method['method_id'],mass_id=int(mass),mass_fraction=fraction,
                stratum_id=stratum['stratum_id'],data_repetition_id=0,seed_material=failure['seed_material'],
                prescribed_condition_pair=stratum['prescribed_condition_pair'],realized_conditions=None,
                method_config=method,method_metadata=metadata,case_setup_failure=failure,
                memory_profile=profiles[method['method_id']],resource_admission=None,
                backward_scaled_residual=None,condition_aware_error_bound=None,local_update_norms=None,
                timing=dict(clock='perf_counter_ns',setup_ns=setup_ns,setup_scope='shared once per failed case; not additive across rows',
                    warmup_ns=0,diagnostics_ns=0,repetitions=[],total_method_ns=0,
                    total_method_scope='no method trial after terminal case setup failure',order_seed_material=None,
                    order_slot=None,method_order=None))
            row.update(Measurement('numerical_unresolved',failure_code=failure['failure_code'],failure_reason=failure['failure_reason']).to_json())
            rows.append(row)
    return rows


def validate_failure_rows(config,key,stratum,failure,rows):
    validate_failure(config,key,stratum,failure)
    relevant=[row for row in rows if row['case_id']==failure['case_id']]
    if len(relevant)!=len(config['method_configs'])*len(config['population']['mass_map']):raise ValueError('incomplete failed case rows')
    methods={method['method_id']:method for method in config['method_configs']}
    for row in relevant:
        expected=dict(case_setup_failure=failure,seed_material=failure['seed_material'],
            stratum_id=stratum['stratum_id'],data_repetition_id=0,prescribed_condition_pair=stratum['prescribed_condition_pair'],
            realized_conditions=None,method_config=methods[row['method_id']],
            mass_fraction=config['population']['mass_map'][str(row['mass_id'])],
            status='numerical_unresolved',failure_code=failure['failure_code'],failure_reason=failure['failure_reason'])
        if any(name not in row or canonical(row[name])!=canonical(value) for name,value in expected.items()):
            raise ValueError('failed case row differs from terminal checkpoint identity')
        if row['gradient_norm'] is not None or row['residual_relative'] is not None:raise ValueError('failed setup cannot claim measured metrics')
