"""Artifact-only reporting; no discovery, selection, draws or protected reanalysis.

Input roots contain a versioned report-input.json with explicit hashed references.
Historical source manifests and cached intervals are evidence, never current code.
"""
from collections import defaultdict
import json
import math
from pathlib import Path
import re
import tempfile
from time import perf_counter_ns

import numpy as np

from .artifacts import IntegrityError, SuiteStore, SuiteKey, load_checkpoint, _read
from .analysis import (_validate_protocol, summarize_pairs, paired_interval,
                       _bound_artifact, _bound_stage, stage_resource_binding)
from .configuration import read_json, fields, validate_config, strata
from .provenance import canonical, digest, file_hash
from .protected import retained_confirmation, completed_oracle
from . import runner
from .report_operations import operation_policy as _policy, descriptor, receipt, read_report_operation

JsonObject=dict[str,object]
STAGES=('verify-theory','validate-harness','baseline-checks','development','pilot',
        'confirmatory','frontier','stress','replication','trajectories')
KINDS={'run','protocol','diagnostics','source_ledger','theory'}
FIELD_MANIFEST_FIELDS={'schema_version','artifact_roots','references','outputs','figures','figures_source_sha256',
                       'reporting_elapsed_ns','reporting_cost_boundary'}


def _manifest_version(manifest):
    new=manifest.get('kind')=='field_report_manifest_v2'
    expected=(FIELD_MANIFEST_FIELDS-{'reporting_elapsed_ns','reporting_cost_boundary'}|{'kind','operation'}) if new else FIELD_MANIFEST_FIELDS
    fields(manifest,expected,'report manifest');canonical(manifest)
    if type(manifest['schema_version']) is not int or manifest['schema_version']!=(2 if new else 1):
        raise ValueError('report version')
    return new


