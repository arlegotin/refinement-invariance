"""Strict operation receipts, independent of the retained scientific policy."""
from pathlib import Path

from .artifacts import IntegrityError
from .configuration import fields, read_json
from .execution_policy import (elapsed_gate,
                               results_first_policy, validate_execution_policy, operation_policy)
from .provenance import canonical, file_hash

LEGACY_BOUNDARY='validation, independent readback and rendering; excludes receipt publication'
BOUNDARY='validation, independent readback, rendering and manifest publication; excludes bounded terminal operation receipt preparation and write'
KINDS={f'{family}_{action}_operation_v2' for family in ('trajectory','field') for action in ('report','audit')}


def descriptor(family):
    return dict(path='report-operation.json',kind=f'{family}_report_operation_v2',execution_policy=results_first_policy())


def receipt(kind,elapsed_ns,policy,*,manifest=None):
    passed=elapsed_gate(policy,elapsed_ns=elapsed_ns,legacy_limit_ns=600*10**9)
    if policy.wall_clock_termination:
        return dict(schema_version=1,kind=kind.replace('_v2','_v1'),elapsed_ns=elapsed_ns,
            allowance_seconds=600,within_allowance=passed,boundary=LEGACY_BOUNDARY)
    value=dict(schema_version=2,kind=kind,execution_policy=results_first_policy(),elapsed_ns=elapsed_ns,
               boundary=BOUNDARY,report_manifest=manifest)
    validate_receipt(value,kind,manifest=manifest)
    return value


def validate_receipt(value,kind,*,manifest=None):
    fields(value,{'schema_version','kind','execution_policy','elapsed_ns','boundary','report_manifest'},'operation receipt')
    if (type(value['schema_version']) is not int or value['schema_version']!=2 or
            kind not in KINDS or value['kind']!=kind or value['boundary']!=BOUNDARY):
        raise ValueError('unknown operation receipt version/kind/boundary')
    elapsed_gate(validate_execution_policy(value['execution_policy']),elapsed_ns=value['elapsed_ns'])
    fields(value['report_manifest'],{'path','sha256'},'operation manifest reference')
    if value['report_manifest']!=manifest:raise IntegrityError('operation belongs to another report manifest')
    if len(canonical(value))>65536:raise IntegrityError('operation terminal receipt exceeds byte bound')
    return value


def read_report_operation(output,manifest,manifest_ref,*,family,report_read=None):
    operation=manifest.get('operation')
    fields(operation,{'path','kind','execution_policy'},'report operation descriptor')
    validate_execution_policy(operation['execution_policy'])
    if operation!=descriptor(family):raise ValueError('unknown report operation descriptor')
    path=Path(output)/'report-operation.json'
    if path.stat().st_size>65536:raise IntegrityError('operation terminal receipt exceeds actual byte bound')
    if report_read is None:
        if path.is_symlink():raise IntegrityError('symlinked operation receipt')
        ref=dict(path=str(path.resolve()),sha256=file_hash(path));value=read_json(path)
    else:
        ref=report_read.pin(path);value=report_read.json(ref,retain=True)
    raw=path.read_bytes() if report_read is None else report_read.bytes(ref)
    if len(raw)>65536:raise IntegrityError('operation terminal receipt exceeds actual byte bound')
    validate_receipt(value,f'{family}_report_operation_v2',manifest=manifest_ref)
    return ref


def read_legacy_report_operation(output,*,report_read=None):
    path=Path(output)/'report-operation.json'
    if not path.exists() and not path.is_symlink():return
    value=read_json(path) if report_read is None else report_read.read_input(path)
    fields(value,{'schema_version','kind','elapsed_ns','allowance_seconds','within_allowance','boundary'},'legacy report operation')
    if (type(value['schema_version']) is not int or value['schema_version']!=1 or
            value['kind']!='trajectory_report_operation_v1' or type(value['allowance_seconds']) is not int or
            value['allowance_seconds']!=600 or type(value['within_allowance']) is not bool or value['boundary']!=LEGACY_BOUNDARY):
        raise ValueError('unknown or mixed legacy report operation')
    from .execution_policy import policy_for_config
    passed=elapsed_gate(policy_for_config(dict(schema_version=1)),elapsed_ns=value['elapsed_ns'],legacy_limit_ns=600*10**9)
    if value['within_allowance']!=passed:raise IntegrityError('legacy operation elapsed outcome changed')
