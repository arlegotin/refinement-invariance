"""Auditable paired learning outcomes from frozen, retained evidence only."""
from collections import defaultdict
from pathlib import Path
import tempfile
from time import perf_counter_ns
import numpy as np

from .report_operations import operation_policy as _policy, descriptor, receipt, read_report_operation, read_legacy_report_operation
from .artifacts import IntegrityError
from .configuration import fields, read_json
from .provenance import canonical, digest, file_hash
from .trajectory_config import ALL_METHOD_IDS, LOCAL_IDS
from .trajectory_evidence import (FINALIZED_KINDS, read_stage_receipt, read_receipt,
                                  verify_file, suite_endpoints)
from .trajectory_report_inputs import load_trajectory_report_inputs, stage_snapshot, protect_output

FIGURES=('risk_budget.png','twin_eta.png','stratum_effects.png','time_risk_cost.png')
SCIENCE_PATHS=('tables/scalars.json','findings.md','execution-summary.md')+tuple('figures/'+f for f in FIGURES)
WRITE_PATHS=SCIENCE_PATHS+('manifest.json','report-operation.json')
LIMITS=(
    'C is the protected primary finite-gradient-budget population-risk endpoint; negative favors right_raw.',
    'Final risk and D are separately labeled guardrails/secondary endpoints, never alternate primary tests.',
    'The fresh four-suite all-method frontier is descriptive, not protected optimizer superiority evidence.',
    'A positive publication requires unchanged independently seeded replication and an independent oracle; every linked outcome is retained.',
    'Fixture results, including numerically positive examples, are never production claim eligible.',
    'AUC improvement with worse final risk or measured cost is a tradeoff, not uniform superiority.',
    'D support does not establish mediation; this bounded synthetic full-rank diagnostic establishes no generalization, deployment, low-rank, stateful-invariance or best-optimizer claim.',
    'Whole suites are independent units; tasks, methods, twins, curve chunks and steps never inflate N.',
    'Failures, geometry stress, stalls and target nonattainment remain visible; no valid-subset primary inference.',
    'Endpoint invertibility checks do not certify an interpolating segment. Physical replay costs may exceed the logical gradient horizon.')


def _stats(values):
    from .analysis import paired_interval
    finite=[v for v in values if v is not None]
    result=dict(planned_n=len(values),complete_n=len(finite),mean=None,lower=None,upper=None,
                uncertainty='descriptive 95% Student-t across whole-suite means; unadjusted')
    if len(finite)!=len(values) or not finite:return result
    result['mean']=float(np.mean(finite))
    if len(finite)>1:
        interval=paired_interval(np.asarray(finite,dtype=np.float64))
        result.update(lower=interval['lower'],upper=interval['upper'])
    return result


def _access(method):
    if method in LOCAL_IDS:return 'own factor, local gradient, fixed method configuration; no evaluator data'
    if method.startswith('least_squares_'):return 'training X/Y; direct one-shot unrestricted dense least squares'
    if method in ('dense_gd','dense_adam','dense_lbfgs'):return 'training X/Y and dense parameter/native state; sham rewrites'
    return 'training X/Y, complete factor context and global gradient; contextual control'