def _retained_report_closure(path,manifest,*,report_read=None,resource_closure=None):
    """Project an immutable FIELD report's declared graph, without reanalysis.

    Source-ledger citations and provenance are contextual bytes. Only the exact
    input roles and validated artifact namespaces confer that interpretation.
    This never inventories a directory or reconstructs scalar/figure claims;
    the explicit standalone audit remains responsible for those computations.
    """
    from .artifacts import _safe_reference,_checkpoint_directory,_suite_name
    new=_manifest_version(manifest)
    def absolute(value):
        p=Path(value)
        resolved=p.resolve() if report_read is None else report_read.location(p)
        if not p.is_absolute() or '..' in p.parts or p!=resolved or any(q.is_symlink() for q in (p,*p.parents)):
            raise IntegrityError('unsafe retained FIELD path')
        return p
    path=absolute(path);declared={};contexts={};roots=set()
    if not isinstance(manifest['references'],list):raise ValueError('report references')
    from .trajectory_report_inputs import EvidenceClosure
    from .resource_provision import _resource_declaration,_read_provision_evidence,_provision_member,InventoryResourceError
    # Recognition is rejection-only until exact FIELD config validation and the
    # enclosing report both succeed. Keep history out of the ordinary flat graph.
    bindings=EvidenceClosure();protected=[]
    for ref in manifest['references']:
        fields(ref,{'path','sha256'},'report reference');p=absolute(ref['path'])
        if str(p) in declared:raise IntegrityError('duplicate FIELD reference')
        declared[str(p)]=ref
    for ref in declared.values():
        try:
            declaration=_resource_declaration(ref)
            if declaration is not None and declaration['kind']=='resource_provision_v2':
                _,fingerprint,_=_read_provision_evidence(ref,config=None)
                protected.append((ref,fingerprint))
        except InventoryResourceError:raise
        except ValueError as error:raise IntegrityError(str(error)) from error
    bindings._prebind_resources(manifest['references'])
    def metadata(ref):
        # Input/config roles can themselves be forged to name a backing child.
        # Reject those before ordinary reads, without a new legacy metadata cap.
        if bindings._resource_read._resource_reference(ref):raise IntegrityError('FIELD typed resource child used as metadata')
        for provision,_ in protected:
            if _provision_member(provision,ref)=='records':raise IntegrityError('FIELD ancestor backing used as metadata')
        if report_read is not None:return report_read.json(ref)
        return read_json(_verify_reference(ref))
    def edge(ref):
        p=absolute(ref['path'])
        if declared.get(str(p))!=dict(path=str(p),sha256=ref['sha256']):
            raise IntegrityError('FIELD child missing from declared report closure')
        return p
    def context(p,role,root=None):
        key=str(p);value=(role,str(root) if root is not None else None)
        if key in contexts and contexts[key]!=value:raise IntegrityError('conflicting FIELD report roles')
        contexts[key]=value
    if not isinstance(manifest['artifact_roots'],list) or not manifest['artifact_roots']:
        raise ValueError('explicit FIELD report input roots required')
    inputs=[];roles=set();resource_configs=[]
    for directory in manifest['artifact_roots']:
        index=absolute(directory)/'report-input.json'
        if str(index) not in declared:raise IntegrityError('FIELD input index omitted')
        context(index,'input');value=metadata(declared[str(index)])
        fields(value,{'schema_version','references'},'report input')
        if type(value['schema_version']) is not int or value['schema_version']!=1:raise ValueError('report input version')
        for ref in value['references']:
            fields(ref,{'role','kind','path','sha256'},'input reference')
            if ref['kind'] not in KINDS or not isinstance(ref['role'],str) or not ref['role'] or ref['role'] in roles:
                raise ValueError('reference kind/role')
            roles.add(ref['role']);p=edge(ref);context(p,ref['kind']);inputs.append(ref)
    if not {'source_ledger','theory','diagnostics'}<={r['kind'] for r in inputs}:
        raise ValueError('theory, diagnostics and source limitations required')
    source_count=0
    if sum(r['kind']=='diagnostics' for r in inputs)!=1:raise ValueError('one deterministic record required')
    for ref in inputs:
        p=Path(ref['path']);kind=ref['kind']
        if kind in ('run','protocol'):
            value=metadata(declared[str(p)])
            if kind=='protocol':
                from .analysis import PROTOCOL_FIELDS
                fields(value,PROTOCOL_FIELDS|({'replication'} if 'replication' in value else set()),'protocol')
                unsigned=dict(value,freeze_hash=None)
                if value['state']!='sealed' or value['freeze_hash']!=digest(unsigned):raise IntegrityError('FIELD protocol seal changed')
                value=value['config']
            config=validate_config(value)
            resource_configs.append(config)
            if 'kind' in config:raise ValueError('FIELD report requires FIELD configurations')
            root=absolute(config['artifact_root']);roots.add(str(root))
            if kind=='run' and str(root/'manifest.json') not in declared:raise IntegrityError('FIELD run manifest omitted')
    for ref,expected in protected:
        value=metadata(ref)
        config=next((c for c in resource_configs if digest(c)==value['configuration_hash']),None)
        if config is None:raise IntegrityError('FIELD provision lacks exact config owner')
        bindings._resource_read._resource_provision(ref,config=config,expected=expected)
        bindings.resource_provision(ref,config=config)
    for ref in declared.values():
        if bindings._resource_read._resource_reference(ref):raise IntegrityError('FIELD typed resource child appears in flat closure')
        _verify_reference(ref) if report_read is None else report_read.bytes(ref)
    for ref in inputs:
        if ref['kind']!='source_ledger':continue
        p=Path(ref['path'])
        for line in (p.read_text() if report_read is None else report_read.bytes(declared[str(p)]).decode()).splitlines():
            value=json.loads(line,parse_constant=lambda v:(_ for _ in ()).throw(ValueError('nonfinite source')))
            if not isinstance(value.get('limitations'),str) or not value['limitations'].strip():raise ValueError('absent source limitation')
            source_count+=1
    if not source_count:raise ValueError('nonempty source ledger required')

    def children(value,root=None,directory=None):
        if isinstance(value,dict):
            if {'path','sha256'}<=set(value):
                target=value['path']
                if root is not None and not Path(target).is_absolute():target=str(_safe_reference(root,target,directory))
                edge(dict(path=target,sha256=value['sha256']));return
            if {'artifact','sha256'}<=set(value):edge(dict(path=value['artifact'],sha256=value['sha256']))
            if {'parent_artifact','parent_sha256'}<=set(value):edge(dict(path=value['parent_artifact'],sha256=value['parent_sha256']))
            for child in value.values():children(child,root,directory)
        elif isinstance(value,list):
            for child in value:children(child,root,directory)

    for name,ref in declared.items():
        p=Path(name);role=contexts.get(name,(None,None))[0]
        if role in ('source_ledger','theory','input'):continue
        if p.suffix not in ('.json','.jsonl') and not p.name.endswith('.json.previous'):
            context(p,'bytes');continue
        value=(read_json(p) if report_read is None else report_read.json(declared[str(p)])) if p.suffix!='.jsonl' else [json.loads(line) for line in (p.read_text() if report_read is None else report_read.bytes(declared[str(p)]).decode()).splitlines()]
        if isinstance(value,dict) and value.get('kind')=='resource_inventory_v2':
            bindings.resource_inventory(ref);context(p,'resource_inventory');continue
        if isinstance(value,dict) and value.get('kind')=='resource_provision_v2':
            config=next((c for c in resource_configs if digest(c)==value['configuration_hash']),None)
            if config is None:raise IntegrityError('FIELD provision lacks exact config owner')
            bindings.resource_provision(ref,config=config);context(p,'resource_provision');continue
        if isinstance(value,dict) and value.get('kind') in ('manifest','suite','checkpoint'):
            kind=value['kind'];payload=_read(p,kind) if report_read is None else report_read.envelope(declared[str(p)],kind)
            if kind=='manifest':
                fields(payload,{'schema_version','run_id','completed_suites','provenance','durability','suites'},'FIELD manifest')
                root=p.parent
                for entry in payload['suites']:
                    fields(entry,{'key','path','sha256','row_count','provenance_hash'},'FIELD suite reference')
                    if entry['path']!='suites/'+_suite_name(SuiteKey.from_json(entry['key'])):raise IntegrityError('FIELD suite namespace')
                children(payload['suites'],root,'suites')
            else:
                expected=({'schema_version','key','provenance','expected_keys','rows','arrays','durability'} if kind=='suite'
                          else {'schema_version','state','arrays','durability'})
                fields(payload,expected,'FIELD '+kind)
                if kind=='suite':
                    if p.parent.name!='suites' or p.name!=_suite_name(SuiteKey.from_json(payload['key'])):raise IntegrityError('FIELD suite namespace')
                    root=p.parent.parent;directory='arrays'
                else:root=p.parent;directory=_checkpoint_directory(p)
                if not isinstance(payload['arrays'],dict):raise IntegrityError('FIELD array index')
                for info in payload['arrays'].values():
                    fields(info,{'path','sha256','dtype','shape'},'FIELD array')
                    if (info['path']!=f"{directory}/{info['sha256']}.npy" or info['dtype']!='<f8'
                            or not isinstance(info['shape'],list) or any(type(n) is not int or n<0 for n in info['shape'])):
                        raise IntegrityError('FIELD array namespace/metadata')
                children(payload['arrays'],root,directory)
                children({k:v for k,v in payload.items() if k!='arrays'})
            if type(payload['schema_version']) is not int or payload['schema_version']!=1:raise ValueError('FIELD artifact version')
            root=absolute(root);roots.add(str(root));context(p,kind,root)
        elif isinstance(value,dict) and set(value)=={'schema_version','source_manifest','generator_manifest','dependencies','stable_environment','discovery','git_revision'}:
            if type(value['schema_version']) is not int or value['schema_version']!=1:raise ValueError('FIELD provenance version')
            for collection in ('source_manifest','generator_manifest'):
                if not isinstance(value[collection],dict) or any(not isinstance(sha,str) or not re.fullmatch('[0-9a-f]{64}',sha) for sha in value[collection].values()):
                    raise IntegrityError('invalid FIELD provenance hash metadata')
            context(p,'provenance')
        else:
            if role=='diagnostics':fields(value,{'schema_version','config_hash','provenance','evidence','gates','tables'},'diagnostic evidence')
            children(value)
            if role is None:context(p,'dependency')
    if not isinstance(manifest['outputs'],dict) or not isinstance(manifest['figures'],list):raise ValueError('FIELD outputs')
    expected={'findings.md','tables/scalars.json'}|{'figures/'+name for name in manifest['figures']}
    if set(manifest['outputs'])!=expected or manifest['figures_source_sha256']!=manifest['outputs']['tables/scalars.json']:
        raise IntegrityError('FIELD report output/source membership changed')
    outputs=[]
    for relative,sha in manifest['outputs'].items():
        if Path(relative).is_absolute() or '..' in Path(relative).parts:raise IntegrityError('unsafe output path')
        p=absolute(path.parent/relative);ref=dict(path=str(p),sha256=sha);_verify_reference(ref) if report_read is None else report_read.bytes(ref)
        if str(p) in declared:raise IntegrityError('FIELD output aliases a declared input')
        context(p,'output');outputs.append(ref)
    if new:
        manifest_ref=(dict(path=str(path),sha256=file_hash(path)) if report_read is None else report_read.pin(path))
        operation=read_report_operation(path.parent,manifest,manifest_ref,family='field',report_read=report_read)
        context(Path(operation['path']),'report_operation');outputs.append(operation)
    target=resource_closure if resource_closure is not None else EvidenceClosure(_report_read=report_read)
    target._merge_resources(bindings._validated_view())
    return [(ref,contexts[ref['path']]) for ref in list(declared.values())+outputs],roots


