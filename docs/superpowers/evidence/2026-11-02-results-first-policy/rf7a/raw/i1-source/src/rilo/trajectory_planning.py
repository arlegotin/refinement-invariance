"""Immutable SD-only pilot prefix authority; no configuration mutation or resume."""
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from .artifacts import IntegrityError
from .configuration import fields, read_json
from .provenance import digest
from .runner import GateError
from .trajectory_config import validate_trajectory_config

CHECK_KIND='trajectory_pilot_check_v2'
EXTENSION_KIND='trajectory_pilot_extension_v1'
CHECK_FIELDS=set('schema_version kind configuration_hash provenance protocol previous_extension used_suites suite_range suite_ids values details evidence prefix_complete sd_samples_complete sd sd_interval sd_upper degenerate relative_half_width sd_precision_satisfied expand_for_sd required_n planning_status resource_reason rng_spec repetition_range resamples elapsed_ns'.split())
EXTENSION_FIELDS=set('schema_version kind configuration_hash provenance protocol prior_check previous_extension suite_range previous_count next_count next_interval reason claim_eligible'.split())
_owner=ContextVar('trajectory_pilot_owner',default=None)


def next_pilot_prefix(used_suites: int,*,precision_satisfied: bool,suite_range: tuple[int,int]) -> int | None:
    if (type(used_suites) is not int or used_suites<=0 or type(precision_satisfied) is not bool or
        type(suite_range) is not tuple or len(suite_range)!=2 or any(type(v) is not int for v in suite_range) or
        not 0<=suite_range[0]<suite_range[1]<=2**32 or used_suites>suite_range[1]-suite_range[0]):
        raise ValueError('requires an exact positive prefix, boolean decision and half-open UInt32 interval')
    return None if precision_satisfied or used_suites==suite_range[1]-suite_range[0] else min(2*used_suites,suite_range[1]-suite_range[0])


def _config(config):
    config=validate_trajectory_config(config,expected_stage='pilot')
    if config['schema_version']!=2:raise ValueError('extensions require results-first pilot')
    return config


def _reachable(config,n):
    if type(n) is not int:raise IntegrityError('pilot count must be an exact integer')
    count=config['statistics']['pilot']['initial_suites'];interval=tuple(config['statistics']['pilot']['suite_range'])
    while count<n:
        following=next_pilot_prefix(count,precision_satisfied=False,suite_range=interval)
        if following is None:break
        count=following
    if count!=n:raise IntegrityError('pilot prefix is not reachable from the initial count')


def _read_raw(ref,kind,report_read):
    from .trajectory_evidence import _decode_receipt
    fields(ref,{'path','sha256','kind'},'pilot typed reference')
    if ref['kind']!=kind:raise IntegrityError('pilot reference kind mismatch')
    # The generic codec dispatches these kinds through the same validators.
    return _decode_receipt(ref,kind,report_read=report_read)


def _binding(value,config,report_read):
    from .trajectory_protocol import _validate_protocol
    from .trajectory_evidence import verify_file
    _config(config)
    protocol=(_validate_protocol(read_json(verify_file(value['protocol']))) if report_read is None else report_read.protocol(value['protocol']))
    if (protocol['config']!=config or protocol['purpose']!='study' or protocol['state']!='authorized' or
        value['configuration_hash']!=digest(config) or value['provenance']!=protocol['provenance'] or
        value['suite_range']!=config['statistics']['pilot']['suite_range'] or
        value['protocol']['path']!=str(Path(config['protocol_path']).resolve())):
        raise IntegrityError('pilot original configuration/source/protocol binding changed')
    if report_read is not None:report_read.mark_nonreusable('retained pilot completed-suite closure')


