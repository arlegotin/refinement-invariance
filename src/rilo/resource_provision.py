"""Measured capacity observations, immutable forecasts and append-only provisions.

A provision is an estimate, not a promise about future precision or capacity.
Readers of historical receipts never substitute today's RSS/free space. Live
boundaries additionally inventory current bytes and check available headroom.
"""
import hashlib
import resource
import shutil
import sys
from pathlib import Path

from .artifacts import _atomic_write
from .configuration import fields, read_json, validate_config
from .execution_policy import policy_for_config, validate_execution_policy
from .provenance import ROOT, canonical, digest, file_hash

PURPOSES={'current_work','confirmation','equal_n_replication','inference','publication'}
PRECISION='estimate_requires_append_only_reprovisioning'


def _integer(value, name, *, minimum=0):
    if type(value) is not int or value<minimum:raise ValueError(f'{name} must be an integer >= {minimum}')
    return value


def _hash(value):
    if type(value) is not str or len(value)!=64 or any(c not in '0123456789abcdef' for c in value):
        raise ValueError('invalid SHA256')
    return value


def _path(value):
    if not isinstance(value,(str,Path)) or not str(value):raise ValueError('path required')
    path=Path(value).absolute()
    if any(p.is_symlink() for p in (path,*path.parents)):raise ValueError('symlink storage/evidence path')
    return path.resolve()


def _reference(path):
    return dict(path=str(_path(path)),sha256=file_hash(path))


def _read_reference(ref):
    fields(ref,{'path','sha256'},'immutable reference');_hash(ref['sha256'])
    path=_path(ref['path'])
    if str(path)!=ref['path'] or not path.is_file() or file_hash(path)!=ref['sha256']:
        raise ValueError('immutable reference bytes/path changed')
    return read_json(path)


def source_manifest():
    """The identical scientific source set used by build_provenance; no probes."""
    paths=sorted(set(ROOT.glob('src/rilo/**/*.py'))|set(ROOT.glob('tests/**/*.py'))|{ROOT/'bootstrap_smoke.py',ROOT/'pyproject.toml'})
    return {str(p.relative_to(ROOT)):file_hash(p) for p in paths}


def _peak_rss():
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024))