def _reference(path,**extra):
    path=Path(path).resolve()
    return dict(path=str(path),sha256=file_hash(path),**extra)


def _verify_reference(reference):
    path=Path(reference['path']);sha=reference['sha256']
    if not isinstance(sha,str) or not re.fullmatch('[0-9a-f]{64}',sha):raise IntegrityError('invalid or placeholder hash')
    if not path.is_absolute() or path.is_symlink() or file_hash(path)!=sha:raise IntegrityError(f'missing/corrupt reference: {path}')
    return path


def _inputs(roots):
    references=[];indices=[]
    for root in roots:
        path=Path(root).resolve()/'report-input.json';index=read_json(path)
        fields(index,{'schema_version','references'},'report input')
        if type(index['schema_version']) is not int or index['schema_version']!=1:raise ValueError('report input version')
        indices.append(_reference(path))
        for ref in index['references']:
            fields(ref,{'role','kind','path','sha256'},'input reference')
            if ref['kind'] not in KINDS or not isinstance(ref['role'],str) or not ref['role']:raise ValueError('reference kind/role')
            _verify_reference(ref);references.append(ref)
    if len({r['role'] for r in references})!=len(references):raise ValueError('duplicate report role')
    if not {'source_ledger','theory','diagnostics'}<={r['kind'] for r in references}:raise ValueError('theory, diagnostics and source limitations required')
    return references,indices


def _evidence(root,provenance,dependencies):
    matches=[]
    for path in sorted((root/'provenance').glob('*.json')):
        value=read_json(path)
        if path.stem!=file_hash(path):raise IntegrityError('provenance content address mismatch')
        names={'source_tree_hash':digest(value['source_manifest']),
               'generator_hash':digest(value['generator_manifest']),
               'dependencies_hash':digest(value['dependencies']),
               'environment_hash':digest(value['stable_environment'])}
        if any(provenance[k]!=v for k,v in names.items()):raise IntegrityError('retained provenance manifest mismatch')
        for collection in ('source_manifest','generator_manifest'):
            if any(not re.fullmatch('[0-9a-f]{64}',h) for h in value[collection].values()):raise IntegrityError('placeholder source hash')
        dependencies.append(_reference(path));matches.append(value)
    if not matches:raise IntegrityError('run lacks retained source/environment evidence')
    return matches[0]


def _inventory(root,dependencies):
    # Only canonical suite/checkpoint/provenance artifacts, never neighboring reports.
    paths=list(root.glob('*.json'))+list(root.glob('*.json.previous'))
    for directory in ['suites','arrays','provenance']+[p.name for p in root.glob('checkpoint_arrays-*')]:
        paths.extend(p for p in (root/directory).glob('*') if p.is_file())
    dependencies.extend(_reference(path) for path in sorted(paths) if path.name!='report-input.json')