def _validate_check(value,arrays,*,config,report_read=None):
    from .trajectory_evidence import _finalized_suites,suite_endpoints
    from .trajectory_oracle import _audit_pilot_samples_v2
    fields(value,CHECK_FIELDS,'pilot check2');fields(arrays,{'sd_samples'},'pilot check arrays')
    if type(value['schema_version']) is not int or value['schema_version']!=2 or value['kind']!=CHECK_KIND:
        raise IntegrityError('unknown pilot check kind/version')
    _binding(value,config,report_read);n=value['used_suites'];_reachable(config,n)
    initial=config['statistics']['pilot']['initial_suites'];previous=value['previous_extension']
    if n==initial:
        if previous is not None:raise IntegrityError('initial check has a predecessor')
    else:
        if previous is None:raise IntegrityError('expanded check lacks prospective extension')
        extension=_read_pilot_extension(previous,config=config,report_read=report_read)
        if extension['next_count']!=n or extension['protocol']!=value['protocol']:
            raise IntegrityError('check predecessor does not admit this prefix')
    start=value['suite_range'][0]
    if value['suite_ids']!=list(range(start,start+n)) or any(type(v) is not int for v in value['suite_ids']):
        raise IntegrityError('check suite IDs are not the exact admitted prefix')
    snapshot=_finalized_suites(config,value['provenance'],value['suite_ids'])
    values,details=suite_endpoints(snapshot,config)
    evidence=[ref for suite in snapshot['suites'] for ref in suite['evidence']]
    if value['values']!=values or value['details']!=details or value['evidence']!=evidence:
        raise IntegrityError('pilot check differs from full retained prefix/denominator')
    complete=not snapshot['missing_suite_ids'] and all(s['receipt']['status']=='passed' for s in snapshot['suites']) and all(v is not None for v in values['primary'])
    if value['prefix_complete'] and not complete:raise IntegrityError('failed primary prefix labelled complete')
    if not value['prefix_complete'] and complete and value['planning_status']!='resource_limited':
        raise IntegrityError('complete prefix suppressed without physical failure')
    _audit_pilot_samples_v2(value,arrays['sd_samples'],config)
    if report_read is not None:
        for ref in evidence:report_read.bytes(ref)
    return value


def _read_pilot_check(ref,*,config,report_read=None):
    value,arrays=_read_raw(ref,CHECK_KIND,report_read)
    if Path(ref['path']).parent.parent!=Path(config['artifact_root']).resolve():raise IntegrityError('pilot check outside its source root')
    return _validate_check(value,arrays,config=config,report_read=report_read)


def _validate_extension(value,*,config,report_read=None):
    fields(value,EXTENSION_FIELDS,'pilot extension1')
    if (type(value['schema_version']) is not int or value['schema_version']!=1 or value['kind']!=EXTENSION_KIND or
        value['reason']!='SD_precision_only' or value['claim_eligible'] is not False):raise IntegrityError('unknown pilot extension contract')
    _binding(value,config,report_read)
    previous=value['previous_count'];following=value['next_count'];_reachable(config,previous);_reachable(config,following)
    if following!=next_pilot_prefix(previous,precision_satisfied=False,suite_range=tuple(value['suite_range'])):
        raise IntegrityError('extension must be contiguous clamped doubling')
    if value['next_interval']!=[value['suite_range'][0]+previous,value['suite_range'][0]+following] or any(type(v) is not int for v in value['next_interval']):
        raise IntegrityError('extension interval differs from the next prefix')
    check=_read_pilot_check(value['prior_check'],config=config,report_read=report_read)
    if (check['used_suites']!=previous or check['protocol']!=value['protocol'] or check['previous_extension']!=value['previous_extension'] or
        not check['prefix_complete'] or not check['sd_samples_complete'] or not check['expand_for_sd'] or check['sd_precision_satisfied']):
        raise IntegrityError('extension requires prior complete unresolved SD evidence')
    return value


def _read_pilot_extension(ref,*,config,report_read=None):
    value,arrays=_read_raw(ref,EXTENSION_KIND,report_read)
    if arrays or Path(ref['path']).parent.parent!=Path(config['artifact_root']).resolve():raise IntegrityError('extension arrays/root changed')
    return _validate_extension(value,config=config,report_read=report_read)


def _admitted_pilot_ids(config,extensions,*,report_read=None):
    _config(config)
    if type(extensions) is not list:raise ValueError('ordered immutable extension references required')
    count=config['statistics']['pilot']['initial_suites'];previous=None
    for ref in extensions:
        value=_read_pilot_extension(ref,config=config,report_read=report_read)
        if value['previous_count']!=count or value['previous_extension']!=previous:
            raise IntegrityError('pilot extension chain skipped, repeated, reordered or forked')
        count=value['next_count'];previous=ref
    start=config['statistics']['pilot']['suite_range'][0]
    return range(start,start+count)


