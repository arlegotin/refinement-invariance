"""Measured capacity observations, immutable forecasts and append-only provisions.

A provision is an estimate, not a promise about future precision or capacity.
Readers of historical receipts never substitute today's RSS/free space. Live
boundaries additionally inventory current bytes and check available headroom.
"""
import hashlib
import os
import stat
import resource
import shutil
import sys
from pathlib import Path

from .artifacts import _atomic_write, _sync_directory
from . import resource_inventory as _inventory_io
from .resource_inventory import (_InventoryWorkspace, InventoryResourceError, _scan_inventory,
    _stage_inventory, _publish_inventory, _read_inventory, _stream_hash)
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


def _validate_resource_provision_v1(ref, *, config, live=False):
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
        observation=_observe_resources_v1(result)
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


def _observe_resources_v1(provision):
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


def _v2_shape(value):
    fields(value,{'schema_version','kind','configuration_hash','source_tree_hash','source_manifest','execution_policy','policy_hash',
        'storage_roots','inventory','measurement','memory','filesystems','planned_bytes','reserve_policy','previous'},'resource provision')
    if type(value['schema_version']) is not int or value['schema_version']!=2 or value['kind']!='resource_provision_v2':
        raise ValueError('new live provision requires homogeneous resource provision v2')


def _v2_header(value, config):
    _v2_shape(value)
    validate_execution_policy(value['execution_policy'])
    if value['configuration_hash']!=digest(config) or value['execution_policy']!=config['execution_policy'] or value['policy_hash']!=digest(config['execution_policy']):raise ValueError('provision config/policy mismatch')
    manifest=value['source_manifest']
    if not isinstance(manifest,dict) or not manifest or any(not isinstance(k,str) for k in manifest):raise ValueError('source manifest')
    for hashed in manifest.values():_hash(hashed)
    if value['source_tree_hash']!=digest(manifest):raise ValueError('source manifest hash mismatch')
    roots=value['storage_roots']
    if roots!=[str(r) for r in _roots(roots)] or not any(_path(config['artifact_root']).is_relative_to(r) for r in map(Path,roots)):raise ValueError('storage roots incomplete/noncanonical')
    return [Path(r) for r in roots]


def _v2_guard_metadata(value, config):
    """Validate small admitted limits before allocating any live work state."""
    roots=value['storage_roots']
    measurement=_read_reference(value['measurement'])
    fields(measurement,{'schema_version','discovery','inventory','filesystems','memory','peak_rss_bytes'},'resource measurement')
    if type(measurement['schema_version']) is not int or measurement['schema_version']!=2:raise ValueError('measurement version')
    if measurement['inventory']!=value['inventory'] or measurement['filesystems']!=value['filesystems'] or measurement['memory']!=value['memory']:raise ValueError('measurement binding mismatch')
    memory=value['memory']
    fields(memory,{'allowance_bytes','physical_memory_bytes','available_memory_bytes','available_policy','available_observation'},'memory admission')
    for name in ('allowance_bytes','physical_memory_bytes'):_integer(memory[name],name,minimum=1)
    if memory['available_memory_bytes'] is not None:_integer(memory['available_memory_bytes'],'available memory',minimum=1)
    try:expected_memory=memory_admission(measurement['discovery'])
    except (KeyError,TypeError,AttributeError) as error:raise ValueError('invalid memory discovery observation') from error
    if memory!=expected_memory:raise ValueError('memory allowance inconsistent')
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
        if (fs['permitted_growth_bytes']!=fs['free_bytes']*7//10 or
            fs['envelope_bytes']!=fs['occupied_bytes']+fs['permitted_growth_bytes'] or fs['planned_growth_bytes']!=planned.get(device,0) or fs['planned_growth_bytes']>fs['permitted_growth_bytes']):raise ValueError('filesystem accounting inconsistent')
    if devices!={Path(r).stat().st_dev for r in roots} or not set(planned)<=devices:raise ValueError('filesystem coverage incomplete')