def _run_tables(stage,value):
    from .trajectory_oracle import _quadratic_energy, _independent_product, _close
    from .trajectory_artifacts import validate_curve_chain,load_curve_chunk,load_task_case,load_terminal_state
    from .artifacts import RowKey
    config=value['config'];root=Path(config['artifact_root']);snapshot=stage_snapshot(value)
    # Independent row covariance algebra and differently associated products.
    # Discard this fresh operation's timing; only retained measurements enter science.
    oracle=dict(passed=not snapshot['missing_suite_ids'],checked_points=0,checked_models=0,
        missing_suite_ids=snapshot['missing_suite_ids'],scope='frozen finalized subset only',
        algebra='direct row covariance quadratic forms; right-associated factor products')
    values,detail=suite_endpoints(snapshot,config)
    rows=[];curves=[];separation=[];risk_cells=defaultdict(dict)
    for suite in snapshot['suites']:
        summaries={(s['key']['case_id'],s['key']['method_id']):s['summary'] for s in suite['summaries']}
        for row in suite['rows']:
            cid=row['case_id'];method=row['method_id'];summary=summaries[(cid,method)]
            identity=dict(stage=stage,suite_id=suite['suite_id'],case_id=cid,method_id=method)
            rows.append(dict(identity,kind=row['kind'],status=row['status'],summary=summary,
                             terminal=row))
            key=RowKey(**{k:row[k] for k in ('run_id','replication_id','phase','suite_id','case_id','method_id','mass_id')})
            task=load_task_case(root,row['task_ref'],key,value['provenance']).task
            signal=_quadratic_energy(task.T,task.covariance)
            import math
            noise=math.fsum(task.noise_std**2 for _ in range(task.T.shape[0]))/2
            def risks(W):
                excess=_quadratic_energy(W-task.T,task.covariance)
                residual=W@task.X-task.Y
                return excess,excess+noise,float(np.sum(residual*residual)/(2*task.X.shape[1]))
            if row['kind']=='direct':
                if row['terminal_ref'] is not None:
                    model,_=load_terminal_state(root,row['terminal_ref'],key,'direct',value['provenance'])
                    _close(risks(_independent_product(model)),[row['metrics'][k] for k in ('excess_risk','total_risk','loss')],'direct risk/loss')
                    oracle['checked_models']+=1
                continue
            _close([signal,noise],[summary['target_signal'],summary['noise_floor']],'signal/noise')
            histories={a:[] for a in ('rewritten','unrewritten')};products={a:{} for a in histories}
            for ref in validate_curve_chain(root,row['curve_tail'],key)['chunks']:
                payload,Ws=load_curve_chunk(root,ref,key)
                for record,W in zip(payload['records'],Ws):
                    observed=risks(W);oracle['checked_points']+=1
                    if record['metrics_failure_reason'] is None:
                        _close(observed,[record[k] for k in ('excess_risk','total_risk','loss')],'curve risk/loss')
                    histories[record['arm']].append((record,observed))
                    products[record['arm']][record['budget']]=W
                    curves.append(dict(identity,**record))
                    cell=(method,record['arm'],record['budget'])
                    risk_cells[cell].setdefault(suite['suite_id'],{})[cid]=record['excess_risk']/summary['target_signal'] if record['excess_risk'] is not None else None
            expected_separation=[dict(budget=k,frobenius=float(np.linalg.norm(products['rewritten'][k]-products['unrewritten'][k])))
                for k in sorted(products['rewritten'].keys()&products['unrewritten'].keys())]
            if summary['twin_separation']!=expected_separation:raise IntegrityError('retained twin separation changed')
            for arm,terminal in row['arms'].items():
                model,_=load_terminal_state(root,terminal['terminal_ref'],key,arm,value['provenance'])
                W=_independent_product(model);oracle['checked_models']+=1
                history=histories[arm];saved=summary['arms'][arm]
                if history:
                    _close(W,products[arm][history[-1][0]['budget']],'terminal versus final curve')
                    if history[-1][0]['metrics_failure_reason'] is None:
                        _close(risks(W)[:2],[saved['final_excess_risk'],saved['final_total_risk']],'final risk')
                    elif saved['final_excess_risk'] is not None or saved['final_total_risk'] is not None:
                        raise IntegrityError('failed evaluator acquired a finite final risk')
                if saved['complete']:
                    _close(sum(risk[0] for record,risk in history)/row['horizon']/signal,saved['normalized_risk_auc'],'normalized AUC')
                for name,metric in (('risk','total_risk'),('training','loss')):
                    for target in saved['time_to_target'].get(name,[]):
                        hit=next((r for r,_ in history if r[metric] is not None and r[metric]<=target['threshold']),None)
                        expected=dict(threshold=target['threshold'],attained=hit is not None,
                            gradient_budget=None if hit is None else hit['budget'],elapsed_ns=None if hit is None else hit['elapsed_ns'],
                            right_censored=hit is None,last_observed_budget=history[-1][0]['budget'] if history else 0)
                        if target!=expected:raise IntegrityError('retained censoring differs from accepted curves')
            separation.extend(dict(identity,**r) for r in expected_separation)
    risk=[]
    for (method,arm,budget),suites in sorted(risk_cells.items()):
        vector=[]
        for sid in snapshot['planned_suite_ids']:
            cells=suites.get(sid,{})
            vector.append(sum(cells.values())/len(config['stratum_ids']) if len(cells)==len(config['stratum_ids']) and all(v is not None for v in cells.values()) else None)
        risk.append(dict(stage=stage,method_id=method,arm=arm,budget=budget,**_stats(vector)))
    effects=[]
    for s in config['stratum_ids']:
        cid=f'tr-s{s:03d}-d0';vector=[]
        for suite in detail:
            cell=next((c for c in suite['cells'] if c['case_id']==cid),None)
            vector.append(None if cell is None else cell['primary'])
        effects.append(dict(stage=stage,case_id=cid,**_stats(vector)))
    return dict(stage=stage,role='protected primary pair' if stage in ('confirmatory','replication') else 'descriptive',
        config=config,provenance=value['provenance'],planned_n=len(snapshot['planned_suite_ids']),
        planned_strata_per_suite=len(config['stratum_ids']),missing_suite_ids=snapshot['missing_suite_ids'],
        values=values,details=detail,rows=rows,curves=curves,risk_budget=risk,twin_separation=separation,
        stratum_effects=effects,independent_oracle=oracle,
        suite_costs=[dict(suite_id=s['suite_id'],receipt=s['receipt']) for s in snapshot['suites']])


