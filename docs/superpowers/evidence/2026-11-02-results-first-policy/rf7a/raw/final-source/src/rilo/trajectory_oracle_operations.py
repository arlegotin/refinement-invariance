"""Independent oracle operation evidence; never a replacement scientific verdict."""
from pathlib import Path
import re
from .artifacts import IntegrityError, _atomic_write
from .configuration import fields, read_json
from .execution_policy import validate_execution_policy, elapsed_gate, results_first_policy
from .provenance import canonical, digest, file_hash, ROOT
from .trajectory_evidence import file_reference, verify_file, read_stage_receipt

KIND='trajectory_oracle_operation_v2'
BOUNDARY='independent audit or cache readback and scientific receipt publication; excludes bounded terminal operation receipt and pointer preparation and write'
FIELDS={'schema_version','kind','mode','config','configuration_hash','source_tree_hash','execution_policy',
        'protocol','oracle','elapsed_ns','boundary','implementation_source_manifest','implementation_source_tree_hash'}



def _implementation_source_manifest():
    """Static code identity only: no environment discovery, science or RNG."""
    paths=sorted(set(ROOT.glob('src/rilo/**/*.py'))|set(ROOT.glob('tests/**/*.py'))|{ROOT/'bootstrap_smoke.py',ROOT/'pyproject.toml'})
    return {str(path.relative_to(ROOT)):file_hash(path) for path in paths}


def _validate_implementation_identity(manifest,sha):
    required={'src/rilo/trajectory_oracle_operations.py','src/rilo/trajectory_oracle.py',
              'src/rilo/trajectory_protocol.py','src/rilo/trajectory_evidence.py',
              'src/rilo/execution_policy.py','src/rilo/artifacts.py',
              'src/rilo/configuration.py','src/rilo/provenance.py','bootstrap_smoke.py','pyproject.toml'}
    if type(manifest) is not dict or not required<=set(manifest):
        raise ValueError('operation implementation manifest omits required checker components')
    for name,value in manifest.items():
        if type(name) is not str or type(value) is not str or not re.fullmatch('[0-9a-f]{64}',value):
            raise ValueError('invalid operation implementation source entry')
        path=Path(name)
        if (path.is_absolute() or '..' in path.parts or path.as_posix()!=name or
                name not in ('bootstrap_smoke.py','pyproject.toml') and not
                (path.suffix=='.py' and (name.startswith('src/rilo/') or name.startswith('tests/')))):
            raise ValueError('unsafe operation implementation source path')
    if type(sha) is not str or sha!=digest(manifest):
        raise IntegrityError('operation implementation manifest digest changed')


def _validate(value,*,report_read=None):
    fields(value,FIELDS,'oracle operation')
    if (type(value['schema_version']) is not int or value['schema_version']!=2 or value['kind']!=KIND or
            value['mode'] not in ('fresh_independent_audit','cached_receipt_readback') or value['boundary']!=BOUNDARY):
        raise ValueError('unknown oracle operation version/kind/mode/boundary')
    elapsed_gate(validate_execution_policy(value['execution_policy']),elapsed_ns=value['elapsed_ns'])
    _validate_implementation_identity(value['implementation_source_manifest'],value['implementation_source_tree_hash'])
    from .trajectory_protocol import validate_protocol
    config=value['config']
    fields(value['protocol'],{'path','sha256'},'oracle operation protocol')
    fields(value['oracle'],{'path','sha256','kind'},'oracle operation science')
    if value['oracle']['kind']!='trajectory_oracle_v1':raise ValueError('oracle operation requires exact numerical kind')
    if value['protocol']['path']!=str(Path(config['protocol_path']).resolve()):raise IntegrityError('oracle operation protocol location changed')
    protocol=(read_json(verify_file(value['protocol'])) if report_read is None else report_read.json(value['protocol'],retain=True))
    validate_protocol(protocol) if report_read is None else report_read.protocol(protocol)
    numerical=(read_stage_receipt(value['oracle'],'trajectory_oracle_v1')[0] if report_read is None else report_read.stage_payload(value['oracle'],kind='trajectory_oracle_v1'))
    if (protocol['config']!=config or digest(config)!=value['configuration_hash'] or
            protocol['provenance']['source_tree_hash']!=value['source_tree_hash'] or
            numerical['configuration_hash']!=value['configuration_hash'] or numerical['provenance']!=protocol['provenance']):
        raise IntegrityError('oracle operation config/source/scientific receipt mismatch')
    if 'config' in numerical and numerical['config']!=config:raise IntegrityError('oracle operation science config mismatch')
    root=Path(config['artifact_root']).resolve()
    if Path(numerical['artifact_root']).resolve()!=root:raise IntegrityError('oracle operation root mismatch')
    if len(canonical(value))>65536:raise IntegrityError('oracle terminal operation exceeds byte bound')
    return value


def read_oracle_operation(ref,*,report_read=None):
    fields(ref,{'path','sha256','kind'},'oracle operation reference')
    if ref['kind']!=KIND:raise ValueError('unknown oracle operation reference kind')
    if Path(ref['path']).stat().st_size>65536:raise IntegrityError('oracle terminal receipt exceeds actual byte bound')
    plain=dict(path=ref['path'],sha256=ref['sha256'])
    value=(read_json(verify_file(plain)) if report_read is None else report_read.json(plain,retain=True))
    _validate(value,report_read=report_read)
    expected=Path(value['config']['artifact_root']).resolve()/'trajectory_evidence'/('oracle-operation-'+digest(value)+'.json')
    if Path(ref['path'])!=expected or ref['sha256']!=digest(value):
        raise IntegrityError('oracle operation canonical namespace/bytes changed')
    if len(canonical(value))+len(canonical(ref))>65536:
        raise IntegrityError('oracle terminal receipt and pointer exceed byte bound')
    return value


def publish_oracle_operation(config,oracle,*,mode,started,clock):
    """Prepare all bulk references before measuring the final observation."""
    root=Path(config['artifact_root']);directory=root/'trajectory_evidence';directory.mkdir(parents=True,exist_ok=True)
    from .trajectory_protocol import validate_protocol
    protocol_ref=file_reference(config['protocol_path']);protocol=read_json(verify_file(protocol_ref));validate_protocol(protocol)
    implementation=_implementation_source_manifest()
    value=dict(schema_version=2,kind=KIND,mode=mode,config=config,configuration_hash=digest(config),
        source_tree_hash=protocol['provenance']['source_tree_hash'],execution_policy=results_first_policy(),
        protocol=protocol_ref,oracle=oracle,elapsed_ns=0,boundary=BOUNDARY,
        implementation_source_manifest=implementation,implementation_source_tree_hash=digest(implementation))
    _validate(value)
    value['elapsed_ns']=clock()-started
    elapsed_gate(validate_execution_policy(value['execution_policy']),elapsed_ns=value['elapsed_ns'])
    raw=canonical(value);path=directory/('oracle-operation-'+digest(value)+'.json')
    ref=dict(path=str(path.resolve()),sha256=digest(value),kind=KIND);pointer=canonical(ref)
    if len(raw)+len(pointer)>65536:raise IntegrityError('oracle terminal receipt and pointer exceed byte bound')
    _atomic_write(path,raw,immutable=True);_atomic_write(root/'oracle-operation.json',pointer)
    return ref