def admitted_pilot_ids(config: dict,extensions: list[dict]) -> range:
    return _admitted_pilot_ids(config,extensions)


def _pilot_extension_refs(config):
    _config(config);refs=[];gap=False;count=config['statistics']['pilot']['initial_suites']
    while True:
        count=next_pilot_prefix(count,precision_satisfied=False,suite_range=tuple(config['statistics']['pilot']['suite_range']))
        if count is None:break
        path=Path(config['artifact_root'])/f'pilot-extension-{count}.json'
        if path.is_symlink():raise IntegrityError('pilot extension pointer cannot be a symlink')
        if path.exists():
            if gap:raise IntegrityError('pilot extension pointer after a gap')
            refs.append(read_json(path))
        else:gap=True
    admitted_pilot_ids(config,refs)
    return refs


def _pilot_membership(config,suite_id):
    if type(suite_id) is not int:raise ValueError('suite identity must be an integer')
    ids=(admitted_pilot_ids(config,_pilot_extension_refs(config)) if config['schema_version']==2 and config['stage']=='pilot' else config['suite_ids'])
    if suite_id not in ids:raise ValueError('suite is outside configured/admitted membership')


def _require_owner(config):
    from .trajectory_execution_scope import _StageExecution
    from .trajectory_evidence import file_reference
    owner=_owner.get()
    if (type(owner) is not _StageExecution or owner.closed or owner.operation_kind!='phase' or owner.purpose!='study' or
        not owner.results_first or owner.config['stage']!='pilot' or owner.config!=config):
        raise GateError('pilot extension requires the live bound pilot phase owner')
    owner.fresh(config,owner.store)
    protocol=read_json(owner.protocol_path)
    if protocol['provenance']!=owner.provenance or protocol['config']!=config:
        raise IntegrityError('pilot owner protocol/source identity changed')
    return owner,file_reference(owner.protocol_path)


@contextmanager
def _pilot_owner(execution):
    from .trajectory_execution_scope import _StageExecution
    if type(execution) is not _StageExecution:raise GateError('pilot binding requires an actual phase owner')
    if _owner.get() is not None:raise GateError('nested pilot phase binding is forbidden')
    token=_owner.set(execution)
    try:
        _require_owner(execution.config)
        yield
    finally:_owner.reset(token)


def authorize_pilot_extension(config: dict,prior_check: dict,output: Path) -> dict:
    from .trajectory_evidence import publish_receipt,write_pointer
    owner,protocol=_require_owner(config)
    check=_read_pilot_check(prior_check,config=config)
    following=next_pilot_prefix(check['used_suites'],precision_satisfied=check['sd_precision_satisfied'],suite_range=tuple(check['suite_range']))
    if following is None or not check['expand_for_sd']:raise GateError('pilot prefix cannot expand')
    if check['protocol']!=protocol:raise IntegrityError('check belongs to a foreign phase protocol')
    expected=Path(config['artifact_root']).resolve()/f'pilot-extension-{following}.json'
    if Path(output).absolute()!=expected:raise ValueError('pilot extension requires its canonical pointer')
    refs=_pilot_extension_refs(config)
    if len(admitted_pilot_ids(config,refs))!=check['used_suites'] or (refs[-1] if refs else None)!=check['previous_extension']:
        raise IntegrityError('extension prior check is not the current admitted prefix')
    value=dict(schema_version=1,kind=EXTENSION_KIND,configuration_hash=digest(config),provenance=owner.provenance,
        protocol=protocol,prior_check=prior_check,previous_extension=check['previous_extension'],suite_range=check['suite_range'],
        previous_count=check['used_suites'],next_count=following,next_interval=[check['suite_range'][0]+check['used_suites'],check['suite_range'][0]+following],
        reason='SD_precision_only',claim_eligible=False)
    _validate_extension(value,config=config)
    owner.publication()
    ref=publish_receipt(owner.root,EXTENSION_KIND,value)
    owner.check_boundary('pilot_extension_pointer');write_pointer(expected,ref)
    return ref
