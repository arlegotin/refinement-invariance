"""Pure execution-policy values and version dispatch; no runtime observations."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ExecutionPolicy:
    schema_version: int
    kind: str
    wall_clock_termination: bool
    elapsed_accounting: str


_RESULTS_FIRST = ExecutionPolicy(1,'results_first_execution_v1',False,'observed_nonoverlapping_segments')
_LEGACY = ExecutionPolicy(1,'legacy_capped',True,'legacy_capped')


def results_first_policy() -> dict:
    return dict(schema_version=1,kind='results_first_execution_v1',wall_clock_termination=False,
                elapsed_accounting='observed_nonoverlapping_segments')


def validate_execution_policy(value: dict) -> ExecutionPolicy:
    expected=results_first_policy()
    if type(value) is not dict or set(value)!=set(expected):
        raise ValueError('execution policy requires its exact closed fields')
    if any(type(value[k]) is not type(v) or value[k]!=v for k,v in expected.items()):
        raise ValueError('unknown execution policy setting')
    return _RESULTS_FIRST


def policy_for_config(config: dict) -> ExecutionPolicy:
    """Dispatch a config's policy; config readers validate its remaining schema."""
    if type(config) is not dict or type(config.get('schema_version')) is not int:
        raise ValueError('configuration requires an integer schema version')
    version=config['schema_version']
    if 'kind' in config:
        if (version,config['kind']) not in ((1,'trajectory_config_v1'),(2,'trajectory_config_v2')):
            raise ValueError('unknown trajectory configuration version/kind')
    elif version not in (1,2):
        raise ValueError('unknown field configuration version')
    if version==1:
        if 'execution_policy' in config:raise ValueError('legacy configuration cannot carry a new execution policy')
        return _LEGACY
    return validate_execution_policy(config.get('execution_policy'))


def elapsed_gate(policy: ExecutionPolicy, *, elapsed_ns: int, legacy_limit_ns: int | None = None) -> bool:
    if type(elapsed_ns) is not int or elapsed_ns<0:
        raise ValueError('elapsed_ns must be a nonnegative integer observation')
    if (type(policy) is not ExecutionPolicy or type(policy.schema_version) is not int or
            type(policy.wall_clock_termination) is not bool or type(policy.kind) is not str or
            type(policy.elapsed_accounting) is not str or policy not in (_RESULTS_FIRST,_LEGACY)):
        raise ValueError('unknown execution policy value')
    if policy==_RESULTS_FIRST:return True
    if type(legacy_limit_ns) is not int or legacy_limit_ns<=0:
        raise ValueError('legacy policy requires its original positive integer limit')
    return elapsed_ns<=legacy_limit_ns


def memory_policy() -> dict:
    return dict(kind='measured_memory_v1',physical_fraction=.5,available_fraction=.7)


def storage_policy() -> dict:
    return dict(kind='measured_storage_provision_v1',free_growth_fraction=.7)


def field_resources() -> dict:
    return dict(memory_policy=memory_policy(),storage_policy=storage_policy(),
                admission_policy='measured_resources_results_first_v1')


def field_bootstrap_budget() -> dict:
    return dict(completion_policy='endpoint_mc_precision_v1',batch_resamples=1000,min_batches=4,
                max_memory_bytes=67108864)


def require_execution_supported(config: dict) -> None:
    """RF1 foundation guard; RF7 supplies the integrated live production route."""
    if policy_for_config(config)==_RESULTS_FIRST:
        raise ValueError('results-first execution is closed pending RF7 integration')


def operation_policy(value=None) -> ExecutionPolicy:
    """Normalize independent operation policy without interpreting science config."""
    if value is None:return validate_execution_policy(results_first_policy())
    if isinstance(value,dict):return validate_execution_policy(value)
    elapsed_gate(value,elapsed_ns=0,legacy_limit_ns=600*10**9)
    return value


def require_trajectory_producer(config):
    """Prospective trajectory boundary; historical parsers never call this."""
    from pathlib import Path
    from .artifacts import IntegrityError, _read
    from .trajectory_config import validate_trajectory_config
    from .provenance import ROOT, digest
    from .configuration import read_json
    config=validate_trajectory_config(config)
    if config['schema_version']==1 and config['execution_scope']=='production':
        raise IntegrityError('legacy production is historical only; fresh execution requires results-first authority')
    if config['execution_scope']=='fixture':
        registry=Path(config['registry_path']).resolve();root=Path(config['artifact_root']).resolve()
        if registry==ROOT/'data/manifests/registry.json' or root.is_relative_to(ROOT/'runs'):
            raise IntegrityError('fixture conformance cannot bind actual registry/scientific roots')
        path=Path(config['protocol_path'])
        if path.exists() and read_json(path).get('config')!=config:
            raise IntegrityError('fixture configuration differs from retained protocol identity')
        for name in ('config.json','configuration.json'):
            path=root/name
            if path.exists() and read_json(path)!=config:raise IntegrityError('fixture differs from retained configuration')
        path=root/'manifest.json'
        if path.exists() and _read(path,'manifest')['provenance']['configuration_hash']!=digest(config):
            raise IntegrityError('fixture configuration differs from retained manifest identity')
    return config