def _resource_tables(references,stages=None,*,report_read=None):
    receipts=[];seen=set();root_storage={};attempts=[];completed_attempts=set();unfinished=[];unfinished_seen=set();recovery_history=[];operation_snapshots={};new_science=False
    for ref in references:
        path=Path(ref['path'])
        if path.suffix!='.json':continue
        envelope=read_json(path) if report_read is None else report_read.json(ref)
        if not isinstance(envelope,dict):continue
        if envelope.get('kind')=='trajectory_protocol_v3':new_science=True
        if envelope.get('kind')=='trajectory_operation_accounting_v1':
            from .trajectory_unfinished import read_operation_accounting
            value=read_operation_accounting(ref) if report_read is None else report_read.operation(ref);root=value['artifact_root']
            if root in operation_snapshots and operation_snapshots[root]!=value:
                raise IntegrityError('conflicting frozen operation accounting for one root')
            operation_snapshots[root]=value
        if envelope.get('kind')=='trajectory_execution_recovery_v1':
            from .trajectory_recovery import read_execution_recovery
            value=(read_execution_recovery(dict(ref,kind='trajectory_execution_recovery_v1')) if report_read is None else report_read.recovery(dict(ref,kind='trajectory_execution_recovery_v1')))
            recovery_history.append(dict(reference=dict(ref,kind='trajectory_execution_recovery_v1'),
                previous_report_input=value['previous_report_input'],amendment=value['amendment'],
                previous_run_id=value['previous_run_id'],corrected_run_id=value['run_id'],
                additional_runtime_ns=value['additional_runtime_ns'],shared_storage_budget_bytes=value['shared_storage_budget_bytes'],
                aggregate_original_ceiling_certified=False,claim_eligible=False))
        if envelope.get('kind')=='trajectory_unfinished_stage_v1':
            from .trajectory_unfinished import read_unfinished_stage
            value=read_unfinished_stage(ref) if report_read is None else report_read.unfinished(ref).payload_copy()
            identity=(value['artifact_root'],value['stage'])
            if identity not in unfinished_seen:
                unfinished_seen.add(identity);unfinished.append(dict(reference=dict(ref,kind='trajectory_unfinished_stage_v1'),
                    stage=value['stage'],artifact_root=value['artifact_root'],known_elapsed_ns=value['known_elapsed_ns'],
                    unknown_boundaries=value['unknown_boundaries'],partial_row_count=len(value['terminal_rows']),
                    terminal_rows=value['terminal_rows'],completed_suite_ids=value['completed_suite_ids']))
        if envelope.get('kind')=='trajectory_producer_attempt_v1':attempts.append(ref)
        if envelope.get('kind') not in FINALIZED_KINDS or 'payload' not in envelope:continue
        kind=envelope['kind'];typed=dict(ref,kind=kind);value=read_stage_receipt(typed)[0] if report_read is None else report_read.stage_payload(typed)
        if 'attempt' in value:completed_attempts.add(value['attempt']['sha256'])
        root=value['artifact_root'];category='execution' if kind in ('trajectory_stage_v1','trajectory_pilot_v1') else kind
        if (root,category) in seen:raise IntegrityError('overlapping scientific cost receipts')
        seen.add((root,category));root_storage[root]=max(root_storage.get(root,0),value['finalization']['retained_bytes'])
        receipts.append(dict(kind=kind,reference=typed,elapsed_ns=value['elapsed_ns'],
            peak_rss_bytes=value['peak_rss_bytes'],accounting_status=value['accounting_status'],
            resource_passed=value['resource_passed'],artifact_root=root,
            **({'operation_root':value['execution_owner']['artifact_root']} if 'execution_owner' in value else {})))
    unresolved=[r for r in attempts if r['sha256'] not in completed_attempts]
    missing=[name for name,entry in (stages or {}).items() if entry['status']=='incomplete' and not entry['attempts']]
    root_elapsed={}
    for value in receipts+unfinished:
        root=value.get('operation_root',value['artifact_root']);root_elapsed[root]=root_elapsed.get(root,0)+value.get('elapsed_ns',value.get('known_elapsed_ns',0))
    for root,value in operation_snapshots.items():root_elapsed[root]=max(root_elapsed.get(root,0),value['known_elapsed_ns'])
    complete=(not unresolved and not unfinished and not missing and all(r['accounting_status']=='exact' for r in receipts)
        and all(v['accounting_complete'] for v in operation_snapshots.values()))
    return dict(receipts=receipts,unresolved_attempts=unresolved,unfinished_stages=unfinished,
        execution_recovery_history=recovery_history,
        **({'operation_accounting':list(operation_snapshots.values())} if operation_snapshots else {}),
        unresolved_stage_accounting=missing,resource_ceiling_certified=complete and all(r['resource_passed'] for r in receipts)
            and all(root in {r.get('operation_root',r['artifact_root']) for r in receipts} for root in operation_snapshots),
        elapsed_scope='exact' if complete else 'lower_bound',
        scientific_elapsed_ns=sum(root_elapsed.values()),
        peak_rss_bytes=max([0]+[r['peak_rss_bytes'] for r in receipts]),
        accounting_complete=complete,
        retained_closure_bytes=sum(Path(r['path']).stat().st_size for r in references),
        sealed_storage_by_root=root_storage,
        storage_policy='closure bytes count immutable evidence once; per-root sealed storage is an as-of measurement, not a live inventory',
        **({'report_and_audit_operation_policy':'independent operation policy; see report/audit operation receipts'} if new_science else
           {'report_and_audit_allowance_seconds_each':600}),
        cost_windows=['data','gradient','objective_trial','context','rewrite','io','evaluator','report'],
        report_cost_policy='fresh report/audit work is measured separately in operation receipts, never added to scientific tables')