def _v2_accounting(value, config, occupied):
    _v2_guard_metadata(value,config)
    devices={fs['device'] for fs in value['filesystems']}
    if not set(occupied)<=devices:raise ValueError('filesystem coverage incomplete')
    for fs in value['filesystems']:
        if fs['occupied_bytes']!=occupied.get(fs['device'],0):raise ValueError('filesystem accounting inconsistent')



def _hold_path(descriptor):
    path=Path(descriptor)
    return path.with_name('.'+path.name+'.provision-pending')


def _v2_outer(ref, value, *, admission):
    _v2_shape(value)
    fields(value['inventory'],{'path','sha256'},'inventory reference')
    _hash(value['inventory']['sha256'])
    descriptor=Path(ref['path']).with_suffix('.inventory.json')
    if value['inventory']['path']!=str(descriptor):raise ValueError('provision inventory descriptor path binding')
    if admission and os.path.lexists(_hold_path(descriptor)):
        raise ValueError(f'provision pending publication hold: {_hold_path(descriptor)}')


def _guards(roots, *, planned=None, provision=None):
    if provision is not None:
        return {fs['device']:dict(root=Path(fs['roots'][0]),free_bytes=fs['free_bytes'],
            reserve_bytes=fs['free_bytes']-fs['permitted_growth_bytes'],envelope_bytes=fs['envelope_bytes'],
            retained_baseline_bytes=fs['occupied_bytes'],planned_growth_bytes=fs['planned_growth_bytes'])
            for fs in provision['filesystems']}
    result={}
    for root in roots:
        device=root.stat().st_dev
        if device in result:continue
        free=_integer(shutil.disk_usage(root).free,'free bytes')
        result[device]=dict(root=root,free_bytes=free,reserve_bytes=free-free*7//10,
            envelope_bytes=None,retained_baseline_bytes=0,planned_growth_bytes=(planned or {}).get(device,0))
    return result