def _stage_dependency(binding,stage,dependencies,closure,resource_evidence=None):
    """A completed upstream admission proves execution, independently of indexing."""
    _bound_artifact(binding,stage)
    evidence=resource_evidence if resource_evidence is not None else stage_resource_binding(binding,stage)
    _bound_stage(binding,stage,evidence)
    root=Path(binding['artifact']).parent.resolve()
    closure['roots'].add(root)
    receipt=_reference(root/f'{stage}-admission.json')
    phase='development' if stage=='selection' else 'pilot'
    closure['stages'][phase].add(receipt['path'])
    _inventory(root,dependencies)


def _protocol_dependencies(protocol,dependencies,closure):
    """Follow validated seals and parent links, retaining their entire read closure."""
    identity=digest(protocol)
    if identity in closure['protocols']:return
    _validate_protocol(protocol,sealed=True)
    closure['protocols'].add(identity)
    closure['roots'].add(Path(protocol['config']['artifact_root']).resolve())
    for stage in ('selection','pilot'):
        _stage_dependency(protocol[stage],stage,dependencies,closure,protocol['resource_evidence'][stage])
    if protocol.get('replication'):
        link=protocol['replication']
        reference=dict(path=str(Path(link['parent_artifact']).absolute()),sha256=link['parent_sha256'])
        parent=_verify_reference(reference)
        dependencies.append(_reference(parent))
        _protocol_dependencies(read_json(parent),dependencies,closure)


def _protect_output(output,references,canonical_roots):
    """Reject every planned write that could modify retained inputs or a run tree."""
    relative_paths=('manifest.json','report-operation.json','findings.md','tables/scalars.json',
                    'figures/shear.png','figures/cycles.png','figures/condition.png','figures/tradeoff.png')
    targets=[output.resolve()]+[(output/name).resolve() for name in relative_paths]
    if any(path.is_relative_to(root) for path in targets for root in canonical_roots):
        raise ValueError('report output must be outside all transitive canonical artifact roots')
    # Resolved paths handle symlink aliases; inode identities also catch hard links.
    retained_paths={Path(ref['path']).resolve() for ref in references}
    retained_ids={(info.st_dev,info.st_ino) for path in retained_paths for info in (path.stat(),)}
    from .trajectory_report_inputs import _protect_resource_output
    _protect_resource_output(references,{(p.stat().st_dev,p.stat().st_ino) for p in targets if p.exists()})
    for path in targets:
        if path in retained_paths:raise IntegrityError('report output collides with retained evidence')
        if path.exists():
            info=path.stat()
            if (info.st_dev,info.st_ino) in retained_ids:raise IntegrityError('report output aliases retained evidence')


def _checkpoint(root,name,provenance):
    state,arrays=load_checkpoint(root/f'{name}.json',provenance)
    if arrays:raise IntegrityError(f'unexpected arrays in {name}')
    return state


def _descriptive(values):
    if not values:return dict(n=0,mean=None,lower=None,upper=None,uncertainty='unavailable')
    if len(values)==1:return dict(n=1,mean=values[0],lower=None,upper=None,uncertainty='one suite; no uncertainty estimate')
    interval=paired_interval(np.asarray(values))
    return dict(n=len(values),mean=interval['mean'],lower=interval['lower'],upper=interval['upper'],
                uncertainty='descriptive 95% Student-t across suite means; unadjusted')


def _row_tables(rows,config):
    grouped=defaultdict(list);failures=[];setup={};methods=defaultdict(list)
    for row in rows:
        grouped[row['stratum_id'],row['method_id']].append(row)
        methods[row['method_id']].append(row)
        if row['status']!='ok':failures.append(row)
        timing=row.get('timing',{});key=tuple(row[k] for k in ('run_id','replication_id','phase','suite_id','case_id'))
        if 'setup_ns' in timing:
            if key in setup and setup[key]!=timing['setup_ns']:raise IntegrityError('shared setup differs across methods/masses')
            setup[key]=timing['setup_ns']
    stratum_map={s['stratum_id']:s for s in strata(config)};per_stratum=[];tradeoff=[]
    def means(group,metric):
        if any(r['status']!='ok' or r.get(metric) is None for r in group):
            return dict(n=0,mean=None,lower=None,upper=None,uncertainty='unresolved complete-population metric; no method-specific deletion')
        by_suite=defaultdict(list)
        for row in group:by_suite[row['suite_id']].append(row)
        values=[]
        for suite in sorted(by_suite):
            rs=by_suite[suite]
            if all(r['status']=='ok' and r.get(metric) is not None for r in rs):
                values.append(math.fsum(r[metric] for r in rs)/len(rs))
        return _descriptive(values)
    for (sid,method),group in sorted(grouped.items()):
        per_stratum.append(dict(stratum=stratum_map[sid],method_id=method,planned_rows=len(config['suite_ids'])*3,
            observed_rows=len(group),failure_rows=sum(r['status']!='ok' for r in group),residual=means(group,'residual_relative'),
            factor_condition_mean=(math.fsum(max(r['realized_conditions']['B'],r['realized_conditions']['C']) for r in group)/len(group)) if all(r.get('realized_conditions') for r in group) else None,
            product_condition_mean=(math.fsum(r['realized_conditions']['W'] for r in group)/len(group)) if all(r.get('realized_conditions') for r in group) else None))
    for method,group in sorted(methods.items()):
        update_by_suite=defaultdict(list);diagnostic_ns=0;warmup_ns=0
        for row in group:
            timing=row.get('timing',{});reps=timing.get('repetitions',[])
            diagnostic_ns+=timing.get('diagnostics_ns',0);warmup_ns+=timing.get('warmup_ns',0)
            if reps:update_by_suite[row['suite_id']].append(math.fsum(r['parent_update_ns']+r['split_update_ns'] for r in reps)/len(reps))
        timing_summary=_descriptive([math.fsum(v)/len(v) for _,v in sorted(update_by_suite.items())])
        count=len(group);shared=math.fsum(setup.get(tuple(r[k] for k in ('run_id','replication_id','phase','suite_id','case_id')),0) for r in group)/count
        tradeoff.append(dict(method_id=method,residual=means(group,'residual_relative'),
            descent_cosine=means(group,'split_cosine'),update_pair_ns=timing_summary,
            setup_per_case_ns=shared,diagnostics_total_ns=diagnostic_ns,warmup_total_ns=warmup_ns,
            amortized_pair_plus_setup_ns=None if timing_summary['mean'] is None else timing_summary['mean']+shared,
            amortization_scope='one parent/split update pair plus shared case setup, amortization horizon=1; diagnostics and warmup separate',
            planned_rows=len(config['suite_ids'])*len(strata(config))*3,observed_rows=count,
            failure_rows=sum(r['status']!='ok' for r in group),
            information=group[0].get('method_metadata'),memory_profile=group[0].get('memory_profile')))
    return dict(per_stratum=per_stratum,tradeoff=tradeoff,failures=failures,
                shared_setup_total_ns=sum(setup.values()),shared_setup_cases=len(setup))