def assemble_trajectory_report(roots):
    from .trajectory_report_read import _ReportReadScope
    with _ReportReadScope() as report_read:
        result=_assemble_trajectory_report(roots,report_read=report_read)
        report_read.barrier(result[1])
        return result


def _assemble_trajectory_report(roots,*,report_read=None):
    """Reconstruct deterministic scientific tables; no producer or current source calls."""
    from .trajectory_report_inputs import _load_trajectory_report_inputs
    index,references,canonical_roots=_load_trajectory_report_inputs(roots,report_read=report_read)
    stages={};runs=[];selection=[];controls=[]
    for stage,entry in index['stages'].items():
        statuses=[]
        for ref in entry['receipts']:
            value=read_stage_receipt(ref)[0] if report_read is None else report_read.stage_payload(ref)
            statuses.append(dict(kind=ref['kind'],resource_passed=value['resource_passed'],
                accounting_status=value['accounting_status'],outcome=value.get('claim_status',value.get('planning_status',value.get('status')))))
            if ref['kind'] in ('trajectory_stage_v1','trajectory_pilot_v1'):
                if report_read is not None:report_read.mark_nonreusable('opaque completed suite table')
                runs.append(_run_tables(stage,value))
            if ref['kind']=='trajectory_selection_v1':selection.append(value)
            if ref['kind']=='trajectory_pilot_v1':
                from .trajectory_protocol import verify_pilot_plan
                verify_pilot_plan(ref,value['config'],value['provenance'],require_feasible=False)
        stages[stage]=dict(status=entry['status'],reason=entry['reason'],receipts=entry['receipts'],attempts=entry['attempts'],outcomes=statuses)
    for ref in index['controls']:
        value=read_stage_receipt(ref,'trajectory_eta_controls_v1')[0] if report_read is None else report_read.stage_payload(ref,kind='trajectory_eta_controls_v1');controls.append(value)
    primary=dict(label='C = A_right,rewritten - A_gd_raw,rewritten',independent_unit='whole suite',
        planned_n=None,planned_strata_per_suite=None,claim_eligible=False,publication_status='not_run',inference=None,
        qualification_snapshot=index['qualification_snapshot'])
    secondary=dict(final_risk=dict(label='normalized right-minus-GD final total risk; guardrail',inference=None),
                   D=dict(label='D = (A_right,R - A_right,U) - (A_GD,R - A_GD,U); secondary',inference=None))
    if index['qualification_snapshot'] is not None:
        if report_read is not None:report_read.mark_nonreusable('opaque protected qualification')
        from .trajectory_protocol import load_trajectory_inference
        protocol=read_json(verify_file(index['protected_protocol']))
        result=load_trajectory_inference(protocol,qualification_snapshot=index['qualification_snapshot'])
        eligible=bool(protocol['claim_eligible'] and result['replication']['positive'])
        primary.update(planned_n=result['inference']['planned_n'],planned_strata_per_suite=len(protocol['config']['stratum_ids']),
            claim_eligible=eligible,publication_status='replicated_population_specific_improvement' if eligible else result['claim_status'],
            inference=result['inference'],replication=result['replication'],cost_tradeoff=result['cost_tradeoff'],
            scope=protocol['config']['execution_scope'])
        if protocol['config']['execution_scope']=='fixture':primary['publication_status']='fixture_nonclaimable'
        for name in secondary:secondary[name]['inference']=result['inference']['endpoints'][name]
    methods=[]
    for method in ALL_METHOD_IDS:
        settings=[dict(stage=r['stage'],configuration=m) for r in runs for m in r['config']['method_configs'] if m['method_id']==method]
        records=[row for r in runs for row in r['rows'] if row['method_id']==method]
        costs=[]
        for row in records:
            terminal=row['terminal']
            if row['kind']=='pair':costs.extend(dict(stage=row['stage'],suite_id=row['suite_id'],case_id=row['case_id'],arm=a,**v['cost']) for a,v in terminal['arms'].items())
            else:costs.append(dict(stage=row['stage'],suite_id=row['suite_id'],case_id=row['case_id'],kind='one_shot',solver_metadata=terminal['solver_metadata']))
        methods.append(dict(method_id=method,access=_access(method),settings=settings,cost=costs,
            status='observed' if records else 'not_run',planned_rows=sum(r['planned_n']*r['planned_strata_per_suite'] for r in runs if any(m['method_id']==method for m in r['config']['method_configs'])),
            observed_rows=len(records),failed_rows=sum(r['status']=='failure' for r in records),
            alias='selected_blend' if method=='right_raw' else None,
            rewrite_role='one-shot reference' if method.startswith('least_squares_') else 'sham event' if method in ('dense_gd','dense_adam','dense_lbfgs') else 'factor split'))
    tables=dict(schema_version=1,kind='trajectory_report_tables_v1',primary=primary,secondary=secondary,
        stages=stages,runs=runs,methods=methods,alias={'selected_blend':'right_raw'},selection=selection,
        eta_controls=controls,controls_reason=index['controls_reason'],resources=_resource_tables(references,index["stages"],report_read=report_read),
        claim_limits=list(LIMITS),descriptive_frontier=dict(prespecified_suite_count=4,protected=False),
        failures=[dict(stage=r['stage'],suite_id=row['suite_id'],case_id=row['case_id'],method_id=row['method_id'],terminal=row['terminal']) for r in runs for row in r['rows'] if row['status']=='failure'])
    return tables,references,canonical_roots