def _workspace(roots, *, parent=None, guards=None, allowance=None, hold=None, memory_bytes=67108864):
    # Cold reading has its own bounded operation budget. It neither discovers
    # hardware nor replaces historical memory/free observations in arithmetic.
    if allowance is None:
        starting_peak=_inventory_io._peak_rss()
        allowance=starting_peak+2*67108864
    else:starting_peak=_peak_rss()
    working=min(_integer(memory_bytes,'working memory',minimum=1),67108864,(allowance-starting_peak)//2)
    if working<=0:raise InventoryResourceError('inventory memory shortage: no working allowance')
    return _InventoryWorkspace(parent or roots[0],memory_bytes=working,allowance_bytes=allowance,
        guards=_guards(roots) if guards is None else guards,publication_hold=hold)


def _history_key(workspace, path, *, prefix=b'chain:'):
    key=prefix+str(path).encode('utf-32-be','surrogatepass')
    if workspace.connection.execute('SELECT 1 FROM history WHERE key=?',(key,)).fetchone():
        raise ValueError('cyclic provision history')
    workspace._mutate('INSERT INTO history VALUES (?)',(key,))


def _adjacent(newer,older):
    if newer['source_tree_hash']!=older['source_tree_hash']:raise ValueError('reprovision source changed')
    if not all(any(Path(old).is_relative_to(root) for root in map(Path,newer['storage_roots'])) for old in older['storage_roots']):
        raise ValueError('reprovision removed roots')
    if older['planned_bytes']['fixed_n'] is not None and newer['planned_bytes']['fixed_n']!=older['planned_bytes']['fixed_n']:
        raise ValueError('reprovision changed N')


def _preflight_history(ref, value, workspace):
    """Reject any held/mixed predecessor before touching an inventory stream."""
    while True:
        _history_key(workspace,ref['path'],prefix=b'headers:')
        _v2_outer(ref,value,admission=True)
        ref=value['previous']
        if ref is None:return
        value=_read_reference(ref)


def _read_v2_chain(ref, *, config, workspace, admission, retain_paths=False, witness=None):
    current=ref;newer=None;result=None
    while current is not None:
        before=None if witness is None else witness.capture(current)
        value=_read_reference(current)
        _history_key(workspace,current['path'])
        _v2_outer(current,value,admission=admission)
        roots=_v2_header(value,config) if config is not None else _roots(value['storage_roots'])
        if value['storage_roots']!=[str(r) for r in roots]:raise ValueError('noncanonical provision roots')
        if witness is not None:
            inventory=value['inventory']; inventory_before=witness.capture(inventory)
            descriptor=_small_reference(inventory,memory_bytes=workspace.memory_bytes)
            fields(descriptor,{'schema_version','kind','storage_roots','encoding','records','alias_count','file_count'},'resource inventory')
            backing=descriptor['records']; backing_before=witness.capture(backing)
            measurement=value['measurement']; measurement_before=witness.capture(measurement)
        summary=_read_inventory(value['inventory'],roots=roots,workspace=workspace,retain_paths=retain_paths)
        if config is not None:_v2_accounting(value,config,summary['occupied_bytes'])
        else:
            observed=_read_reference(value['measurement'])
            fields(observed,{'schema_version','discovery','inventory','filesystems','memory','peak_rss_bytes'},'resource measurement')
            if (type(observed['schema_version']) is not int or observed['schema_version']!=2 or
                any(observed[k]!=value[k] for k in ('inventory','filesystems','memory'))):
                raise ValueError('measurement binding mismatch')
        if witness is not None:
            for member,identity in ((current,before),(inventory,inventory_before),(backing,backing_before),(measurement,measurement_before)):
                witness.commit(member,identity)
        if newer is not None:_adjacent(newer,value)
        if result is None:result=value
        newer=value;current=value['previous']
    return result


def _read_resource_provision(ref, *, config, live=False, require_v2=False, report_read=None):
    if type(live) is not bool or type(require_v2) is not bool:raise ValueError('live/version flags must be bool')
    if report_read is not None:
        from .trajectory_report_read import _ReportReadScope
        if type(report_read) is not _ReportReadScope:raise TypeError('invalid report read owner')
        if live or require_v2:raise ValueError('report resource acquisition must be cold')
        return report_read.resource_provision(ref,config=config)
    config=_config(config)
    value=_read_reference(ref)
    if not isinstance(value,dict):raise ValueError('resource provision object required')
    admission=live or require_v2
    if not admission and value.get('kind')=='resource_provision_v1':
        return _validate_resource_provision_v1(ref,config=config)
    _v2_outer(ref,value,admission=admission)
    roots=_v2_header(value,config)
    if admission:
        _v2_guard_metadata(value,config)
        work=_workspace(roots,guards=_guards(roots,provision=value),allowance=value['memory']['allowance_bytes'])
    else:work=_workspace(roots)
    with work as workspace:
        if admission:_preflight_history(ref,value,workspace)
        result=_read_v2_chain(ref,config=config,workspace=workspace,admission=admission,retain_paths=admission)
    if live:
        if result['source_tree_hash']!=digest(source_manifest()):raise ValueError('live source changed')
        observation=observe_resources(result)
        if not observation['memory_satisfied'] or not observation['storage_satisfied']:
            raise ValueError('live measured memory/storage shortage')
    if admission:_v2_outer(ref,result,admission=True)
    return result


def _small_reference(ref, *, memory_bytes=67108864):
    """Bounded strict metadata read; never a backing-stream decoder."""
    path=_inventory_io._reference(ref)
    limit=min(_integer(memory_bytes,'working memory',minimum=1),67108864)//16
    with _inventory_io._opened(path) as (stream,_):raw=stream.read(limit+1)
    if len(raw)>limit:raise InventoryResourceError('resource metadata exceeds read workspace')
    if hashlib.sha256(raw).hexdigest()!=ref['sha256']:raise ValueError('resource metadata hash mismatch')
    return _inventory_io._decode(raw)


def _resource_declaration(ref):
    """Bounded, hash-verified prewrite recognition, independent of filenames.

    Large ordinary artifacts are hashed in blocks without decoding. A changed
    typed declaration must not turn into an unrecognized, exempt ordinary file.
    """
    path=_inventory_io._reference(ref);limit=67108864//16
    with _inventory_io._opened(path) as (stream,_):
        raw=stream.read(limit+1);hashed=hashlib.sha256(raw)
        if len(raw)>limit:
            while block:=stream.read(1048576):hashed.update(block)
        if hashed.hexdigest()!=ref['sha256']:raise ValueError('resource declaration candidate hash mismatch')
    if len(raw)>limit:return None
    try:value=_inventory_io._decode(raw)
    except ValueError:return None
    return value if isinstance(value,dict) and value.get('kind') in ('resource_inventory_v2','resource_provision_v2') else None


class _ResourceWitness:
    """Constant-state identity commitment, only for exact resource evidence.

    The full validator supplies members after validating their bytes/semantics.
    No generic graph, per-alias or per-predecessor identity cache is retained.
    """
    def __init__(self, *, output_inodes=(), member=None):
        self.hash=hashlib.sha256(b'resource-evidence-identities-v1\0')
        self.output_inodes=output_inodes;self.member=member;self.matched=False

    def capture(self,ref):
        path=_inventory_io._reference(ref)
        with _inventory_io._opened(path) as (_,info):identity=_inventory_io._observation(info)
        if identity[:2] in self.output_inodes:raise ValueError('report output aliases resource evidence')
        return identity

    def commit(self,ref,before):
        if self.capture(ref)!=before:raise ValueError('resource evidence changed during validation')
        self.hash.update(_inventory_io._codec([ref,before]))
        if self.member is not None and ref['path']==self.member['path']:
            if ref!=self.member:raise ValueError('resource child reference conflicts with typed owner')
            self.matched=True


def _read_inventory_evidence(ref, *, memory_bytes=67108864, output_inodes=()):
    witness=_ResourceWitness(output_inodes=output_inodes);before=witness.capture(ref)
    descriptor=_small_reference(ref,memory_bytes=memory_bytes)
    # The exact inventory reader below is authoritative, including closed fields.
    if not isinstance(descriptor,dict) or 'storage_roots' not in descriptor or 'records' not in descriptor:
        raise ValueError('resource inventory descriptor required')
    roots=_roots(descriptor['storage_roots']);backing=descriptor['records'];backing_before=witness.capture(backing)
    with _workspace(roots,memory_bytes=memory_bytes) as workspace:
        summary=_read_inventory(ref,roots=roots,workspace=workspace)
    witness.commit(ref,before);witness.commit(backing,backing_before)
    return descriptor,summary,witness.hash.hexdigest()


def _read_provision_evidence(ref, *, config, memory_bytes=67108864, output_inodes=(), member=None):
    """Strict cold chain adapter; config=None is protection-only, never authority."""
    witness=_ResourceWitness(output_inodes=output_inodes,member=member)
    value=_read_reference(ref);_v2_outer(ref,value,admission=False)
    if config is not None:config=_config(config);roots=_v2_header(value,config)
    else:roots=_roots(value['storage_roots'])
    with _workspace(roots,memory_bytes=memory_bytes) as workspace:
        result=_read_v2_chain(ref,config=config,workspace=workspace,admission=False,witness=witness)
    return result,witness.hash.hexdigest(),witness.matched


def _provision_member(ref,member,*,memory_bytes=67108864):
    """Hash-bound metadata lookup only; a hit still requires full validation.

    Unrelated generic report inputs need not reread every inventory stream.
    This lookup neither installs authority nor retains predecessor metadata.
    A path-only lookup is permitted solely to reject raw backing reads; typed
    membership admission still supplies and verifies the exact child hash.
    """
    fields(member,{'path','sha256'} if 'sha256' in member else {'path'},'resource child lookup')
    value=_read_reference(ref);_v2_outer(ref,value,admission=False)
    with _workspace(_roots(value['storage_roots']),memory_bytes=memory_bytes) as workspace:
        while ref is not None:
            value=_read_reference(ref);_history_key(workspace,ref['path']);_v2_outer(ref,value,admission=False)
            descriptor=_small_reference(value['inventory'],memory_bytes=memory_bytes)
            fields(descriptor,{'schema_version','kind','storage_roots','encoding','records','alias_count','file_count'},'resource inventory')
            for role,child in (('provision',ref),('inventory',value['inventory']),('records',descriptor['records']),('measurement',value['measurement'])):
                fields(child,{'path','sha256'},'resource child')
                if child['path']==member['path']:
                    if 'sha256' in member and child!=member:raise ValueError('resource child reference conflicts with typed owner')
                    return role
            ref=value['previous']
    return None


def validate_resource_provision(ref, *, config, live=False):
    return _read_resource_provision(ref,config=config,live=live,require_v2=live)


def _require_resource_provision_v2(ref, *, config, live=False):
    return _read_resource_provision(ref,config=config,live=live,require_v2=True)


def _stage_json(workspace,name,value):
    raw=canonical(value);path=workspace.path/name
    workspace._create_owned(path)
    workspace.check(retained_bytes=workspace._retained,next_growth_bytes=len(raw)+4096)
    with workspace._owned_writer(path) as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    workspace.check(retained_bytes=workspace._retained)
    return path,hashlib.sha256(raw).hexdigest()


def _stage_receipt(workspace,value):
    return _stage_json(workspace,'provision.json',value)


def _commit_receipt(workspace,staged,output):
    source,hashed=staged;identity,published=workspace._owned[source]
    workspace._verify_file(source,identity)
    if _stream_hash(source,buffer_bytes=workspace.buffer_bytes)!=hashed:raise ValueError('staged provision changed')
    parent=_path(output.parent);before=parent.stat(follow_symlinks=False);filesystem=os.statvfs(parent)
    if not stat.S_ISDIR(before.st_mode) or before.st_dev!=workspace.device:raise ValueError('provision publication device changed')
    if _peak_rss()>workspace.allowance_bytes:raise InventoryResourceError('post-publication RSS shortage')
    workspace.check(retained_bytes=workspace._retained,
        next_growth_bytes=max(4096,before.st_blksize,filesystem.f_frsize,filesystem.f_bsize))
    ref=dict(path=str(output),sha256=hashed)
    try:
        os.link(source,output)
        workspace._owned[source]=(identity,output)
        after=parent.stat(follow_symlinks=False)
        if (after.st_dev,after.st_ino)!=(before.st_dev,before.st_ino):raise ValueError('provision parent changed')
        workspace._verify_file(source,identity,output)
        workspace.durability.append(_sync_directory(parent))
        workspace.release_publication_hold()
    except (OSError,ValueError) as error:
        raise ValueError(f'provision publication failed at {output}; pending hold {workspace.publication_hold}: {error}') from error
    # Successful hold unlink is the commit point. No required work follows it.
    return ref


def prepare_resource_provision(config, *, discovery, storage_roots, planned_bytes, output, previous=None):
    config=_config(config);output=_path(output)
    if output.exists():raise ValueError('provision publication is immutable')
    roots=_roots(storage_roots);names=[str(r) for r in roots]
    if not any(output.is_relative_to(r) for r in roots):raise ValueError('provision publication destination omitted from inventory')
    if not any(_path(config['artifact_root']).is_relative_to(r) for r in roots):raise ValueError('artifact root omitted from retained inventory')
    memory=memory_admission(discovery)
    if _peak_rss()>memory['allowance_bytes']:raise ValueError('measured RSS exceeds safe memory allowance')
    planned=_plan(planned_bytes,names);_frozen_n(config,planned_bytes);manifest=source_manifest()
    if previous is not None:
        prior=_require_resource_provision_v2(previous,config=config)
        candidate=dict(source_tree_hash=digest(manifest),storage_roots=names,planned_bytes=planned_bytes)
        _adjacent(candidate,prior)
    output.parent.mkdir(parents=True,exist_ok=True)
    _declared_device(output.parent,roots)
    guards=_guards(roots,planned=planned)  # Real free baseline, before any workspace/hold allocation.
    for g in guards.values():
        if g['planned_growth_bytes']>g['free_bytes']*7//10:raise ValueError('planned retained growth exceeds safe free capacity')
    hold=_hold_path(output.with_suffix('.inventory.json'))
    with _workspace(roots,parent=output.parent,guards=guards,allowance=memory['allowance_bytes'],hold=hold) as workspace:
        summary=_scan_inventory(roots,workspace=workspace,content_hashes=True)
        occupied=summary['occupied_bytes'];filesystems=[]
        for device,g in sorted(guards.items()):
            used=occupied.get(device,0);free=g['free_bytes'];growth=free*7//10
            filesystems.append(dict(device=device,roots=[str(r) for r in roots if r.stat().st_dev==device],
                free_bytes=free,occupied_bytes=used,permitted_growth_bytes=growth,envelope_bytes=used+growth,
                planned_growth_bytes=planned.get(device,0)))
            workspace.guards[device].update(retained_baseline_bytes=used,envelope_bytes=used+growth)
        staged=_stage_inventory(workspace=workspace,summary=summary)
        workspace.release_database()
        peak=max(_peak_rss(),_inventory_io._peak_rss())
        if peak>memory['allowance_bytes']:raise InventoryResourceError('inventory RSS exceeds safe memory allowance')
        inventory_ref=_publish_inventory(output,roots,workspace=workspace,staged=staged)
        measurement=dict(schema_version=2,discovery=discovery,inventory=inventory_ref,filesystems=filesystems,
            memory=memory,peak_rss_bytes=peak)
        path,hashed=_stage_json(workspace,'measurement.json',measurement)
        measurement_path=output.with_suffix('.measurement.json')
        _inventory_io._publish_file(workspace,path,measurement_path,hashed)
        value=dict(schema_version=2,kind='resource_provision_v2',configuration_hash=digest(config),
            source_tree_hash=digest(manifest),source_manifest=manifest,execution_policy=config['execution_policy'],
            policy_hash=digest(config['execution_policy']),storage_roots=names,inventory=inventory_ref,
            measurement=dict(path=str(measurement_path),sha256=hashed),memory=memory,filesystems=filesystems,
            planned_bytes=planned_bytes,reserve_policy=config['resources']['storage_policy'],previous=previous)
        staged_receipt=_stage_receipt(workspace,value)
        return _commit_receipt(workspace,staged_receipt,output)


def observe_resources(provision):
    """Validated v2 state, with streamed retention and independent physical scan."""
    _v2_shape(provision)
    descriptor=Path(provision['inventory']['path'])
    # The validated outer reader pins descriptor to receipt; observation derives
    # only the deterministic hold, never a mutable receipt head.
    ref=dict(path=str(descriptor.with_name(descriptor.name.removesuffix('.inventory.json')+'.json')))
    _v2_outer(ref,provision,admission=True)
    roots=[Path(r) for r in provision['storage_roots']]
    with _workspace(roots,guards=_guards(roots,provision=provision),allowance=provision['memory']['allowance_bytes']) as workspace:
        _preflight_history(ref,provision,workspace)
        current=provision
        while current is not None:
            _v2_outer(ref,current,admission=True)
            _history_key(workspace,ref['path'])
            _read_inventory(current['inventory'],roots=[Path(r) for r in current['storage_roots']],workspace=workspace,retain_paths=True)
            ref=current['previous'];current=None if ref is None else _read_reference(ref)
        summary=_scan_inventory(roots,workspace=workspace,content_hashes=False)
        workspace.release_database()
        workspace.check(retained_bytes=summary['occupied_bytes'])
        occupied=summary['occupied_bytes'];filesystems=[]
        for fs in provision['filesystems']:
            used=occupied.get(fs['device'],0);free=_integer(shutil.disk_usage(fs['roots'][0]).free,'free bytes')
            remaining=max(0,fs['planned_growth_bytes']-max(0,used-fs['occupied_bytes']))
            satisfied=used<=fs['envelope_bytes'] and free>=remaining+fs['free_bytes']-fs['permitted_growth_bytes']
            filesystems.append(dict(device=fs['device'],occupied_bytes=used,free_bytes=free,remaining_planned_bytes=remaining,storage_satisfied=satisfied))
        peak=max(_peak_rss(),_inventory_io._peak_rss());allowance=provision['memory']['allowance_bytes']
        if os.path.lexists(_hold_path(descriptor)):raise ValueError('provision pending publication hold')
        return dict(memory_allowance_bytes=allowance,whole_run_peak_rss_bytes=peak,memory_satisfied=peak<=allowance,
            filesystems=filesystems,storage_satisfied=all(fs['storage_satisfied'] for fs in filesystems))


def active_resource_provision(config):
    """Enumerate six-digit adoption names with disk keys and contiguous lookup."""
    config=_config(config);folder=_path(config['artifact_root'])/'resource-provisions'
    if not folder.is_dir():raise ValueError('field work requires an adopted resource provision')
    # Version rejection precedes any inventory read, even on cold-then-live routes.
    first=folder/'000000.json'
    if not first.is_file():raise ValueError('noncontiguous or absent provision adoption history')
    first_ref=_reference(first);first_value=_read_reference(first_ref)
    _v2_outer(first_ref,first_value,admission=True)
    _v2_header(first_value,config)
    # Count names without spill to identify the effective receipt first. Its
    # validated admitted limits govern even initial SQLite/history allocation.
    count=0
    with os.scandir(folder) as entries:
        for entry in entries:
            name=entry.name
            if name.endswith('.json') and len(name[:-5])==6 and name[:-5].isdigit():count+=1
    latest=folder/f'{count-1:06d}.json'
    if count==0 or not latest.is_file():raise ValueError('noncontiguous provision adoption history')
    latest_ref=_reference(latest);latest_value=_read_reference(latest_ref)
    _v2_outer(latest_ref,latest_value,admission=True)
    roots=_v2_header(latest_value,config);_v2_guard_metadata(latest_value,config)
    with _workspace(roots,guards=_guards(roots,provision=latest_value),allowance=latest_value['memory']['allowance_bytes']) as workspace:
        observed=0
        with os.scandir(folder) as entries:
            for entry in entries:
                name=entry.name
                if name.endswith('.json') and len(name[:-5])==6 and name[:-5].isdigit():
                    _history_key(workspace,name,prefix=b'adoption:');observed+=1
        if observed!=count:raise ValueError('provision adoption history changed during enumeration')
        previous=None
        for index in range(count):
            path=folder/f'{index:06d}.json'
            key=b'adoption:'+path.name.encode('utf-32-be','surrogatepass')
            if not workspace.connection.execute('SELECT 1 FROM history WHERE key=?',(key,)).fetchone():
                raise ValueError('noncontiguous provision adoption history')
            ref=_reference(path);value=_read_reference(ref);_v2_outer(ref,value,admission=True)
            if value['previous']!=previous:raise ValueError('provision adoption predecessor mismatch')
            if index==count-1 and ref!=latest_ref:raise ValueError('provision adoption head changed during enumeration')
            previous=ref
        # One streamed full chain, avoiding quadratic predecessor readback.
        result=_read_v2_chain(previous,config=config,workspace=workspace,admission=True,retain_paths=True)
        if result['source_tree_hash']!=digest(source_manifest()):raise ValueError('live adoption source changed')
        _v2_outer(previous,result,admission=True)
        return previous