def _inference_status(protocol,paired,inference,admission,oracle):
    if not protocol['primary']['distinct_candidate']:return 'no_distinct_candidate'
    if protocol['planning_status']!='feasible':return protocol['planning_status']
    if paired['complete_pairs']!=paired['planned_suites']:return 'missing_or_failed_primary_rows'
    if admission is None:return 'confirmation_admission_unresolved'
    if admission['resource_gate']['status']!='passed':return 'resource_limited'
    if oracle is not None and not oracle['passed']:return 'independent_oracle_failed'
    primary=inference['primary_interval'];boot=inference['bootstrap_interval']
    if primary['degenerate'] or boot['degenerate']:return 'degenerate'
    if boot['upper'] is not None and (primary['upper']<0)!=(boot['upper']<0):return 'inference_sensitive'
    if not boot['mc_precision_satisfied']:return 'mc_precision_unresolved'
    return 'robust_superiority' if primary['upper']<0 and boot['upper']<0 else 'no_superiority'


def _run(ref,protocols,dependencies,closure):
    config=validate_config(read_json(ref['path']));root=Path(config['artifact_root'])
    closure['roots'].add(root.resolve())
    if not (root/'manifest.json').exists():raise IntegrityError('claimed run has no canonical manifest')
    provenance=_read(root/'manifest.json','manifest')['provenance']
    if provenance['configuration_hash']!=digest(config):raise IntegrityError('run configuration differs from canonical data')
    evidence=_evidence(root,provenance,dependencies)
    result=dict(role=ref['role'],phase=config['phase'],execution_scope=config['execution_scope'],
                production_claim_eligible=False,provenance=provenance,
                environment=evidence['stable_environment'],git_revision=evidence['git_revision'],
                source_manifest=evidence['source_manifest'],inference=None,selection=None,claim_status='descriptive_only')
    with SuiteStore(root,provenance) as store:
        manifest=store.recover();rows=[]
        expected_suites=set(config['suite_ids'])
        for entry in manifest['suites']:
            key=SuiteKey.from_json(entry['key'])
            if key.run_id!=config['run_id'] or key.replication_id!=config['replication_id'] or key.phase!=config['phase'] or key.suite_id not in expected_suites:raise IntegrityError('unplanned canonical suite')
            completed=store.load_suite(key)
            if {tuple(r[name] for name in runner.ROW_KEY_FIELDS) for r in completed}!={runner._tuple(k) for k in runner._expected(config,key)}:raise IntegrityError('canonical suite differs from configured row plan')
            rows.extend(completed)
        result.update(completed_suites=manifest['completed_suites'],planned_suites=len(config['suite_ids']))
        phase=config['phase'];admission=None
        if phase=='confirmatory':
            candidates=[p for p in protocols if p['config']==config]
            if len(candidates)!=1:raise IntegrityError('confirmation requires exactly one matching sealed protocol')
            protocol=candidates[0]
            if protocol['provenance']!=provenance:raise IntegrityError('protocol provenance mismatch')
            primary=protocol['primary'];paired=summarize_pairs(store,config,primary['candidate_id'],primary['comparator_id'])
            retained=retained_confirmation(store,protocol,paired);inference=retained['inference']
            if inference['primary_interval'] is not None:
                if inference['primary_interval']!=paired_interval(np.asarray(paired['differences'])):raise IntegrityError('cached paired interval differs from canonical suites')
                boot=inference['bootstrap_interval']
                if boot['interval_type']!='percentile_bootstrap' or boot['resampling_unit']!='whole_paired_suite' or boot['n']!=len(paired['differences']):raise IntegrityError('invalid cached bootstrap labels/unit/count')
            if (root/'confirmation-admission.json').exists():admission=runner._completed_admission(store,'confirmation',root/'confirmation.json')
            oracle=completed_oracle(store,config) if 'replication' in protocol else None
            result.update(inference=inference,paired=paired,selection=_bound_artifact(protocol['selection'],'selection'),
                protocol_scope=protocol['protocol_scope'],production_claim_eligible=protocol['protocol_scope']=='production_main',
                claim_status=_inference_status(protocol,paired,inference,admission,oracle),
                replication=protocol.get('replication'),independent_oracle=oracle,freeze_hash=protocol['freeze_hash'])
        elif phase in ('development','pilot') and not (root/'frontier.json').exists():
            stage='selection' if phase=='development' else 'pilot'
            value=_checkpoint(root,stage,provenance)[stage]
            admission=runner._completed_admission(store,stage,root/f'{stage}.json')
            result[stage]=value
            if phase=='pilot':
                binding=config['pilot']['selection'];selection=_bound_artifact(binding,'selection')
                paired=summarize_pairs(store,dict(config,suite_ids=value['suite_ids']),selection['candidate']['method_id'],selection['comparator']['method_id'])
                if digest(paired)!=value['paired_summary_hash']:raise IntegrityError('pilot summary differs from canonical suites')
                result.update(selection=selection,claim_status=value['planning_status'],planned_suites=len(value['suite_ids']))
                config=dict(config,suite_ids=value['suite_ids'])
                _stage_dependency(binding,'selection',dependencies,closure)
        elif (root/'frontier.json').exists():
            from .study import retained_frontier
            value=retained_frontier(config,store);admission=value['admission'];result['phase']='frontier'
            result['frontier_selection_binding']=value['selection_binding']
            _stage_dependency(value['selection_binding'],'selection',dependencies,closure)
        elif phase=='stress':
            value=_checkpoint(root,'robustness',provenance)['robustness']
            admission=_checkpoint(root,'robustness-admission',provenance)['stress_admission']
            if value['config_hash']!=digest(config) or admission['artifact_hash']!=file_hash(root/'robustness.json'):raise IntegrityError('stress evidence changed')
            result.update(robustness=value,completed_suites=len(config['suite_ids']),
                          claim_status='stress_failures_unresolved' if value['failures'] or not value['passed'] else 'descriptive_stress_only')
        result.update(_row_tables(rows,config),completed_admission=admission)
        if phase=='confirmatory':result['failures']=result['paired']['failures']
        if phase=='stress':result['failures']=result['robustness']['failures']
        result['cost']=dict(accounted_experiment_ns=admission['accounted_experiment_ns'] if admission else None,
            boundary=admission['boundary'] if admission else 'unresolved final admission',
            shared_setup_total_ns=result['shared_setup_total_ns'],
            warning='Totals overlap: never sum experiment, setup, stage and row timings. Representative RSS is not a population worst-case bound.')
    _inventory(root,dependencies)
    return result