def _findings(tables):
    p=tables['primary']
    lines=['# Paired refinement training outcomes','',f"Publication status: **{p['publication_status']}**. Production claim eligible: **{p['claim_eligible']}**.",'',
        p['label']+'. Independent unit: whole suite.',f"Planned N: {p['planned_n']}; planned strata per suite: {p['planned_strata_per_suite']}.",'']
    if p['inference']:
        lines += [f"Final-risk regression: **{p['inference']['final_risk_regression']}**. Right slower on retained measured cost: **{p['cost_tradeoff']['right_slower']}**.",'']
        for name,endpoint in p['inference']['endpoints'].items():
            lines += [f"{name}: paired_student_t={endpoint['student_t']}; percentile_bootstrap={endpoint['bootstrap']}.",'']
        lines += [f"All linked replication outcomes: {p['replication']}.",'']
    lines += ['| Stage | Status | Reason / retained outcomes |','| --- | --- | --- |']
    for name,s in tables['stages'].items():lines.append(f"| {name} | {s['status']} | {s['reason'] or s['outcomes']} |")
    lines += ['','All 18 methods are listed; selected_blend aliases right_raw and adds no hypothesis.','',
        '| Method | Status / failed rows | Access |','| --- | --- | --- |']
    for m in tables['methods']:lines.append(f"| {m['method_id']} | {m['status']} / {m['failed_rows']} | {m['access']} |")
    if tables['resources']['unfinished_stages']:
        lines += ['','| Unfinished stage | Retained partial terminal rows | Complete suite observations from partial rows |',
            '| --- | --- | --- |']
        for value in tables['resources']['unfinished_stages']:
            lines.append(f"| {value['stage']} | {value['partial_row_count']} | 0 |")
    lines += ['',f"Retained scientific elapsed ({tables['resources']['elapsed_scope']}) ns: {tables['resources']['scientific_elapsed_ns']}. Accounting complete: {tables['resources']['accounting_complete']}.",
        'Cost windows: data, gradient, objective trials, context, rewrites, I/O, evaluator, report. Physical recovery and objective-only calls remain separate from optimizer budgets.',
        'Settings, all trials and tuning limitations, all four arm AUC/final risks, signed rewrite penalties, failures, geometry flags, determinant/condition histories and censored risk/training targets are retained in tables/scalars.json.',
        'The time/risk/cost figure uses retained optimizer time and one-shot reference costs; it is descriptive. Exact eta controls have no sampling bands.',
        f"Eta controls absence reason: {tables['controls_reason']}.",'']
    lines.extend('- '+limit for limit in tables['claim_limits'])
    return '\n'.join(lines)+'\n'


