"""Content provenance with stable identity separated from volatile observations."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from .environment import discover
from .artifacts import IntegrityError, _atomic_write

ROOT=Path(__file__).resolve().parents[2]


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stable_environment(record):
    """v1: OS/interpreter/dependencies/BLAS/layout/threads + stable hardware values.

    Observation date, storage, available memory, power observations and capability
    residual magnitudes do not define identity. Capabilities are rechecked each run.
    """
    keys=('model','chip','native_architecture','physical_memory_bytes','physical_cpu_count','translated_process')
    return {'schema_version':1,'identity_policy':'scientific_runtime_v1',
            **{k:record[k] for k in ('os','interpreter','dependencies','blas','layout','threads')},
            'hardware':{k:record['hardware'][k]['value'] for k in keys}}


def build_provenance(config):
    if config.get('kind')=='trajectory_config_v2':
        from .trajectory_config import validate_trajectory_config
        config=validate_trajectory_config(config)
    elif config.get('schema_version')==2:
        from .configuration import validate_config
        config=validate_config(config)
    with tempfile.TemporaryDirectory() as tmp:
        record=discover(Path(tmp)/'environment.json',**({'execution_policy':config['execution_policy']} if config.get('schema_version')==2 else {}))
    paths=sorted(set(ROOT.glob('src/rilo/**/*.py'))|set(ROOT.glob('tests/**/*.py'))|{ROOT/'bootstrap_smoke.py',ROOT/'pyproject.toml'})
    source={str(p.relative_to(ROOT)):file_hash(p) for p in paths}
    generator_paths=['src/rilo/generators.py','data/manifests/main_population.json','data/manifests/seed_maps.json']
    if config.get('kind') in ('trajectory_config_v1','trajectory_config_v2'):
        generator_paths += ['src/rilo/trajectory_tasks.py','src/rilo/trajectory_config.py',
                            'data/manifests/trajectory_population.json','data/manifests/trajectory_seed_maps.json']
    generators={name:file_hash(ROOT/name) for name in generator_paths}
    dependencies={'lock_sha256':file_hash(ROOT/'requirements.lock.txt'),'installed':record['dependencies']}
    stable=stable_environment(record)
    provenance={'schema_version':1,'source_tree_hash':digest(source),'configuration_hash':digest(config),
                'generator_hash':digest(generators),'dependencies_hash':digest(dependencies),'environment_hash':digest(stable)}
    if config.get('kind') in ('trajectory_config_v1','trajectory_config_v2'):
        if config.get('row_schema') != 'trajectory_v1':
            raise ValueError('trajectory configuration requires trajectory_v1 row schema')
        provenance['row_schema'] = 'trajectory_v1'
    try: revision=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
    except (OSError,subprocess.SubprocessError): revision=None
    evidence={'schema_version':1,'source_manifest':source,'generator_manifest':generators,'dependencies':dependencies,
              'stable_environment':stable,'discovery':record,'git_revision':revision}
    return provenance,evidence


def write_evidence(root,evidence):
    destination=Path(root)/'provenance'; destination.mkdir(exist_ok=True)
    for previous in destination.glob('*.json'):
        if previous.is_symlink() or previous.stem!=hashlib.sha256(previous.read_bytes()).hexdigest():
            raise IntegrityError('corrupt content-addressed provenance evidence')
    raw=canonical(evidence); path=destination/(hashlib.sha256(raw).hexdigest()+'.json')
    # Evidence is content-addressed; it never participates in stable resume equality.
    if path.exists() and path.read_bytes()!=raw: raise IntegrityError('provenance evidence hash conflict')
    if not path.exists(): _atomic_write(path,raw,immutable=True)
    return str(path)