def qualify_publication(runs):
    """Retain separate outcomes; all eligible linked children must support positivity."""
    for run in runs:
        status=run['claim_status']
        if status=='robust_superiority':
            if not run['production_claim_eligible']:status='exploratory_fixture_positive_only'
            elif not run.get('replication'):
                replicas=[r for r in runs if r['production_claim_eligible'] and r.get('replication') and r['replication']['parent_freeze_hash']==run['freeze_hash']]
                status=('replicated_population_specific_improvement' if replicas and all(r['claim_status']=='robust_superiority' for r in replicas)
                        else 'replication_required_or_sensitive')
        run['publication_status']=status


def _assemble(roots):
    references,indices=_inputs(roots);dependencies=list(indices)+[_reference(r['path']) for r in references]
    protocols=[read_json(r['path']) for r in references if r['kind']=='protocol']
    closure=dict(roots=set(),stages=defaultdict(set),protocols=set())
    for protocol in protocols:_protocol_dependencies(protocol,dependencies,closure)
    sources=[];diagnostics=[]
    for ref in references:
        if ref['kind']=='source_ledger':
            for line in Path(ref['path']).read_text().splitlines():
                source=json.loads(line,parse_constant=lambda v:(_ for _ in ()).throw(ValueError('nonfinite source')))
                if not isinstance(source.get('limitations'),str) or not source['limitations'].strip():raise ValueError('absent source limitation')
                sources.append(source)
        elif ref['kind']=='diagnostics':
            value=read_json(ref['path']);fields(value,{'schema_version','config_hash','provenance','evidence','gates','tables'},'diagnostic evidence')
            _verify_reference(value['evidence']);dependencies.append(value['evidence'])
            evidence=read_json(value['evidence']['path'])
            if digest(evidence['source_manifest'])!=value['provenance']['source_tree_hash']:raise IntegrityError('diagnostic source mismatch')
            for gate in value['gates']:
                if gate['command'] not in STAGES or gate['execution_scope']!='deterministic_fixtures' or gate['protected_data_consumed'] is not False:raise IntegrityError('invalid deterministic gate scope')
                if gate['passed']!=all(c['passed'] for c in gate['checks'].values()):raise IntegrityError('gate outcome changed')
            diagnostics.append(value)
    if not sources or len(diagnostics)!=1:raise ValueError('one deterministic record and nonempty source ledger required')
    runs=[_run(ref,protocols,dependencies,closure) for ref in references if ref['kind']=='run']
    stages={s:dict(status='conditional_unexecuted',evidence=[]) for s in STAGES}
    for gate in diagnostics[0]['gates']:stages[gate['command']]=dict(status='executed_passed' if gate['passed'] else 'executed_failed',evidence=[gate['command']])
    for run in runs:
        stage='replication' if run.get('replication') else run['phase']
        stages[stage]=dict(status='executed',evidence=stages[stage]['evidence']+[run['role']])
    for stage,receipts in closure['stages'].items():
        stages[stage]=dict(status='executed',evidence=sorted(set(stages[stage]['evidence'])|receipts))
    qualify_publication(runs)
    tables=dict(schema_version=1,stages=stages,runs=runs,source_limitations=sources,
        deterministic=diagnostics[0]['tables'],gates=diagnostics[0]['gates'],
        claims={'M1':dict(status='mathematical_deduction_with_finite_checks',scope='continuous real square invertible factor-local rules, n>=2; n=1 control; no stateful/rectangular impossibility'),
                'M2':dict(status='mathematical_deduction_with_finite_checks',scope='simultaneous exponential update from one old-gradient snapshot'),
                'M3':dict(status='exact_limited_minimax',scope='two identity insertions with prescribed gain; no general-split minimax claim'),
                'M4':dict(status='exact_adverse_example',B=[[1,0],[0,2]],C=[[2,0],[0,1]],G=[[0,1],[0,0]],t=.5,
                          symmetric_residual_coefficient=1.5,gd_residual_coefficient=0.,normalized_symmetric_residual_coefficient=0.),
                'M5':dict(status='deterministic_context_controls',scope='context uses snapshot/global information; cost/value requires matched cases'),
                'EMPIRICAL':dict(status='unperformed' if not any(r['phase']=='confirmatory' for r in runs) else 'see_each_separate_run',scope='frozen population only; exploratory frontiers never pooled'),
                'PERFORMANCE':dict(status='conditional',scope='synthetic CPU timings do not establish optimizer, training or application superiority'),
                'PRIORITY':dict(status='inherited_only',scope='no new literature retrieval or novelty verification')})
    theory=[r for r in references if r['kind']=='theory']
    diagnostic_refs=[r for r in references if r['kind']=='diagnostics']
    for claim,value in tables['claims'].items():
        value['evidence']=(theory+diagnostic_refs if claim.startswith('M') else
            [r for r in references if r['kind']==('source_ledger' if claim=='PRIORITY' else 'run')])
        if claim.startswith('M'):value['validation_passed']=all(g['passed'] for g in diagnostics[0]['gates'])
    canonical(tables)
    unique={r['path']:r for r in dependencies}
    return tables,[unique[k] for k in sorted(unique)],closure['roots']