def _execution_summary(tables):
    return '\n'.join(['# Linked trajectory execution summary','',
        'This report retains historical scientific costs. Fresh rendering/audit costs have separate operation receipts.',
        '']+[f"- {name}: {value['status']}; {value['reason'] or 'retained sealed receipts'}" for name,value in tables['stages'].items()]+[
        '',f"Publication: {tables['primary']['publication_status']}",
        'Historical field reports and their source ledger are unchanged.',''])


def _operation(kind,started,policy,*,manifest=None):
    return receipt(kind,perf_counter_ns()-started,policy,manifest=manifest)


def build_trajectory_report(artifact_roots:list[Path],output:Path,*,operation_policy=None)->dict:
    policy=_policy(operation_policy)
    started=perf_counter_ns();output=Path(output)
    from .trajectory_report_read import _ReportReadScope
    with _ReportReadScope() as report_read:
        tables,refs,roots=_assemble_trajectory_report(artifact_roots,report_read=report_read)
        report_read.barrier(refs)
        protect_output(output,refs,roots,WRITE_PATHS)
        output.mkdir(parents=True,exist_ok=True);(output/'tables').mkdir(exist_ok=True);(output/'figures').mkdir(exist_ok=True)
        table=output/'tables/scalars.json';table.write_bytes(canonical(tables))
        from .trajectory_figures import export_trajectory_figures
        figures=export_trajectory_figures(table,output/'figures')
        (output/'findings.md').write_text(_findings(tables))
        (output/'execution-summary.md').write_text(_execution_summary(tables))
        renderer={name:file_hash(Path(__file__).with_name(name)) for name in ('trajectory_reporting.py','trajectory_report_inputs.py','trajectory_figures.py')}
        manifest=dict(schema_version=1,kind='trajectory_report_manifest_v1',artifact_roots=[str(Path(p).resolve()) for p in artifact_roots],
            references=refs,outputs={name:file_hash(output/name) for name in SCIENCE_PATHS},figures=list(figures),
            figures_source_sha256=file_hash(table),renderer_identity=renderer,
            historical_source_policy='run provenance is retained in scalar tables; current renderer identity is separate')
        if not policy.wall_clock_termination:
            manifest.update(schema_version=2,kind='trajectory_report_manifest_v2',operation=descriptor('trajectory'))
        report_read.barrier(refs)
        protect_output(output,refs,roots,WRITE_PATHS)
        (output/'manifest.json').write_bytes(canonical(manifest))
        manifest_ref=report_read.pin(output/'manifest.json')
        operation=_operation('trajectory_report_operation_v2',started,policy,manifest=manifest_ref)
        (output/'report-operation.json').write_bytes(canonical(operation))
        if operation.get('within_allowance') is False:
            from .runner import GateError
            raise GateError('trajectory report exceeded its separate 600-second allowance; receipt retained')
        return manifest