def memory_admission(discovery):
    hardware=discovery['hardware'];physical=hardware['physical_memory_bytes'];available=hardware['available_memory_bytes']
    if physical.get('status') not in ('measured','estimate'):raise ValueError('physical memory measurement required')
    capacity=_integer(physical['value'],'physical memory',minimum=1)
    allowance=capacity//2
    usable=available.get('status') in ('measured','estimate') and type(available.get('value')) is int and available['value']>0
    if usable:allowance=min(allowance,available['value']*7//10)
    if allowance<=0:raise ValueError('no safe measured memory allowance')
    return dict(allowance_bytes=allowance,physical_memory_bytes=capacity,
        available_memory_bytes=available['value'] if usable else None,
        available_policy='measured_available_fraction' if usable else 'physical_half_only_available_unavailable',
        available_observation=available)


def _roots(values):
    if not isinstance(values,list) or not values:raise ValueError('storage roots required')
    paths=sorted(set(_path(p) for p in values),key=str)
    if any(not p.is_dir() for p in paths):raise ValueError('storage roots must exist')
    # A nested mount is a separate capacity domain, even under an inventoried
    # ancestor. Only a same-device nearest declared ancestor makes it redundant.
    return [p for p in paths if not any(parent in paths for parent in p.parents) or
        next(parent for parent in p.parents if parent in paths).stat().st_dev!=p.stat().st_dev]


def _declared_device(path, roots):
    owners=[Path(root) for root in roots if path.is_relative_to(root)]
    if not owners:raise ValueError('path outside declared storage roots')
    owner=max(owners,key=lambda root:len(root.parts))
    device=owner.stat().st_dev
    if path.stat().st_dev!=device:raise ValueError('undeclared filesystem crossing requires an explicit storage root')
    return device


def _inventory(roots):
    records={};seen_paths=set()
    for root in roots:
        for path in sorted(root.rglob('*')):
            if path in seen_paths:continue
            seen_paths.add(path)
            if path.is_symlink():raise ValueError('symlink in retained inventory')
            _declared_device(path,roots)
            if path.is_dir():continue
            if not path.is_file():raise ValueError('nonregular retained inventory entry')
            stat=path.stat();key=(stat.st_dev,stat.st_ino)
            if key not in records:
                hashed=hashlib.sha256()
                with path.open('rb') as stream:
                    for chunk in iter(lambda:stream.read(1024*1024),b''):hashed.update(chunk)
                after=path.stat()
                if (stat.st_size,stat.st_mtime_ns,stat.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino):
                    raise ValueError('inventory changed during measurement')
                records[key]=dict(device=stat.st_dev,inode=stat.st_ino,bytes=stat.st_size,sha256=hashed.hexdigest(),paths=[])
            records[key]['paths'].append(str(path))
    return dict(schema_version=1,storage_roots=[str(r) for r in roots],files=sorted(records.values(),key=lambda r:r['paths'][0]))


def _validate_inventory(value,roots):
    fields(value,{'schema_version','storage_roots','files'},'inventory')
    if type(value['schema_version']) is not int or value['schema_version']!=1 or value['storage_roots']!=roots:raise ValueError('inventory identity')
    if not isinstance(value['files'],list):raise ValueError('inventory files')
    seen=set();identities=set();occupied={}
    for row in value['files']:
        fields(row,{'device','inode','bytes','sha256','paths'},'inventory file')
        for key in ('device','inode','bytes'):_integer(row[key],key)
        _hash(row['sha256']);identity=(row['device'],row['inode'])
        if identity in identities:raise ValueError('double-counted inventory file')
        identities.add(identity)
        if not isinstance(row['paths'],list) or not row['paths']:raise ValueError('inventory paths')
        for name in row['paths']:
            path=_path(name)
            if str(path)!=name or name in seen or not any(path.is_relative_to(root) for root in map(Path,roots)):
                raise ValueError('duplicate/foreign inventory path')
            owner=max((Path(root) for root in roots if path.is_relative_to(root)),key=lambda root:len(root.parts))
            if row['device']!=owner.stat().st_dev:raise ValueError('inventory device lacks declared root coverage')
            seen.add(name)
        occupied[row['device']]=occupied.get(row['device'],0)+row['bytes']
    return occupied


def _plan(value,roots):
    fields(value,{'stage','fixed_n','estimates','unknown','precision_work'},'planned bytes')
    if value['stage'] not in ('pre_pilot','protected') or value['precision_work']!=PRECISION:raise ValueError('forecast stage/precision policy')
    if value['stage']=='pre_pilot':
        if value['fixed_n'] is not None:raise ValueError('pre-pilot forecast cannot fix N')
    else:_integer(value['fixed_n'],'fixed N',minimum=1)
    if not isinstance(value['estimates'],list) or not value['estimates']:raise ValueError('forecast estimates')
    if not isinstance(value['unknown'],list) or len(set(value['unknown']))!=len(value['unknown']) or not set(value['unknown'])<=PURPOSES:raise ValueError('unknown forecast requirements')
    seen=set();totals={}
    for row in value['estimates']:
        fields(row,{'purpose','root','bytes'},'forecast estimate')
        if row['purpose'] not in PURPOSES or row['purpose'] in seen:raise ValueError('duplicate/unknown forecast purpose')
        seen.add(row['purpose']);_integer(row['bytes'],'estimated bytes')
        path=_path(row['root'])
        if str(path)!=row['root'] or not path.is_dir() or not any(path.is_relative_to(root) for root in map(Path,roots)):
            raise ValueError('forecast destination not inventoried')
        device=_declared_device(path,roots);totals[device]=totals.get(device,0)+row['bytes']
    if set(value['unknown']) & seen:raise ValueError('forecast requirement both known and unknown')
    required={'confirmation','equal_n_replication','inference','publication'}
    if not required<=seen|set(value['unknown']):raise ValueError('omitted remaining-work forecast')
    if value['stage']=='protected' and (not required<=seen or value['unknown']):raise ValueError('protected forecast requires complete N-dependent estimates')
    return totals


def _config(config):
    config=validate_config(config)
    if policy_for_config(config).wall_clock_termination:raise ValueError('measured provision requires results-first config')
    return config


def _frozen_n(config, plan):
    if plan['stage']!='protected':return
    fixed=config.get('statistics',{}).get('fixed_n') if 'kind' in config else (len(config['suite_ids']) if config['phase']=='confirmatory' else None)
    if fixed is not None and plan['fixed_n']!=fixed:raise ValueError('provision cannot contradict configured fixed N')


def _retain_paths(inventory):
    if any(not _path(p).is_file() for row in inventory['files'] for p in row['paths']):
        raise ValueError('retained inventory path deleted')


def prepare_resource_provision(config, *, discovery, storage_roots, planned_bytes, output, previous=None):
    config=_config(config);output=_path(output)
    if output.exists():raise ValueError('provision publication is immutable')
    roots=_roots(storage_roots);names=[str(r) for r in roots]
    if not any(output.is_relative_to(r) for r in roots):raise ValueError('provision publication destination omitted from inventory')
    if not any(_path(config['artifact_root']).is_relative_to(r) for r in roots):raise ValueError('artifact root omitted from retained inventory')
    memory=memory_admission(discovery);peak=_peak_rss()
    if peak>memory['allowance_bytes']:raise ValueError('measured RSS exceeds safe memory allowance')
    planned=_plan(planned_bytes,names);_frozen_n(config,planned_bytes);manifest=source_manifest()
    prior=None
    if previous is not None:
        prior=validate_resource_provision(previous,config=config)
        if prior['source_tree_hash']!=digest(manifest):raise ValueError('reprovision source changed')
        if not all(any(Path(old).is_relative_to(r) for r in roots) for old in prior['storage_roots']):raise ValueError('reprovision cannot remove retained roots')
        _retain_paths(_read_reference(prior['inventory']))
        if prior['planned_bytes']['fixed_n'] is not None and prior['planned_bytes']['fixed_n']!=planned_bytes['fixed_n']:
            raise ValueError('reprovision cannot change frozen N')
    inventory=_inventory(roots);occupied=_validate_inventory(inventory,names)
    devices={r.stat().st_dev for r in roots}
    if not (set(occupied)|set(planned))<=devices:raise ValueError('unrepresented inventory/forecast filesystem')
    filesystems=[]
    for device in sorted(devices):
        device_roots=[str(r) for r in roots if r.stat().st_dev==device]
        free=_integer(shutil.disk_usage(device_roots[0]).free,'free bytes')
        growth=free*7//10;used=occupied.get(device,0)
        if planned.get(device,0)>growth:raise ValueError('planned retained growth exceeds safe free capacity')
        filesystems.append(dict(device=device,roots=device_roots,free_bytes=free,occupied_bytes=used,
            permitted_growth_bytes=growth,envelope_bytes=used+growth,planned_growth_bytes=planned.get(device,0)))
    output.parent.mkdir(parents=True,exist_ok=True)
    inventory_path=output.with_suffix('.inventory.json');measurement_path=output.with_suffix('.measurement.json')
    _atomic_write(inventory_path,canonical(inventory),immutable=True);inventory_ref=_reference(inventory_path)
    measurement=dict(schema_version=1,discovery=discovery,inventory=inventory_ref,filesystems=filesystems,memory=memory,peak_rss_bytes=peak)
    _atomic_write(measurement_path,canonical(measurement),immutable=True)
    value=dict(schema_version=1,kind='resource_provision_v1',configuration_hash=digest(config),
        source_tree_hash=digest(manifest),source_manifest=manifest,execution_policy=config['execution_policy'],
        policy_hash=digest(config['execution_policy']),storage_roots=names,inventory=inventory_ref,
        measurement=_reference(measurement_path),memory=memory,filesystems=filesystems,planned_bytes=planned_bytes,
        reserve_policy=config['resources']['storage_policy'],previous=previous)
    _atomic_write(output,canonical(value),immutable=True)
    return _reference(output)


def validate_resource_provision(ref, *, config, live=False):
    config=_config(config)
    if type(live) is not bool:raise ValueError('live must be bool')
    chain=[];seen=set();current=ref
    while current is not None:
        value=_read_reference(current)
        if current['path'] in seen:raise ValueError('cyclic provision history')
        seen.add(current['path']);chain.append(value)
        fields(value,{'schema_version','kind','configuration_hash','source_tree_hash','source_manifest','execution_policy','policy_hash',
            'storage_roots','inventory','measurement','memory','filesystems','planned_bytes','reserve_policy','previous'},'resource provision')
        if type(value['schema_version']) is not int or value['schema_version']!=1 or value['kind']!='resource_provision_v1':raise ValueError('provision kind/version')
        validate_execution_policy(value['execution_policy'])
        if value['configuration_hash']!=digest(config) or value['execution_policy']!=config['execution_policy'] or value['policy_hash']!=digest(config['execution_policy']):raise ValueError('provision config/policy mismatch')
        manifest=value['source_manifest']
        if not isinstance(manifest,dict) or not manifest or any(not isinstance(k,str) for k in manifest):raise ValueError('source manifest')
        for hashed in manifest.values():_hash(hashed)
        if value['source_tree_hash']!=digest(manifest):raise ValueError('source manifest hash mismatch')
        roots=value['storage_roots']
        if roots!=[str(r) for r in _roots(roots)] or not any(_path(config['artifact_root']).is_relative_to(r) for r in map(Path,roots)):raise ValueError('storage roots incomplete/noncanonical')
        inventory=_read_reference(value['inventory']);occupied=_validate_inventory(inventory,roots)
        measurement=_read_reference(value['measurement'])
        fields(measurement,{'schema_version','discovery','inventory','filesystems','memory','peak_rss_bytes'},'resource measurement')
        if type(measurement['schema_version']) is not int or measurement['schema_version']!=1:raise ValueError('measurement version')
        if measurement['inventory']!=value['inventory'] or measurement['filesystems']!=value['filesystems'] or measurement['memory']!=value['memory']:raise ValueError('measurement binding mismatch')
        if value['memory']!=memory_admission(measurement['discovery']):raise ValueError('memory allowance inconsistent')
        if _integer(measurement['peak_rss_bytes'],'peak RSS')>value['memory']['allowance_bytes']:raise ValueError('initial RSS exceeds allowance')
        if value['reserve_policy']!=config['resources']['storage_policy']:raise ValueError('storage reserve policy')
        planned=_plan(value['planned_bytes'],roots);_frozen_n(config,value['planned_bytes']);devices=set()
        if not isinstance(value['filesystems'],list):raise ValueError('filesystem observations')
        for fs in value['filesystems']:
            fields(fs,{'device','roots','free_bytes','occupied_bytes','permitted_growth_bytes','envelope_bytes','planned_growth_bytes'},'filesystem observation')
            for k in set(fs)-{'roots'}:_integer(fs[k],k)
            device=fs['device']
            if device in devices or fs['roots']!=[r for r in roots if Path(r).stat().st_dev==device]:raise ValueError('filesystem roots duplicated/missing')
            devices.add(device)
            if (fs['occupied_bytes']!=occupied.get(device,0) or fs['permitted_growth_bytes']!=fs['free_bytes']*7//10 or
                fs['envelope_bytes']!=fs['occupied_bytes']+fs['permitted_growth_bytes'] or fs['planned_growth_bytes']!=planned.get(device,0) or fs['planned_growth_bytes']>fs['permitted_growth_bytes']):raise ValueError('filesystem accounting inconsistent')
        if devices!={Path(r).stat().st_dev for r in roots} or not (set(occupied)|set(planned))<=devices:raise ValueError('filesystem coverage incomplete')
        current=value['previous']
    for newer,older in zip(chain,chain[1:]):
        if newer['source_tree_hash']!=older['source_tree_hash']:raise ValueError('reprovision source changed')
        if not all(any(Path(old).is_relative_to(root) for root in map(Path,newer['storage_roots'])) for old in older['storage_roots']):raise ValueError('reprovision removed roots')
        if older['planned_bytes']['fixed_n'] is not None and newer['planned_bytes']['fixed_n']!=older['planned_bytes']['fixed_n']:raise ValueError('reprovision changed N')
    result=chain[0]
    if live:
        if result['source_tree_hash']!=digest(source_manifest()):raise ValueError('live source changed')
        for prior in chain:_retain_paths(_read_reference(prior['inventory']))
        observation=observe_resources(result)
        if not observation['memory_satisfied'] or not observation['storage_satisfied']:raise ValueError('live measured memory/storage shortage')
    return result


def _physical_inventory(roots):
    """Current capacity metadata only; immutable snapshots still hash payloads."""
    records={};seen=set()
    for root in roots:
        _path(root)
        for path in root.rglob('*'):
            if path in seen:continue
            seen.add(path)
            if path.is_symlink():raise ValueError('symlink in retained inventory')
            _declared_device(path,roots)
            if path.is_dir():continue
            if not path.is_file():raise ValueError('nonregular retained inventory entry')
            stat=path.stat();key=(stat.st_dev,stat.st_ino)
            records[key]=stat.st_size
    occupied={}
    for (device,inode),size in records.items():occupied[device]=occupied.get(device,0)+size
    return occupied


def observe_resources(provision):
    """Raw current physical observations; callers bind the validated provision."""
    _retain_paths(_read_reference(provision['inventory']))
    occupied=_physical_inventory([Path(r) for r in provision['storage_roots']]);filesystems=[]
    devices=[fs['device'] for fs in provision['filesystems']]
    planned=_plan(provision['planned_bytes'],provision['storage_roots'])
    if (len(set(devices))!=len(devices) or set(devices)!={Path(r).stat().st_dev for r in provision['storage_roots']} or
        not (set(occupied)|set(planned))<=set(devices)):raise ValueError('live filesystem coverage incomplete')
    for fs in provision['filesystems']:
        used=occupied.get(fs['device'],0);free=_integer(shutil.disk_usage(fs['roots'][0]).free,'free bytes')
        # Leave the originally recorded 30% reserve intact even if another
        # process consumes space. Consumed growth is not counted twice.
        remaining=max(0,fs['planned_growth_bytes']-max(0,used-fs['occupied_bytes']))
        satisfied=used<=fs['envelope_bytes'] and free>=remaining+fs['free_bytes']-fs['permitted_growth_bytes']
        filesystems.append(dict(device=fs['device'],occupied_bytes=used,free_bytes=free,remaining_planned_bytes=remaining,storage_satisfied=satisfied))
    peak=_peak_rss();allowance=provision['memory']['allowance_bytes']
    return dict(memory_allowance_bytes=allowance,whole_run_peak_rss_bytes=peak,memory_satisfied=peak<=allowance,
        filesystems=filesystems,storage_satisfied=all(fs['storage_satisfied'] for fs in filesystems))


def active_resource_provision(config):
    """Field adoption ledger: contiguous 000000.json, 000001.json, ... receipts."""
    folder=_path(config['artifact_root'])/'resource-provisions'
    paths=sorted(p for p in folder.glob('*.json') if len(p.stem)==6 and p.stem.isdigit())
    if not paths:raise ValueError('field work requires an adopted resource provision')
    previous=None
    for index,path in enumerate(paths):
        if path.name!=f'{index:06d}.json':raise ValueError('noncontiguous provision adoption history')
        ref=_reference(path);value=validate_resource_provision(ref,config=config)
        if value['previous']!=previous:raise ValueError('provision adoption predecessor mismatch')
        previous=ref
    return previous