def _findings(tables):
    lines=['# Refinement-invariance research record','',
        'This report separates mathematical deductions, deterministic checks, exploratory diagnostics and frozen paired-suite inference.',
        'The theorem concerns continuous factor-local rules on real square invertible factors for n >= 2; n = 1 is a control. It does not prove impossibility for general practical learning.',
        'The exact adverse split B=diag(1,2), C=diag(2,1), G=E12, t=0.5 gives raw symmetric residual 1.5 G and GD residual zero; normalized symmetric removes this example only.',
        'Sharp minimax applies to two identity insertions, not arbitrary splits. Zero-rule and nilpotent stalls are not successful invariance. Exponential identities require one immutable old-gradient snapshot.',
        '', '| Stage | Status | Evidence |','|---|---|---|']
    for stage,value in tables['stages'].items():lines.append(f"| {stage} | {value['status']} | {', '.join(value['evidence']) or 'none'} |")
    for run in tables['runs']:
        lines+=['',f"## {run['role']}: {run['publication_status']}",
            f"Scope: {run['execution_scope']}; completed {run['completed_suites']} / {run['planned_suites']} suites. Production claim eligible: {run['production_claim_eligible']}. Failures retained: {len(run['failures'])}.",
            'Environment/backend: `'+json.dumps(run['environment'],sort_keys=True)+'`',
            'Cost: `'+json.dumps(run['cost'],sort_keys=True)+'`']
        if run['selection']:
            s=run['selection'];lines += [f"Selected candidate: `{s['candidate']['method_id']}`; strongest fixed comparator: `{s['comparator']['method_id']}`. Selection is best-found, not a continuum certificate. Full fixed scores, solver outcomes, q_history, budget and tie policy are in tables/scalars.json."]
        if run['inference']:
            for name,value in run['inference'].items():lines.append(f"{name}: `"+json.dumps(value,sort_keys=True)+'`')
        if run['tradeoff']:
            lines+=['','| Method | Mean discrepancy | Descent cosine | Update pair ns | Setup ns/case | Failures |','|---|---:|---:|---:|---:|---:|']
            for row in run['tradeoff']:lines.append(f"| {row['method_id']} | {row['residual']['mean']} | {row['descent_cosine']['mean']} | {row['update_pair_ns']['mean']} | {row['setup_per_case_ns']} | {row['failure_rows']} |")
    lines+=['','Local updates use factor/local gradient/fixed configuration; contextual controls use snapshot/global information. Diagnostic information and costs are separate. Setup is counted once per case; experiment/stage/case durations overlap and must not be summed. Report generation overhead is recorded separately in manifest.json. Representative memory is not a population maximum.',
        'Per-stratum means and all failure rows remain in tables/scalars.json. Descriptive 95% intervals use suite means and are unadjusted; a single suite has no uncertainty interval. Protected inference retains paired_student_t and percentile_bootstrap over whole paired suites. Missing rows, resource failures, degeneracy, interval disagreement and missing/failed replication limit claims.',
        'The random nilpotent_rank_one family labels global G; W.T @ G need not be nilpotent. Exact cycle curves use analytic logs with measured underflow markers, without confidence bands.',
        'Source limitations: inherited source inspections are not new retrievals or reproduced implementations. Historical access gaps and novelty blind spots remain; no patentability, priority, deployment or practical optimizer claim follows.',
        'Training/trajectories remain conditional unless independently evidenced. The isolated early-main-preview is excluded from this report and all study inference.',
        '', 'Figures: '+', '.join(f'figures/{name}.png' for name in ('shear','cycles','condition','tradeoff'))+'.',
        'Machine-readable claims, intervals, selection trace, per-stratum effects, failures, costs and source limitations: tables/scalars.json. Exact evidence paths and SHA-256 hashes: manifest.json.']
    if not tables['runs']:lines+=['','Actual production study NOT RUN yet.']
    return '\n'.join(lines)+'\n'