def audit_trajectory_report(report:Path,*,operation_policy=None)->dict:
    policy=_policy(operation_policy)
    started=perf_counter_ns();report=Path(report)
    from .trajectory_report_read import _ReportReadScope
    with _ReportReadScope() as report_read:
        if report.is_symlink() or not report.exists() or not report.is_dir() and report.name!='findings.md':
            raise ValueError('audit requires report directory or findings.md')
        output=report if report.is_dir() else report.parent;manifest=report_read.read_input(output/'manifest.json')
        version=(manifest.get('schema_version'),manifest.get('kind'))
        if type(manifest.get('schema_version')) is not int or version not in ((1,'trajectory_report_manifest_v1'),(2,'trajectory_report_manifest_v2')):
            raise ValueError('unknown report manifest')
        fields(manifest,({'schema_version','kind','artifact_roots','references','outputs','figures','figures_source_sha256','renderer_identity','historical_source_policy'}|({'operation'} if version[0]==2 else set())),'trajectory report manifest')
        manifest_ref=report_read.pin(output/'manifest.json')
        if version[0]==2:read_report_operation(output,manifest,manifest_ref,family='trajectory',report_read=report_read)
        else:read_legacy_report_operation(output,report_read=report_read)
        if set(manifest['outputs'])!=set(SCIENCE_PATHS) or manifest['figures']!=list(FIGURES):raise IntegrityError('scientific output set changed')
        for ref in manifest['references']:report_read.bytes(ref)
        tables,refs,roots=_assemble_trajectory_report([Path(p) for p in manifest['artifact_roots']],report_read=report_read)
        report_read.barrier(refs)
        protect_output(output,refs,roots,WRITE_PATHS)
        if refs!=manifest['references']:raise IntegrityError('report transitive closure changed')
        for relative,sha in manifest['outputs'].items():report_read.bytes(dict(path=str((output/relative).resolve()),sha256=sha))
        if canonical(tables)!=(output/'tables/scalars.json').read_bytes():raise IntegrityError('scalar table differs from retained evidence')
        if _findings(tables)!=(output/'findings.md').read_text() or _execution_summary(tables)!=(output/'execution-summary.md').read_text():
            raise IntegrityError('findings or execution status differs from retained evidence')
        if file_hash(output/'tables/scalars.json')!=manifest['figures_source_sha256']:raise IntegrityError('figure source changed')
        from .trajectory_figures import export_trajectory_figures
        with tempfile.TemporaryDirectory() as tmp:
            names=export_trajectory_figures(output/'tables/scalars.json',Path(tmp))
            if list(names)!=manifest['figures']:raise IntegrityError('figure families changed')
            for name in names:
                if file_hash(Path(tmp)/name)!=file_hash(output/'figures'/name):raise IntegrityError('figure differs from scalar-derived rendering')
        input_ref=report_read.pin(Path(manifest['artifact_roots'][0])/'report-input.json')
        manifest_ref=report_read.pin(output/'manifest.json')
        report_read.barrier(refs)
        operation=_operation('trajectory_audit_operation_v2',started,policy,manifest=manifest_ref)
        return dict(schema_version=1,passed=operation.get('within_allowance',True),references=len(refs),historical_evidence_only=True,
            report_input=input_ref,
            report_manifest=manifest_ref,
            resampling_repeated=False,operation_receipt=operation)
