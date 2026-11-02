"""Historical reports must preserve denominators, bytes and every evidence edge."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rilo.artifacts import IntegrityError
from rilo.configuration import read_json
from rilo.provenance import canonical, file_hash
from rilo.trajectory_protocol import prepare_trajectory_protocol, freeze_trajectory_protocol, run_trajectory_phase
from rilo.trajectory_evidence import file_reference
from tests.test_trajectory_config import fixture_config


class InventoryReportBoundaryTests(unittest.TestCase):
    def test_flat_backing_precedes_owner_but_exact_index_and_prewrite_barrier_hold(self):
        from tests.test_resource_inventory_integration import provision_fixture,forbid_inventory_materialization
        from rilo.trajectory_report_inputs import REPORT_STAGES,build_trajectory_report_input,load_trajectory_report_inputs
        from rilo.trajectory_reporting import build_trajectory_report,_assemble_trajectory_report
        from rilo.trajectory_report_read import _ReportReadScope
        import json
        import rilo.trajectory_reporting as reporting
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();config,protocol,pref,value=provision_fixture(root)
            stages={s:dict(status='not_run',reason='not scheduled',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
            stages[config['stage']]=dict(status='incomplete',reason='not started',receipts=[],protocols=[file_reference(config['protocol_path'])],attempts=[])
            folder=root/'input';path=folder/'report-input.json'
            with forbid_inventory_materialization():
                build_trajectory_report_input(path,stages=stages,controls_reason='not scheduled')
                original=path.read_bytes();index=json.loads(original)
                backing=json.loads(Path(value['inventory']['path']).read_bytes())['records']
                forged=dict(index,references=[backing]+index['references']);path.write_bytes(canonical(forged))
                with self.assertRaises(IntegrityError):load_trajectory_report_inputs([folder])
                with self.assertRaises(IntegrityError):_assemble_trajectory_report([folder])
                path.write_bytes(original)
                # Pin first, then replace the child byte-identically while an
                # output aliases the original inode. No output may be written.
                out=root/'output';(out/'tables').mkdir(parents=True)
                child=Path(value['measurement']['path']);os.link(child,out/'tables/scalars.json')
                kept=child.read_bytes();real=reporting._assemble_trajectory_report
                def replace(*args,**kwargs):
                    result=real(*args,**kwargs)
                    replacement=child.with_suffix('.new');replacement.write_bytes(kept);replacement.replace(child)
                    return result
                with patch.object(reporting,'_assemble_trajectory_report',side_effect=replace):
                    with self.assertRaises((ValueError,IntegrityError)):build_trajectory_report([folder],out)
                self.assertEqual((out/'tables/scalars.json').read_bytes(),kept)
                self.assertFalse((out/'manifest.json').exists())


class TrajectoryReportingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.config = fixture_config(cls.root/'primary', 'confirmatory')
        cls.config['stratum_ids'] = [3]
        cls.protocol = freeze_trajectory_protocol(prepare_trajectory_protocol(cls.config), Path(cls.config['protocol_path']))
        run_trajectory_phase(cls.config, protocol=cls.protocol)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def api(self):
        from rilo import trajectory_reporting as reporting
        from rilo.trajectory_report_inputs import build_trajectory_report_input, REPORT_STAGES
        return reporting, build_trajectory_report_input, REPORT_STAGES

    def index(self, name='input'):
        reporting, builder, stages = self.api()
        entries = {s:dict(status='not_run', reason='fixture branch not scheduled', receipts=[], protocols=[]) for s in stages}
        entries['confirmatory'] = dict(status='completed', reason=None,
            receipts=[read_json(Path(self.config['artifact_root'])/'run-result.json')],
            protocols=[file_reference(self.config['protocol_path'])])
        entries['inference'] = dict(status='completed', reason=None,
            receipts=[read_json(Path(self.config['artifact_root'])/'inference.json')], protocols=[])
        root=self.root/name
        builder(root/'report-input.json', stages=entries,
            protected_protocol=file_reference(self.config['protocol_path']), controls=[],
            controls_reason='deterministic controls not scheduled in this fixture')
        return reporting, root

    def test_immutable_schema_and_primary_denominator(self):
        reporting, root = self.index()
        index=read_json(root/'report-input.json')
        self.assertEqual(index['kind'],'trajectory_report_input_v1')
        self.assertEqual(set(index['qualification_snapshot']), {'schema_version','parent_inference','parent_oracle','parent_error','children','finalizations','attempt_evidence'})
        with self.assertRaises((IntegrityError,ValueError)):
            self.index()
        duplicate=copy.deepcopy(index['stages'])
        duplicate['confirmatory']['receipts']*=2
        _,builder,_=self.api()
        with self.assertRaisesRegex((IntegrityError,ValueError),'duplicate'):
            builder(self.root/'duplicate/report-input.json',stages=duplicate,
                protected_protocol=index['protected_protocol'],controls_reason='not scheduled')
        output=self.root/'report'
        manifest=reporting.build_trajectory_report([root],output)
        tables=read_json(output/'tables/scalars.json')
        self.assertEqual(len(tables['methods']),18)
        operations=tables['resources']['operation_accounting']
        self.assertEqual(len(operations),1)  # Execution and inference share one physical owner root.
        receipts=tables['resources']['receipts']
        self.assertEqual(tables['resources']['scientific_elapsed_ns'],max(sum(r['elapsed_ns'] for r in receipts),operations[0]['known_elapsed_ns']))
        self.assertEqual(tables['alias'],{'selected_blend':'right_raw'})
        self.assertEqual(tables['primary']['label'],'C = A_right,rewritten - A_gd_raw,rewritten')
        self.assertEqual(tables['primary']['independent_unit'],'whole suite')
        self.assertEqual(tables['primary']['planned_n'],2)
        self.assertEqual(tables['primary']['planned_strata_per_suite'],1)
        self.assertFalse(tables['primary']['claim_eligible'])
        self.assertEqual(set(tables['secondary']),{'final_risk','D'})
        self.assertEqual(tables['stages']['frontier']['status'],'not_run')
        for method in tables['methods']:
            self.assertIn('access',method);self.assertIn('settings',method)
            self.assertIn('cost',method);self.assertIn('status',method)
        self.assertEqual(set(manifest['figures']),{'risk_budget.png','twin_eta.png','stratum_effects.png','time_risk_cost.png'})
        self.assertTrue(reporting.audit_trajectory_report(output)['passed'])

    def test_historical_no_science_and_byte_identical_regeneration(self):
        reporting, root=self.index('historical-input')
        from rilo import reporting as dispatch
        with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
             patch('rilo.trajectory_tasks.generate_regression_case',side_effect=AssertionError('draw')), \
             patch('rilo.analysis.bootstrap_interval',side_effect=AssertionError('bootstrap')), \
             patch('rilo.trajectory_steps.finite_controls',side_effect=AssertionError('eta recomputation')):
            first=dispatch.build_report([root],self.root/'historical-a')
            second=dispatch.build_report([root],self.root/'historical-b')
            self.assertEqual(first['outputs'],second['outputs'])
            self.assertTrue(dispatch.audit_artifacts(self.root/'historical-a/findings.md')['passed'])
        self.assertFalse(any('checkpoint' in r['path'] for r in first['references']))
        for component in ('trajectory_tasks_arrays','trajectory_terminals_arrays','trajectory_curves_arrays','trajectory_evidence_arrays'):
            self.assertTrue(any(component in r['path'] for r in first['references']),component)

    def test_new_operation_over_600_seconds_preserves_old_science(self):
        from rilo import reporting as dispatch
        from rilo.execution_policy import policy_for_config
        from rilo.trajectory_oracle import audit_trajectory_oracle
        reporting,root=self.index('uncapped-input')
        before={r['path']:Path(r['path']).read_bytes() for r in read_json(root/'report-input.json')['references']}
        legacy=policy_for_config(self.config)
        first=reporting.build_trajectory_report([root],self.root/'capped-render',operation_policy=legacy)
        with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
             patch('rilo.trajectory_tasks.generate_regression_case',side_effect=AssertionError('draw')), \
             patch('rilo.analysis.bootstrap_interval',side_effect=AssertionError('resampling')):
            for name in ('uncapped-a','uncapped-b'):
                with patch('rilo.trajectory_reporting.perf_counter_ns',side_effect=[0,601*10**9]):
                    manifest=dispatch.build_report([root],self.root/name)
                self.assertEqual(manifest['outputs'],first['outputs'])
                operation=read_json(self.root/name/'report-operation.json')
                self.assertEqual(operation['kind'],'trajectory_report_operation_v2')
                self.assertEqual(operation['elapsed_ns'],601*10**9)
                self.assertFalse(operation['execution_policy']['wall_clock_termination'])
                self.assertNotIn('allowance_seconds',operation)
                with patch('rilo.trajectory_reporting.perf_counter_ns',side_effect=[0,602*10**9]):
                    result=dispatch.audit_artifacts(self.root/name)
                self.assertTrue(result['passed'])
                self.assertEqual(result['operation_receipt']['kind'],'trajectory_audit_operation_v2')
                self.assertEqual(result['operation_receipt']['elapsed_ns'],602*10**9)
            with patch('rilo.trajectory_oracle.perf_counter_ns',side_effect=[0,603*10**9]):
                self.assertTrue(audit_trajectory_oracle(Path(self.config['artifact_root']),self.config)['passed'])
        self.assertEqual(before,{path:Path(path).read_bytes() for path in before})

    def test_oracle_operation_records_fresh_and_cached_scope_without_changing_science(self):
        from rilo.trajectory_protocol import _retain_oracle
        from rilo.trajectory_report_inputs import build_trajectory_report_input, REPORT_STAGES, load_trajectory_report_inputs
        from rilo.trajectory_oracle_operations import read_oracle_operation
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);config=fixture_config(root/'science','confirmatory');config['stratum_ids']=[0]
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            run_trajectory_phase(config,protocol=protocol)
            raw=Path(config['artifact_root'])
            clock=iter([0,601*10**9,602*10**9])
            with patch('rilo.trajectory_protocol.perf_counter_ns',side_effect=lambda:next(clock)), \
                 patch('rilo.trajectory_oracle.perf_counter_ns',side_effect=[0,601*10**9]):
                result=_retain_oracle(config)
            operation_ref=read_json(raw/'oracle-operation.json')
            operation=read_oracle_operation(operation_ref)
            self.assertEqual(operation['mode'],'fresh_independent_audit')
            self.assertGreater(operation['elapsed_ns'],600*10**9)
            self.assertTrue(result['passed'])
            scientific={p:p.read_bytes() for p in raw.rglob('*') if p.is_file() and p.name!='oracle-operation.json'}
            with patch('rilo.trajectory_oracle.audit_trajectory_oracle',side_effect=AssertionError('must use cache')):
                cached=_retain_oracle(config)
            cached_operation=read_oracle_operation(read_json(raw/'oracle-operation.json'))
            self.assertEqual(cached_operation['mode'],'cached_receipt_readback')
            self.assertEqual(result,cached)
            self.assertEqual(scientific,{p:p.read_bytes() for p in scientific})
            self.assertEqual(operation['oracle'],cached_operation['oracle'])
            from rilo.trajectory_report_read import _ReportReadScope
            from rilo.provenance import digest
            for change in ('source','oracle','elapsed','mode','extra'):
                altered=copy.deepcopy(operation)
                if change=='source':altered['source_tree_hash']='0'*64
                elif change=='oracle':altered['oracle']=read_json(raw/'inference.json')
                elif change=='elapsed':altered['elapsed_ns']=True
                elif change=='mode':altered['mode']='fresh_independent_audit_unchecked'
                else:altered['deadline_seconds']=10**15
                path=raw/'trajectory_evidence'/('oracle-operation-'+digest(altered)+'.json')
                path.write_bytes(canonical(altered));bad=dict(file_reference(path),kind='trajectory_oracle_operation_v2')
                with self.subTest(change=change),self.assertRaises((IntegrityError,ValueError)):
                    read_oracle_operation(bad)
                with _ReportReadScope() as owner,self.assertRaises((IntegrityError,ValueError)):
                    owner.oracle_operation(bad)
            stages={s:dict(status='not_run',reason='not scheduled',receipts=[],protocols=[]) for s in REPORT_STAGES}
            stages['confirmatory']=dict(status='completed',reason=None,receipts=[read_json(raw/'run-result.json')],protocols=[file_reference(config['protocol_path'])])
            stages['inference']=dict(status='completed',reason=None,receipts=[read_json(raw/'inference.json')],protocols=[])
            stages['oracle']=dict(status='completed',reason=None,receipts=[read_json(raw/'oracle.json')],protocols=[])
            ref=build_trajectory_report_input(root/'input/report-input.json',stages=stages,
                protected_protocol=file_reference(config['protocol_path']),controls_reason='not scheduled',operation_references=[operation_ref])
            index,refs,_=load_trajectory_report_inputs([root/'input'])
            self.assertEqual(index['kind'],'trajectory_report_input_v2')
            self.assertEqual(index['operation_references'],[operation_ref])
            self.assertIn(dict(path=operation_ref['path'],sha256=operation_ref['sha256']),refs)
            from rilo.trajectory_report_inputs import EvidenceClosure
            cold=EvidenceClosure();cold.walk(operation_ref);expected=cold.result()
            with _ReportReadScope() as owner:
                closure=EvidenceClosure(_report_read=owner);closure.walk(operation_ref)
                self.assertEqual(closure.result(),expected);owner.barrier(expected)
            # Later cache operations and mutable pointers are outside the frozen graph.
            from rilo.trajectory_reporting import assemble_trajectory_report
            tables_before=assemble_trajectory_report([root/'input'])[0]
            _retain_oracle(config)
            (raw/'oracle-operation.json').write_text('not a frozen dependency')
            self.assertEqual(assemble_trajectory_report([root/'input'])[0],tables_before)
            # Rehashed duplicate operation and omitted scientific ownership reject.
            duplicate=copy.deepcopy(index);duplicate['operation_references']*=2
            (root/'input/report-input.json').write_bytes(canonical(duplicate))
            with self.assertRaises((IntegrityError,ValueError)):load_trajectory_report_inputs([root/'input'])
            # Rehash the wrapper after hiding the operation's scientific owner.
            index['stages']['oracle']=dict(status='not_run',reason='hidden',receipts=[],protocols=[],attempts=[])
            (root/'input/report-input.json').write_bytes(canonical(index))
            with self.assertRaises((IntegrityError,ValueError)):load_trajectory_report_inputs([root/'input'])

    def test_oracle_operation_implementation_identity_is_static_and_historical(self):
        from rilo.trajectory_protocol import _retain_oracle
        from rilo.trajectory_oracle_operations import read_oracle_operation
        from rilo.trajectory_report_read import _ReportReadScope
        from rilo.provenance import digest
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(Path(tmp),'confirmatory');config['stratum_ids']=[0]
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            run_trajectory_phase(config,protocol=protocol);_retain_oracle(config)
            raw=Path(config['artifact_root']);ref=read_json(raw/'oracle-operation.json')
            value=read_oracle_operation(ref)
            self.assertIn('implementation_source_manifest',value)
            implementation=value['implementation_source_manifest']
            project=Path(__file__).resolve().parents[1]
            expected=sorted(set(project.glob('src/rilo/**/*.py'))|set(project.glob('tests/**/*.py'))|{project/'bootstrap_smoke.py',project/'pyproject.toml'})
            self.assertEqual(implementation,{str(p.relative_to(project)):file_hash(p) for p in expected})
            self.assertEqual(value['implementation_source_tree_hash'],digest(implementation))
            self.assertEqual(value['source_tree_hash'],protocol['provenance']['source_tree_hash'])
            for mutation in ('digest','missing_checker','unsafe_path','bad_hash','past_implementation','padding','terminal_combined'):
                changed=copy.deepcopy(value);manifest=changed['implementation_source_manifest']
                if mutation=='digest':changed['implementation_source_tree_hash']='0'*64
                elif mutation=='missing_checker':manifest.pop('src/rilo/trajectory_oracle.py')
                elif mutation=='unsafe_path':manifest['../mutable-source.py']=manifest.pop('src/rilo/trajectory_oracle.py')
                elif mutation=='bad_hash':manifest['src/rilo/trajectory_oracle.py']=True
                elif mutation=='past_implementation':manifest['src/rilo/trajectory_oracle.py']='0'*64
                elif mutation=='terminal_combined':
                    manifest['tests/x.py']='0'*64
                    changed['implementation_source_tree_hash']=digest(manifest)
                    extra=65535-len(canonical(changed))
                    manifest['tests/'+('x'*(1+extra))+'.py']=manifest.pop('tests/x.py')
                if mutation!='digest':changed['implementation_source_tree_hash']=digest(manifest)
                path=raw/'trajectory_evidence'/('oracle-operation-'+digest(changed)+'.json');path.write_bytes(canonical(changed))
                if mutation=='padding':path.write_bytes(path.read_bytes()+b' '*65536)
                altered=dict(file_reference(path),kind='trajectory_oracle_operation_v2')
                with patch('rilo.trajectory_oracle_operations._implementation_source_manifest',side_effect=AssertionError('live source during historical read')):
                    if mutation=='past_implementation':
                        self.assertEqual(read_oracle_operation(altered),changed)
                        with _ReportReadScope() as owner:self.assertEqual(owner.oracle_operation(altered),changed)
                    else:
                        with self.subTest(mutation=mutation),self.assertRaises((IntegrityError,ValueError)):
                            read_oracle_operation(altered)
                        with self.subTest(mutation=mutation,mode='owned'),_ReportReadScope() as owner,self.assertRaises((IntegrityError,ValueError)):
                            owner.oracle_operation(altered)

    def test_explicit_legacy_oracle_keeps_600_second_failure(self):
        from rilo.execution_policy import policy_for_config
        from rilo.trajectory_protocol import _retain_oracle
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(Path(tmp),'confirmatory');config['stratum_ids']=[0]
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            run_trajectory_phase(config,protocol=protocol)
            with patch('rilo.trajectory_oracle.perf_counter_ns',side_effect=[0,601*10**9]):
                result=_retain_oracle(config,operation_policy=policy_for_config(config))
            self.assertFalse(result['passed'])
            self.assertFalse((Path(config['artifact_root'])/'oracle-operation.json').exists())
            numerical_pointer=Path(config['artifact_root'])/'oracle.json';original=numerical_pointer.read_bytes()
            cached=_retain_oracle(config)
            self.assertEqual(cached,result)
            self.assertFalse(cached['passed'])
            self.assertEqual(numerical_pointer.read_bytes(),original)
            from rilo.trajectory_oracle_operations import read_oracle_operation
            operation=read_oracle_operation(read_json(Path(config['artifact_root'])/'oracle-operation.json'))
            self.assertEqual(operation['mode'],'cached_receipt_readback')

    def test_operation_policy_and_mixed_versions_reject(self):
        from rilo.execution_policy import ExecutionPolicy, results_first_policy, policy_for_config
        reporting,root=self.index('strict-policy-input')
        for bad in ('results_first',{},dict(results_first_policy(),deadline_seconds=10**15),
                    ExecutionPolicy(1,'results_first_execution_v1',False,'invented')):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                reporting.build_trajectory_report([root],self.root/'bad-policy',operation_policy=bad)
        output=self.root/'mixed-operation'
        reporting.build_trajectory_report([root],output,operation_policy=policy_for_config(self.config))
        path=output/'report-operation.json';value=read_json(path)
        value['kind']='trajectory_report_operation_v2';path.write_bytes(canonical(value))
        with self.assertRaises((IntegrityError,ValueError)):reporting.audit_trajectory_report(output)

    def test_new_science_report_input_and_cost_labels_have_no_operation_allowance(self):
        from tests.test_results_first_execution import operational_fixture
        from rilo.trajectory_report_inputs import build_trajectory_report_input, REPORT_STAGES
        from rilo.trajectory_reporting import build_trajectory_report
        with tempfile.TemporaryDirectory() as tmp, operational_fixture(tmp) as (config,protocol):
            root=Path(tmp)
            stages={s:dict(status='not_run',reason='not scheduled',receipts=[],protocols=[]) for s in REPORT_STAGES}
            stages[config['stage']]=dict(status='incomplete',reason='not executed',receipts=[],protocols=[file_reference(config['protocol_path'])])
            build_trajectory_report_input(root/'input/report-input.json',stages=stages,controls_reason='not scheduled')
            self.assertEqual(read_json(root/'input/report-input.json')['kind'],'trajectory_report_input_v2')
            build_trajectory_report([root/'input'],root/'report')
            resources=read_json(root/'report/tables/scalars.json')['resources']
            self.assertNotIn('report_and_audit_allowance_seconds_each',resources)
            self.assertIn('independent',resources['report_and_audit_operation_policy'])

    def test_new_operation_receipt_is_required_and_strictly_bound(self):
        reporting,root=self.index('operation-input');output=self.root/'operation-report'
        reporting.build_trajectory_report([root],output)
        path=output/'report-operation.json';original=path.read_bytes()
        manifest_path=output/'manifest.json';manifest_original=manifest_path.read_bytes()
        manifest=read_json(manifest_path)
        self.assertIn('operation',manifest)
        for change in ('elapsed','policy','extra','version','missing','padding'):
            with self.subTest(change=change):
                operation=read_json(path)
                if change=='elapsed':operation['elapsed_ns']=-1
                elif change=='policy':operation['execution_policy']['wall_clock_termination']=True
                elif change=='extra':operation['deadline_seconds']=10**12
                elif change=='version':operation['kind']='trajectory_report_operation_v1'
                if change=='missing':path.unlink()
                elif change=='padding':path.write_bytes(original+b' '*65536)
                else:path.write_bytes(canonical(operation))
                altered=copy.deepcopy(manifest)
                manifest_path.write_bytes(canonical(altered))
                with self.assertRaises((IntegrityError,ValueError,OSError)):
                    reporting.audit_trajectory_report(output)
                path.write_bytes(original);manifest_path.write_bytes(manifest_original)

    def test_transitive_corruption_and_output_alias_reject_before_writes(self):
        reporting, root=self.index('closure-input')
        refs=read_json(root/'report-input.json')['references']
        for component in ('trajectory_tasks_arrays','trajectory_terminals_arrays','trajectory_curves_arrays','trajectory_evidence_arrays'):
            evidence=Path(next(r['path'] for r in refs if component in r['path']))
            old=evidence.read_bytes()
            try:
                evidence.write_bytes(b'corrupt')
                output=self.root/('bad-'+component)
                with self.assertRaises((IntegrityError,ValueError,OSError)):
                    reporting.build_trajectory_report([root],output)
                self.assertFalse(output.exists())
            finally:evidence.write_bytes(old)
        evidence=Path(next(r['path'] for r in refs if 'trajectory_tasks_arrays' in r['path']))
        for hard in (False,True):
            output=self.root/('alias-'+str(hard));(output/'figures').mkdir(parents=True)
            alias=output/'figures/risk_budget.png'
            if hard:os.link(evidence,alias)
            else:alias.symlink_to(evidence)
            old=evidence.read_bytes()
            with self.assertRaises((IntegrityError,ValueError)):
                reporting.build_trajectory_report([root],output)
            self.assertEqual(evidence.read_bytes(),old)
            self.assertFalse((output/'tables').exists())

    def test_self_consistent_figure_forgery_and_unknown_kind_reject(self):
        reporting, root=self.index('tamper-input')
        output=self.root/'tampered'
        reporting.build_trajectory_report([root],output)
        figure=output/'figures/risk_budget.png';figure.write_bytes(b'not the scalar-derived plot')
        manifest=read_json(output/'manifest.json');manifest['outputs']['figures/risk_budget.png']=file_hash(figure)
        (output/'manifest.json').write_bytes(canonical(manifest))
        with self.assertRaises(IntegrityError):reporting.audit_trajectory_report(output)
        from rilo.reporting import build_report
        unknown=self.root/'unknown';unknown.mkdir();(unknown/'report-input.json').write_bytes(canonical({'kind':'unknown'}))
        with self.assertRaises(ValueError):build_report([unknown],self.root/'unknown-out')
        legacy=self.root/'legacy-kind';legacy.mkdir();(legacy/'report-input.json').write_bytes(canonical({'schema_version':1,'references':[]}))
        with self.assertRaises(ValueError):build_report([root,legacy],self.root/'mixed-out')


class AdditionalTrajectoryReportTests(unittest.TestCase):
    def entries(self):
        from rilo.trajectory_report_inputs import REPORT_STAGES
        return {s:dict(status='not_run',reason='fixture stage not scheduled',receipts=[],protocols=[]) for s in REPORT_STAGES}

    def test_all_method_frontier_controls_censoring_and_geometry(self):
        from rilo.trajectory_protocol import authorize_trajectory_protocol
        from rilo.trajectory_oracle import collect_eta_controls
        from rilo.trajectory_report_inputs import build_trajectory_report_input
        from rilo.trajectory_reporting import build_trajectory_report,audit_trajectory_report
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);config=fixture_config(root/'frontier','frontier');config['stratum_ids']=[3]
            protocol=authorize_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            run_trajectory_phase(config,protocol=protocol)
            control_config=fixture_config(root/'controls');control_path=root/'controls'/'eta.json'
            collect_eta_controls(control_config,control_path)
            control=read_json(control_path);entries=self.entries()
            entries['frontier']=dict(status='completed',reason=None,receipts=[read_json(Path(config['artifact_root'])/'run-result.json')],protocols=[file_reference(config['protocol_path'])])
            entries['eta_controls']=dict(status='completed',reason=None,receipts=[control],protocols=[])
            with self.assertRaisesRegex((IntegrityError,ValueError),'controls'):
                build_trajectory_report_input(root/'omitted/report-input.json',stages=entries,controls_reason='not provided')
            build_trajectory_report_input(root/'input/report-input.json',stages=entries,controls=[control])
            manifest=build_trajectory_report([root/'input'],root/'report')
            table=read_json(root/'report/tables/scalars.json');run=table['runs'][0]
            self.assertEqual(run['role'],'descriptive');self.assertEqual(run['planned_n'],2)
            self.assertEqual(len(run['rows']),36)
            self.assertTrue(all(m['status']=='observed' and m['settings'] and m['cost'] for m in table['methods']))
            direct=[r for r in run['rows'] if r['kind']=='direct']
            self.assertEqual(len(direct),4)
            self.assertTrue(all('rank' in r['terminal']['solver_metadata'] for r in direct))
            pairs=[r for r in run['rows'] if r['kind']=='pair']
            self.assertTrue(all('geometry_stress' in r['summary']['geometry'] for r in pairs))
            self.assertTrue(any(t['right_censored'] for r in pairs for a in r['summary']['arms'].values() for t in a['time_to_target']['risk']))
            self.assertEqual(len(table['eta_controls'][0]['controls']),286)
            self.assertTrue(any('eta-attempt.json' in r['path'] for r in manifest['references']))
            self.assertTrue(audit_trajectory_report(root/'report')['passed'])

    def test_failed_primary_keeps_full_suite_denominator(self):
        import numpy as np
        from rilo.trajectory_report_inputs import build_trajectory_report_input
        from rilo.trajectory_reporting import build_trajectory_report
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);config=fixture_config(root/'primary','confirmatory');config['stratum_ids']=[3]
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            def zero_fields(circuit,snap,method):return [np.zeros_like(a) for a in circuit.factors],{}
            with patch('rilo.trajectory_steps.field_directions',side_effect=zero_fields):run_trajectory_phase(config,protocol=protocol)
            entries=self.entries();artifact=Path(config['artifact_root'])
            entries['confirmatory']=dict(status='completed',reason=None,receipts=[read_json(artifact/'run-result.json')],protocols=[file_reference(config['protocol_path'])])
            entries['inference']=dict(status='completed',reason=None,receipts=[read_json(artifact/'inference.json')],protocols=[])
            build_trajectory_report_input(root/'input/report-input.json',stages=entries,protected_protocol=file_reference(config['protocol_path']),controls_reason='not scheduled')
            build_trajectory_report([root/'input'],root/'report')
            table=read_json(root/'report/tables/scalars.json')
            self.assertEqual(table['primary']['planned_n'],2)
            self.assertEqual(table['runs'][0]['values']['primary'],[None,None])
            self.assertEqual(len(table['failures']),4)
            self.assertEqual(table['primary']['inference']['claim_status'],'missing_or_failed_primary_rows')
            self.assertFalse(table['primary']['claim_eligible'])

    def test_missing_stage_provenance_and_hidden_protected_execution_reject(self):
        from rilo.trajectory_report_inputs import build_trajectory_report_input
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);config=fixture_config(root/'primary','confirmatory');config['stratum_ids']=[3]
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            run_trajectory_phase(config,protocol=protocol);entries=self.entries()
            entries['confirmatory']=dict(status='completed',reason=None,receipts=[read_json(Path(config['artifact_root'])/'run-result.json')],protocols=[])
            with self.assertRaisesRegex((IntegrityError,ValueError),'protocol|provenance'):
                build_trajectory_report_input(root/'missing/report-input.json',stages=entries,controls_reason='absent')
            entries['inference']=dict(status='completed',reason=None,receipts=[read_json(Path(config['artifact_root'])/'inference.json')],protocols=[])
            entries['confirmatory']=self.entries()['confirmatory']
            with self.assertRaisesRegex((IntegrityError,ValueError),'stage|execution'):
                build_trajectory_report_input(root/'hidden/report-input.json',stages=entries,protected_protocol=file_reference(config['protocol_path']),controls_reason='absent')
            entries['confirmatory']=dict(status='completed',reason=None,receipts=[read_json(Path(config['artifact_root'])/'run-result.json')],protocols=[file_reference(config['protocol_path'])])
            with self.assertRaisesRegex((IntegrityError,ValueError),'protected|snapshot'):
                build_trajectory_report_input(root/'orphan/report-input.json',stages=entries,controls_reason='absent')

    def test_selfcontained_legacy_regeneration(self):
        from tests.test_reporting import report_fixture
        from rilo.reporting import build_report,audit_artifacts
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);report_fixture(root)
            inputs=read_json(root/'report-input.json')
            for ref in inputs['references']:
                if ref['kind'] in ('source_ledger','theory'):
                    destination=root/(ref['kind']+'.txt')
                    destination.write_text('{"limitations":"Self-contained legacy conformance fixture, no scientific novelty claim."}\n' if ref['kind']=='source_ledger' else 'Self-contained mathematical conformance fixture.\n')
                    ref.update(path=str(destination.resolve()),sha256=file_hash(destination))
            (root/'report-input.json').write_bytes(canonical(inputs))
            first=build_report([root],root/'a');second=build_report([root],root/'b')
            self.assertEqual(first['outputs'],second['outputs'])
            self.assertTrue(audit_artifacts(root/'a')['passed'])
            self.assertTrue(all(Path(r['path']).is_relative_to(root.resolve()) for r in first['references']))

    def test_frozen_nullable_child_completions_and_attempt_costs(self):
        from rilo.trajectory_evidence import begin_producer_attempt
        from rilo.provenance import digest
        from rilo.trajectory_report_inputs import build_trajectory_report_input
        from rilo.trajectory_reporting import assemble_trajectory_report
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c=fixture_config(root/'primary','confirmatory');c['stratum_ids']=[3]
            p=freeze_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
            run_trajectory_phase(c,protocol=p);artifact=Path(c['artifact_root'])
            links=artifact/'replications';links.mkdir()
            child=copy.deepcopy(c);child.update(replication_id=1,artifact_root=str(root/'child'),protocol_path=str(links/'protocol-1.json'))
            child['replication']=dict(is_replication=True,parent_run_id=11,parent_replication_id=0,parent_configuration_hash=digest(c))
            cp=freeze_trajectory_protocol(prepare_trajectory_protocol(child,parent=file_reference(c['protocol_path'])),Path(child['protocol_path']))
            (links/'link-1.json').write_bytes(canonical(dict(schema_version=1,replication_id=1,protocol=file_reference(child['protocol_path']))))
            begin_producer_attempt(c,artifact/'oracle.json','trajectory_oracle_v1')
            begin_producer_attempt(child,Path(child['artifact_root'])/'oracle.json','trajectory_oracle_v1')
            entries=self.entries()
            entries['confirmatory']=dict(status='completed',reason=None,receipts=[read_json(artifact/'run-result.json')],protocols=[file_reference(c['protocol_path'])])
            entries['inference']=dict(status='completed',reason=None,receipts=[read_json(artifact/'inference.json')],protocols=[])
            entries['replication']=dict(status='incomplete',reason='linked child not completed at snapshot',receipts=[],protocols=[file_reference(child['protocol_path'])])
            entries['oracle']=dict(status='incomplete',reason='interrupted attempts; unknown cost',receipts=[],protocols=[])
            build_trajectory_report_input(root/'input/report-input.json',stages=entries,protected_protocol=file_reference(c['protocol_path']),controls_reason='not scheduled')
            before,refs,_=assemble_trajectory_report([root/'input'])
            snapshot=before['primary']['qualification_snapshot']
            self.assertIsNone(snapshot['parent_oracle']);self.assertIsNone(snapshot['children'][0]['inference'])
            self.assertEqual(len(snapshot['attempt_evidence']),2)
            self.assertFalse(before['resources']['accounting_complete'])
            self.assertEqual(len(before['primary']['replication']['outcomes']),2)
            run_trajectory_phase(child,protocol=cp)
            # Complete the child later; an old report must preserve its null completion.
            with patch('rilo.provenance.discover',side_effect=AssertionError('live discovery')),patch('rilo.analysis.bootstrap_interval',side_effect=AssertionError('draw')):
                after,after_refs,_=assemble_trajectory_report([root/'input'])
            self.assertEqual(before,after);self.assertEqual(refs,after_refs)
            entries['inference']['receipts'].append(read_json(Path(child['artifact_root'])/'inference.json'))
            with self.assertRaisesRegex((IntegrityError,ValueError),'execution'):
                build_trajectory_report_input(root/'missing-child-cost/report-input.json',stages=entries,protected_protocol=file_reference(c['protocol_path']),controls_reason='not scheduled')
            entries['replication'].update(status='completed',reason=None,receipts=[read_json(Path(child['artifact_root'])/'run-result.json')])
            build_trajectory_report_input(root/'new-input/report-input.json',stages=entries,protected_protocol=file_reference(c['protocol_path']),controls_reason='not scheduled')
            current,_,_=assemble_trajectory_report([root/'new-input'])
            self.assertIsNotNone(current['primary']['qualification_snapshot']['children'][0]['inference'])
            self.assertEqual(len([r for r in current['resources']['receipts'] if r['kind']=='trajectory_stage_v1']),2)

    def test_interrupted_control_attempt_is_retained_without_completed_receipt(self):
        from rilo.trajectory_evidence import begin_producer_attempt
        from rilo.trajectory_protocol import authorize_trajectory_protocol
        from rilo.trajectory_report_inputs import build_trajectory_report_input
        from rilo.trajectory_reporting import assemble_trajectory_report
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c=fixture_config(root/'controls')
            authorize_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
            attempt=begin_producer_attempt(c,Path(c['artifact_root'])/'eta.json','trajectory_eta_controls_v1')
            entries=self.entries();entries['eta_controls']=dict(status='incomplete',reason='interrupted producer',receipts=[],protocols=[file_reference(c['protocol_path'])],attempts=[attempt])
            build_trajectory_report_input(root/'input/report-input.json',stages=entries,controls_reason='interrupted producer')
            table,refs,_=assemble_trajectory_report([root/'input'])
            self.assertIn(attempt,refs)
            self.assertFalse(table['resources']['accounting_complete'])
            self.assertEqual(table['resources']['scientific_elapsed_ns'],0)
            self.assertEqual(len(table['resources']['unresolved_attempts']),1)

    def test_positive_and_nonpositive_numerical_fixtures_cannot_publish_claims(self):
        from rilo.trajectory_report_inputs import build_trajectory_report_input
        from rilo.trajectory_reporting import assemble_trajectory_report
        # Literal fixture rates exercise opposite interval decisions; they are not
        # production choices or a report-time search. Both use exactly two suites.
        for rate,want in ((.0002,'nonpositive'),(.0003,'positive_pending_replication')):
            with self.subTest(rate=rate),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);c=fixture_config(root/'primary','confirmatory');c['stratum_ids']=[0]
                for method in c['method_configs']:method['rate']=rate if method['method_id']=='right_raw' else .000001
                p=freeze_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
                run_trajectory_phase(c,protocol=p);artifact=Path(c['artifact_root']);entries=self.entries()
                entries['confirmatory']=dict(status='completed',reason=None,receipts=[read_json(artifact/'run-result.json')],protocols=[file_reference(c['protocol_path'])])
                entries['inference']=dict(status='completed',reason=None,receipts=[read_json(artifact/'inference.json')],protocols=[])
                build_trajectory_report_input(root/'input/report-input.json',stages=entries,protected_protocol=file_reference(c['protocol_path']),controls_reason='not scheduled')
                table,_,_=assemble_trajectory_report([root/'input'])
                self.assertEqual(table['primary']['inference']['claim_status'],want)
                self.assertFalse(table['primary']['claim_eligible'])
                self.assertEqual(table['primary']['publication_status'],'fixture_nonclaimable')

    def test_later_suite_completion_does_not_fill_frozen_missing_suite(self):
        from rilo.artifacts import SuiteStore
        from rilo.trajectories import execute_trajectory_suite
        from rilo.trajectory_protocol import _stage_receipt
        from rilo.trajectory_evidence import finalized_suites,finalize_stage_receipt
        from rilo.trajectory_report_inputs import build_trajectory_report_input
        from rilo.trajectory_reporting import assemble_trajectory_report
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c=fixture_config(root/'primary','confirmatory');c['stratum_ids']=[3]
            p=freeze_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
            artifact=Path(c['artifact_root'])
            with SuiteStore(artifact,p['provenance'],row_schema='trajectory_v1') as store:
                execute_trajectory_suite(c,21,store)
            value=_stage_receipt(c,p['provenance'],finalized_suites(c,p['provenance']))
            finalize_stage_receipt(artifact,'trajectory_stage_v1',value,artifact/'run-result.json',config=c)
            entries=self.entries();entries['confirmatory']=dict(status='incomplete',reason='second suite not completed at snapshot',receipts=[read_json(artifact/'run-result.json')],protocols=[file_reference(c['protocol_path'])])
            build_trajectory_report_input(root/'input/report-input.json',stages=entries,controls_reason='not scheduled')
            before,refs,_=assemble_trajectory_report([root/'input'])
            self.assertEqual(before['runs'][0]['missing_suite_ids'],[22])
            with SuiteStore(artifact,p['provenance'],row_schema='trajectory_v1') as store:
                execute_trajectory_suite(c,22,store)
            after,after_refs,_=assemble_trajectory_report([root/'input'])
            self.assertEqual(before,after);self.assertEqual(refs,after_refs)

    def test_prior_stages_cannot_be_hidden_by_not_run_labels(self):
        from rilo.trajectory_protocol import authorize_trajectory_protocol
        from rilo.trajectory_report_inputs import build_trajectory_report_input
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c=fixture_config(root/'primary','confirmatory');c['stratum_ids']=[3]
            p=freeze_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
            run_trajectory_phase(c,protocol=p)
            f=fixture_config(root/'frontier','frontier')
            authorize_trajectory_protocol(prepare_trajectory_protocol(f,prior_stages=[read_json(Path(c['artifact_root'])/'run-result.json')]),Path(f['protocol_path']))
            entries=self.entries();entries['frontier']=dict(status='incomplete',reason='authorized but not executed',receipts=[],protocols=[file_reference(f['protocol_path'])])
            with self.assertRaisesRegex((IntegrityError,ValueError),'stage'):
                build_trajectory_report_input(root/'input/report-input.json',stages=entries,controls_reason='not scheduled')

    def test_reporting_and_audit_allowances_are_enforced_separately(self):
        from rilo.trajectory_report_inputs import build_trajectory_report_input
        from rilo.trajectory_reporting import build_trajectory_report,audit_trajectory_report
        from rilo.runner import GateError
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            build_trajectory_report_input(root/'input/report-input.json',stages=self.entries(),controls_reason='not scheduled')
            from rilo.execution_policy import policy_for_config
            legacy=policy_for_config(dict(schema_version=1))
            with patch('rilo.trajectory_reporting.perf_counter_ns',side_effect=[0,601*10**9]):
                with self.assertRaises(GateError):build_trajectory_report([root/'input'],root/'overrun',operation_policy=legacy)
            operation=read_json(root/'overrun/report-operation.json')
            self.assertFalse(operation['within_allowance'])
            build_trajectory_report([root/'input'],root/'ok')
            with patch('rilo.trajectory_reporting.perf_counter_ns',side_effect=[0,601*10**9]):
                audited=audit_trajectory_report(root/'ok',operation_policy=legacy)
            self.assertFalse(audited['passed'])
            self.assertFalse(audited['operation_receipt']['within_allowance'])
            import contextlib,io
            from rilo.__main__ import main
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(['report','--artifact-root',str(root/'input'),'--output',str(root/'cli')]),0)
                self.assertEqual(main(['audit-artifacts','--report',str(root/'cli')]),0)
                with patch('rilo.trajectory_reporting.perf_counter_ns',side_effect=[0,601*10**9]):
                    self.assertEqual(main(['audit-artifacts','--report',str(root/'cli')]),0)

    def test_evaluator_failure_keeps_null_risk_and_observed_curve(self):
        from rilo.trajectory_report_inputs import build_trajectory_report_input
        from rilo.trajectory_reporting import assemble_trajectory_report
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c=fixture_config(root/'primary','confirmatory');c['stratum_ids']=[3]
            p=freeze_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
            with patch('rilo.trajectories.population_excess_risk',side_effect=FloatingPointError('fixture evaluator overflow')):
                run_trajectory_phase(c,protocol=p)
            artifact=Path(c['artifact_root']);entries=self.entries()
            entries['confirmatory']=dict(status='completed',reason=None,receipts=[read_json(artifact/'run-result.json')],protocols=[file_reference(c['protocol_path'])])
            entries['inference']=dict(status='completed',reason=None,receipts=[read_json(artifact/'inference.json')],protocols=[])
            build_trajectory_report_input(root/'input/report-input.json',stages=entries,protected_protocol=file_reference(c['protocol_path']),controls_reason='not scheduled')
            table,_,_=assemble_trajectory_report([root/'input'])
            self.assertEqual(table['runs'][0]['values']['primary'],[None,None])
            self.assertTrue(table['runs'][0]['curves'])
            self.assertTrue(all(r['excess_risk'] is None for r in table['runs'][0]['curves']))
            self.assertEqual(len(table['failures']),4)

    def test_standalone_controls_protect_validated_receipt_root_and_evidence(self):
        from rilo.trajectory_oracle import collect_eta_controls
        from rilo.trajectory_report_inputs import (build_trajectory_report_input,
            load_trajectory_report_inputs,EvidenceClosure)
        from rilo.trajectory_reporting import build_trajectory_report
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);controls_root=root/'standalone-controls'
            config=fixture_config(root/'config');pointer=controls_root/'eta.json'
            collect_eta_controls(config,pointer)
            ref=read_json(pointer);entries=self.entries()
            entries['eta_controls']=dict(status='completed',reason=None,receipts=[ref],protocols=[])
            build_trajectory_report_input(root/'input/report-input.json',stages=entries,controls=[ref])
            _,refs,roots=load_trajectory_report_inputs([root/'input'])
            nested=controls_root/'nested-report'
            with self.assertRaisesRegex((IntegrityError,ValueError),'canonical evidence roots'):
                build_trajectory_report([root/'input'],nested)
            self.assertFalse(nested.exists())
            owner_output=Path(config['artifact_root'])/'nested-report'
            with self.assertRaisesRegex((IntegrityError,ValueError),'canonical evidence roots'):
                build_trajectory_report([root/'input'],owner_output)
            self.assertFalse(owner_output.exists())
            self.assertEqual(roots,sorted([str(controls_root.resolve()),str(Path(config['artifact_root']).resolve())]))
            # An arbitrary dictionary cannot broaden the boundary to the project parent.
            closure=EvidenceClosure()
            closure.walk(dict(kind='trajectory_eta_controls_v1',artifact_root=str(root)))
            self.assertEqual(closure.roots,set())
            with self.assertRaises(IntegrityError):closure.walk(dict(ref,sha256='f'*64))
            self.assertEqual(closure.roots,set())
            # Whole-root protection supplements the consumed-file inode/path checks.
            evidence=Path(next(r['path'] for r in refs if Path(r['path']).parent.name=='trajectory_evidence'))
            original=evidence.read_bytes()
            for hard in (False,True):
                output=root/('alias-'+str(hard));(output/'figures').mkdir(parents=True)
                target=output/'figures/risk_budget.png'
                if hard:os.link(evidence,target)
                else:target.symlink_to(evidence)
                with self.assertRaises((IntegrityError,ValueError)):
                    build_trajectory_report([root/'input'],output)
                self.assertFalse((output/'tables').exists())
                self.assertEqual(evidence.read_bytes(),original)