def build_report(artifact_roots:list[Path],output:Path,*,operation_policy=None)->JsonObject:
    policy=_policy(operation_policy)
    # Legacy inputs intentionally have no kind; preserve their exact schema/bytes.
    kinds={read_json(Path(p)/'report-input.json').get('kind','field_report_input_v1') for p in artifact_roots}
    if not kinds or len(kinds)!=1 or not kinds<={'field_report_input_v1','trajectory_report_input_v1','trajectory_report_input_v2'}:
        raise ValueError('mixed or unknown report input kinds')
    if kinds in ({'trajectory_report_input_v1'},{'trajectory_report_input_v2'}):
        from .trajectory_reporting import build_trajectory_report
        return build_trajectory_report(artifact_roots,output,operation_policy=policy)
    started=perf_counter_ns();roots=[Path(p).resolve() for p in artifact_roots]
    if not roots:raise ValueError('explicit artifact roots required')
    inputs,_=_inputs(roots);output=Path(output)
    for ref in inputs:
        if ref['kind']=='run':
            root=Path(read_json(ref['path'])['artifact_root']).resolve()
            if output.resolve().is_relative_to(root):raise ValueError('report output must be outside canonical artifact roots')
    tables,references,canonical_roots=_assemble(roots)
    _protect_output(output,references,canonical_roots)
    output.mkdir(parents=True,exist_ok=True)
    (output/'tables').mkdir(exist_ok=True);(output/'figures').mkdir(exist_ok=True)
    table=output/'tables/scalars.json';table.write_bytes(canonical(tables))
    from .report_figures import export_figures
    figures=export_figures(table,output/'figures')
    (output/'findings.md').write_text(_findings(tables))
    paths=[table,output/'findings.md']+[output/'figures'/name for name in figures]
    manifest=dict(schema_version=1,artifact_roots=[str(p) for p in roots],references=references,
        outputs={str(p.relative_to(output)):file_hash(p) for p in paths},figures=figures,
        figures_source_sha256=file_hash(table))
    if policy.wall_clock_termination:
        manifest.update(reporting_elapsed_ns=perf_counter_ns()-started,
            reporting_cost_boundary='artifact validation, scalar regeneration, static figures and findings; excludes final manifest write/audit')
    else:manifest.update(schema_version=2,kind='field_report_manifest_v2',operation=descriptor('field'))
    (output/'manifest.json').write_bytes(canonical(manifest))
    if not policy.wall_clock_termination:
        operation=receipt('field_report_operation_v2',perf_counter_ns()-started,policy,manifest=_reference(output/'manifest.json'))
        (output/'report-operation.json').write_bytes(canonical(operation))
    return manifest


def audit_artifacts(report:Path,*,operation_policy=None)->JsonObject:
    policy=_policy(operation_policy)
    report=Path(report)
    if report.is_symlink() or (not report.is_dir() and (not report.is_file() or report.name!='findings.md')):
        raise ValueError('audit requires an existing findings.md or report directory')
    output=report if report.is_dir() else report.parent
    manifest=read_json(output/'manifest.json')
    if manifest.get('kind') in ('trajectory_report_manifest_v1','trajectory_report_manifest_v2'):
        from .trajectory_reporting import audit_trajectory_report
        return audit_trajectory_report(report,operation_policy=policy)
    started=perf_counter_ns()
    new=_manifest_version(manifest)
    manifest_ref=_reference(output/'manifest.json')
    if new:read_report_operation(output,manifest,manifest_ref,family='field')
    for ref in manifest['references']:_verify_reference(ref)
    for relative,sha in manifest['outputs'].items():
        path=output/relative
        if Path(relative).is_absolute() or '..' in Path(relative).parts:raise IntegrityError('unsafe output path')
        _verify_reference(dict(path=str(path.resolve()),sha256=sha))
    tables,references,canonical_roots=_assemble([Path(p) for p in manifest['artifact_roots']])
    _protect_output(output,references,canonical_roots)
    if references!=manifest['references']:raise IntegrityError('report references differ from canonical evidence closure')
    if canonical(tables)!=(output/'tables/scalars.json').read_bytes():raise IntegrityError('scalar table or claimed stage differs from canonical evidence')
    if _findings(tables)!=(output/'findings.md').read_text():raise IntegrityError('findings differ from evidence-derived claims')
    if file_hash(output/'tables/scalars.json')!=manifest['figures_source_sha256']:raise IntegrityError('figure source table changed')
    from .report_figures import export_figures
    with tempfile.TemporaryDirectory() as tmp:
        names=export_figures(output/'tables/scalars.json',Path(tmp))
        if names!=manifest['figures']:raise IntegrityError('figure family set changed')
        for name in names:
            if file_hash(Path(tmp)/name)!=file_hash(output/'figures'/name):raise IntegrityError('figure differs from regenerated scalar table')
    result=dict(schema_version=1,passed=True,references=len(references),runs=len(tables['runs']),
                scalar_table_sha256=file_hash(output/'tables/scalars.json'),historical_evidence_only=True)
    if not policy.wall_clock_termination:
        result['operation_receipt']=receipt('field_audit_operation_v2',perf_counter_ns()-started,policy,manifest=manifest_ref)
    return result
