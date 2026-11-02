"""Audit complete negative fixtures and reject evidence or claim fabrication."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rilo import reporting
from rilo import runner
from rilo.artifacts import IntegrityError
from rilo.configuration import read_json
from rilo.provenance import canonical, file_hash
from tests.test_confirmation import two_suite_protocol
from tests.test_runner import fake_profiles

ROOT=Path(__file__).resolve().parents[1]


class FigurePresentationTests(unittest.TestCase):
    def test_condition_axes_use_observed_conditions_without_clipping_intervals(self):
        from rilo.report_figures import export_figures
        from rilo.study import _deterministic_tables
        import os
        os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'rilo-matplotlib-cache'))
        import matplotlib
        matplotlib.use('Agg')
        from matplotlib.figure import Figure
        rows=[]
        for family in ('dense','symmetric','skew','trace','nilpotent_rank_one'):
            for method in ('gd_raw','right_raw'):
                for regime in ('independent_factors','independent_product_split'):
                    for condition in (1.0000000000000002,10.):
                        rows.append(dict(method_id=method,stratum=dict(gradient_family=family,regime=regime),
                            factor_condition_mean=condition,product_condition_mean=2*condition,
                            residual=dict(mean=.5,lower=-4.,upper=5.)))
        table=dict(deterministic=_deterministic_tables(),runs=[dict(role='fixture',phase='frontier',
                   per_stratum=rows,tradeoff=[])])
        captured={}
        def inspect(fig,path,**kwargs):
            if Path(path).stem!='condition':return
            captured['limits']=[(ax.get_xlim(),ax.get_ylim()) for ax in fig.axes]
            captured['intervals']=[segment[:,1].tolist() for ax in fig.axes for collection in ax.collections
                                   if hasattr(collection,'get_segments') for segment in collection.get_segments()]
            legends=list(fig.legends)+[ax.get_legend() for ax in fig.axes if ax.get_legend() is not None]
            captured['legend']=[(text.get_text(),text.get_fontsize()) for legend in legends for text in legend.get_texts()]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/'scalars.json';path.write_bytes(canonical(table));before=path.read_bytes()
            with patch.object(Figure,'savefig',new=inspect):export_figures(path,root)
            self.assertEqual(path.read_bytes(),before)
        self.assertEqual(len(captured['limits']),10)
        for (lo,hi),(bottom,top) in captured['limits']:
            self.assertGreater(lo,.5)
            self.assertLess(hi,30.)
            self.assertLessEqual(bottom,-4.)
            self.assertGreaterEqual(top,5.)
        self.assertTrue(captured['intervals'])
        self.assertTrue(all(segment==[-4.,5.] for segment in captured['intervals']))
        labels=[label for label,size in captured['legend']]
        self.assertEqual(labels.count('fixture:gd_raw'),1)
        self.assertEqual(labels.count('fixture:right_raw'),1)
        self.assertTrue(all(size>=8 for label,size in captured['legend']))


def report_fixture(root, **kwargs):
    protocol=two_suite_protocol(root, **kwargs)
    with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):
        runner.run_confirmation(protocol['config'],protocol)
    config=root/'config.json';config.write_bytes(canonical(protocol['config']))
    from rilo.study import record_diagnostics
    diagnostics=root/'diagnostics.json';record_diagnostics(protocol['config'],diagnostics)
    refs=[]
    for role,kind,path in [('confirmation','run',config),('protocol','protocol',root/'two.json'),
                            ('diagnostics','diagnostics',diagnostics),
                            ('sources','source_ledger',ROOT/'protocol/source_ledger.jsonl'),
                            ('theory','theory',ROOT/'protocol/theory.md')]:
        refs.append(dict(role=role,kind=kind,path=str(path.resolve()),sha256=file_hash(path)))
    (root/'report-input.json').write_bytes(canonical(dict(schema_version=1,references=refs)))
    return protocol


class PublicationQualificationTests(unittest.TestCase):
    def test_mixed_replication_outcomes_withhold_parent_improvement_in_either_order(self):
        for limitation in ('inference_sensitive','no_superiority','missing_or_failed_primary_rows',
                           'independent_oracle_failed','mc_precision_unresolved'):
            for reverse in (False,True):
                with self.subTest(limitation=limitation,reverse=reverse):
                    parent=dict(claim_status='robust_superiority',production_claim_eligible=True,
                                freeze_hash='parent',replication=None)
                    positive=dict(parent,freeze_hash='positive',replication=dict(parent_freeze_hash='parent'))
                    limited=dict(positive,freeze_hash='limited',claim_status=limitation)
                    runs=[parent,positive,limited]
                    if reverse:runs.reverse()
                    before=copy.deepcopy(runs)
                    reporting.qualify_publication(runs)
                    self.assertEqual(parent['publication_status'],'replication_required_or_sensitive')
                    self.assertEqual(positive['publication_status'],'robust_superiority')
                    self.assertEqual(limited['publication_status'],limitation)
                    self.assertEqual([{k:v for k,v in run.items() if k!='publication_status'} for run in runs],before)

    def test_only_eligible_linked_children_qualify_parent_publication(self):
        cases=(
            ('all_positive',[(True,'parent','robust_superiority'),(True,'parent','robust_superiority')],
             'replicated_population_specific_improvement'),
            ('no_children',[],'replication_required_or_sensitive'),
            ('no_eligible_child',[(False,'parent','robust_superiority')],'replication_required_or_sensitive'),
            ('unrelated_positive',[(True,'other','robust_superiority')],'replication_required_or_sensitive'),
            ('unrelated_limitation',[(True,'parent','robust_superiority'),(True,'other','no_superiority')],
             'replicated_population_specific_improvement'),
            ('ineligible_limitation',[(True,'parent','robust_superiority'),(False,'parent','inference_sensitive')],
             'replicated_population_specific_improvement'),
        )
        for name,children,expected in cases:
            for reverse in (False,True):
                with self.subTest(case=name,reverse=reverse):
                    parent=dict(claim_status='robust_superiority',production_claim_eligible=True,
                                freeze_hash='parent',replication=None)
                    runs=[parent]+[dict(parent,production_claim_eligible=eligible,claim_status=status,
                        freeze_hash=f'child-{i}',replication=dict(parent_freeze_hash=link))
                        for i,(eligible,link,status) in enumerate(children)]
                    if reverse:runs.reverse()
                    reporting.qualify_publication(runs)
                    self.assertEqual(parent['publication_status'],expected)


class ReportingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory();cls.root=Path(cls.temporary.name)
        cls.protocol=report_fixture(cls.root)

    @classmethod
    def tearDownClass(cls):cls.temporary.cleanup()

    def test_report_preserves_adverse_split_and_interval_labels(self):
        output=self.root/'report'
        manifest=reporting.build_report([self.root],output)
        findings=(output/'findings.md').read_text()
        self.assertIn('1.5',findings);self.assertIn('paired_student_t',findings)
        tables=read_json(output/'tables/scalars.json')
        self.assertEqual(tables['claims']['M4']['symmetric_residual_coefficient'],1.5)
        intervals=tables['runs'][0]['inference']
        self.assertEqual(intervals['primary_interval']['interval_type'],'paired_student_t')
        self.assertEqual(intervals['bootstrap_interval']['interval_type'],'percentile_bootstrap')
        self.assertFalse(tables['runs'][0]['production_claim_eligible'])
        self.assertEqual(tables['runs'][0]['claim_status'],'no_superiority')
        self.assertGreater(intervals['primary_interval']['mean'],0.)
        self.assertIn('comparator',tables['runs'][0]['selection'])
        self.assertIn('q_history',tables['runs'][0]['selection'])
        self.assertIn('failures',tables['runs'][0])
        self.assertEqual(tables['stages']['trajectories']['status'],'conditional_unexecuted')
        self.assertEqual(len(manifest['figures']),4)
        self.assertTrue(reporting.audit_artifacts(output/'findings.md')['passed'])
        regenerated=self.root/'regenerated';reporting.build_report([self.root],regenerated)
        self.assertEqual((output/'tables/scalars.json').read_bytes(),(regenerated/'tables/scalars.json').read_bytes())

    def test_field_results_first_operations_preserve_scalar_and_figure_bytes(self):
        from rilo.execution_policy import policy_for_config
        old=reporting.build_report([self.root],self.root/'legacy-operation',operation_policy=policy_for_config(dict(schema_version=1)))
        with patch('rilo.reporting.perf_counter_ns',side_effect=[0,701*10**9]):
            new=reporting.build_report([self.root],self.root/'new-operation')
        self.assertEqual(old['outputs'],new['outputs'])
        self.assertEqual(new['kind'],'field_report_manifest_v2')
        with patch('rilo.reporting.perf_counter_ns',side_effect=[0,702*10**9]):
            audit=reporting.audit_artifacts(self.root/'new-operation')
        self.assertTrue(audit['passed'])
        self.assertEqual(audit['operation_receipt']['elapsed_ns'],702*10**9)
        self.assertEqual(audit['operation_receipt']['kind'],'field_audit_operation_v2')

    def test_historical_report_never_attaches_live_environment_or_resamples(self):
        with patch('rilo.provenance.build_provenance',side_effect=AssertionError('live discovery')), \
             patch('rilo.analysis.bootstrap_interval',side_effect=AssertionError('resampled')):
            reporting.build_report([self.root],self.root/'historical')
        self.assertTrue(reporting.audit_artifacts(self.root/'historical/findings.md')['passed'])

    def test_audit_rejects_changed_or_missing_reference_and_placeholder_hash(self):
        output=self.root/'integrity';reporting.build_report([self.root],output)
        manifest_path=output/'manifest.json';original=manifest_path.read_bytes()
        manifest=read_json(manifest_path)
        for change in ('missing','corrupt','placeholder'):
            altered=copy.deepcopy(manifest)
            if change=='missing':altered['references'][0]['path']=str(self.root/'absent.json')
            elif change=='corrupt':altered['references'][0]['sha256']='f'*64
            else:altered['references'][0]['sha256']='TODO'
            manifest_path.write_bytes(canonical(altered))
            with self.subTest(change=change),self.assertRaises((IntegrityError,ValueError,OSError)):
                reporting.audit_artifacts(output/'findings.md')
        manifest_path.write_bytes(original)

    def test_audit_rejects_self_consistent_false_stage_and_nonfinite_json(self):
        output=self.root/'false-stage';reporting.build_report([self.root],output)
        path=output/'tables/scalars.json';tables=read_json(path)
        tables['stages']['trajectories']['status']='executed'
        path.write_bytes(canonical(tables));manifest=read_json(output/'manifest.json')
        manifest['outputs']['tables/scalars.json']=file_hash(path)
        (output/'manifest.json').write_bytes(canonical(manifest))
        with self.assertRaises((IntegrityError,ValueError)):reporting.audit_artifacts(output/'findings.md')
        path.write_text('{"bad":NaN}')
        with self.assertRaises((IntegrityError,ValueError)):reporting.audit_artifacts(output/'findings.md')

    def test_absent_source_limitation_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source.jsonl'
            source.write_text(json.dumps(dict(schema_version=1,source_id='invented',limitations=''))+'\n')
            refs=read_json(self.root/'report-input.json')
            item=next(r for r in refs['references'] if r['kind']=='source_ledger')
            item.update(path=str(source),sha256=file_hash(source))
            (root/'report-input.json').write_bytes(canonical(refs))
            with self.assertRaises((ValueError,IntegrityError)):reporting.build_report([root],root/'out')

    def test_dependency_discovery_covers_plotting_runtime(self):
        from rilo.environment import discover
        record=discover(self.root/'discovery.json')
        self.assertEqual(record['dependencies']['matplotlib'],'3.10.7')
        self.assertIn('contourpy',record['dependencies'])

    def test_cycle_logs_preserve_underflow_and_exact_curves_have_no_intervals(self):
        reporting.build_report([self.root],self.root/'cycles')
        tables=read_json(self.root/'cycles/tables/scalars.json')
        rows=tables['deterministic']['cycles']
        self.assertTrue(any(r['underflow'] and r['analytic_log10'] < -324 for r in rows))
        self.assertTrue(all('confidence' not in r for r in tables['deterministic']['shear']))
        row=next(r for r in rows if r['n']==10 and r['epsilon']==.1)
        self.assertAlmostEqual(row['analytic_log10'],-18.)

    def test_cli_reports_from_explicit_roots_and_audits(self):
        from contextlib import redirect_stdout,redirect_stderr
        import io
        from rilo.__main__ import main
        output=self.root/'cli'
        with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            self.assertEqual(main(['report','--artifact-root',str(self.root),'--output',str(output)]),0)
            self.assertEqual(main(['audit-artifacts','--report',str(output/'findings.md')]),0)

    def test_audit_rejects_self_consistent_figure_replacement(self):
        output=self.root/'false-figure';reporting.build_report([self.root],output)
        path=output/'figures/shear.png';path.write_bytes(b'not the plotted evidence')
        manifest=read_json(output/'manifest.json');manifest['outputs']['figures/shear.png']=file_hash(path)
        (output/'manifest.json').write_bytes(canonical(manifest))
        with self.assertRaises((IntegrityError,ValueError)):reporting.audit_artifacts(output/'findings.md')

    def test_no_candidate_and_resource_limited_runs_cannot_be_superiority(self):
        for kwargs,expected in ((dict(distinct=False),'no_distinct_candidate'),(dict(limited=True),'resource_limited')):
            with self.subTest(expected=expected),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);report_fixture(root,**kwargs)
                reporting.build_report([root],root/'report')
                run=read_json(root/'report/tables/scalars.json')['runs'][0]
                self.assertEqual(run['claim_status'],expected)
                self.assertEqual(run['inference'],dict(primary_interval=None,bootstrap_interval=None))
                self.assertTrue(reporting.audit_artifacts(root/'report/findings.md')['passed'])

    def test_shared_setup_is_counted_once_and_missing_admission_limits_claim(self):
        from rilo.artifacts import SuiteStore,SuiteKey
        output=self.root/'cost';reporting.build_report([self.root],output)
        run=read_json(output/'tables/scalars.json')['runs'][0]
        self.assertEqual(run['shared_setup_cases'],4)
        config=self.protocol['config'];raw=0
        with SuiteStore(Path(config['artifact_root']),self.protocol['provenance']) as store:
            for suite in config['suite_ids']:
                rows=store.load_suite(SuiteKey(config['run_id'],config['replication_id'],'confirmatory',suite))
                raw+=next(r for r in rows if r['stratum_id']==0)['timing']['setup_ns']
                raw+=next(r for r in rows if r['stratum_id']==44)['timing']['setup_ns']
        self.assertEqual(run['shared_setup_total_ns'],raw)
        self.assertEqual(run['cost']['accounted_experiment_ns'],run['completed_admission']['accounted_experiment_ns'])
        path=Path(config['artifact_root'])/'confirmation-admission.json';before=path.read_bytes()
        try:
            path.unlink();reporting.build_report([self.root],self.root/'unadmitted')
            value=read_json(self.root/'unadmitted/tables/scalars.json')['runs'][0]
            self.assertEqual(value['claim_status'],'confirmation_admission_unresolved')
            self.assertIsNotNone(value['inference']['primary_interval'])
        finally:path.write_bytes(before)

    def test_publication_requires_eligible_fresh_replication_and_withholds_disagreement(self):
        from rilo.reporting import qualify_publication
        parent=dict(phase='confirmatory',claim_status='robust_superiority',production_claim_eligible=True,
                    freeze_hash='parent',replication=None)
        replica=dict(parent,freeze_hash='child',replication=dict(parent_freeze_hash='parent'))
        runs=[copy.deepcopy(parent)];qualify_publication(runs)
        self.assertEqual(runs[0]['publication_status'],'replication_required_or_sensitive')
        runs=[copy.deepcopy(parent),copy.deepcopy(replica)];qualify_publication(runs)
        self.assertEqual(runs[0]['publication_status'],'replicated_population_specific_improvement')
        runs=[copy.deepcopy(parent),dict(replica,claim_status='no_superiority')];qualify_publication(runs)
        self.assertEqual(runs[0]['publication_status'],'replication_required_or_sensitive')
        runs=[dict(parent,production_claim_eligible=False),dict(replica,production_claim_eligible=False)];qualify_publication(runs)
        self.assertEqual(runs[0]['publication_status'],'exploratory_fixture_positive_only')

    def test_failed_rows_block_descriptive_complete_population_means(self):
        from rilo.reporting import _row_tables
        config=self.protocol['config']
        from rilo.artifacts import SuiteStore,SuiteKey
        with SuiteStore(Path(config['artifact_root']),self.protocol['provenance']) as store:
            rows=[r for sid in config['suite_ids'] for r in store.load_suite(SuiteKey(config['run_id'],config['replication_id'],'confirmatory',sid))]
        method=rows[0]['method_id'];rows[0]=dict(rows[0],status='numerical_unresolved',failure_reason='injected failure')
        table=_row_tables(rows,config)
        summary=next(r for r in table['tradeoff'] if r['method_id']==method)
        self.assertIsNone(summary['residual']['mean'])
        self.assertEqual(summary['failure_rows'],1)
        self.assertEqual(len(table['failures']),1)

    def test_condition_tables_retain_actual_factor_and_product_conditions(self):
        reporting.build_report([self.root],self.root/'actual-conditions')
        rows=read_json(self.root/'actual-conditions/tables/scalars.json')['runs'][0]['per_stratum']
        self.assertTrue(rows)
        for row in rows:
            self.assertGreaterEqual(row['factor_condition_mean'],1.)
            self.assertGreaterEqual(row['product_condition_mean'],1.)

    def test_frontier_and_failed_stress_remain_separate_and_retain_failures(self):
        import numpy as np
        from rilo.study import frontier_config,run_frontier
        from tests.test_robustness import stress_config
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);index=read_json(self.root/'report-input.json')
            frontier=frontier_config(self.protocol['config'],self.protocol['selection'],root/'frontier',suite_ids=[5000000,5000001])
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):run_frontier(frontier,self.protocol['selection'])
            stress=stress_config(root/'stress-fixture')
            with patch('rilo.robustness.independent_residual',side_effect=lambda B,C,G,t,m:np.zeros_like(G)):
                outcome=runner.run_robustness(stress)
            self.assertTrue(outcome['failures'])
            for role,config in (('frontier',frontier),('stress',stress)):
                path=root/f'{role}-config.json';path.write_bytes(canonical(config))
                index['references'].append(dict(role=role,kind='run',path=str(path),sha256=file_hash(path)))
            (root/'report-input.json').write_bytes(canonical(index))
            reporting.build_report([root],root/'report')
            tables=read_json(root/'report/tables/scalars.json')
            frontier_run=next(r for r in tables['runs'] if r['phase']=='frontier')
            self.assertEqual(len(frontier_run['tradeoff']),12)
            self.assertIsNone(frontier_run['inference'])
            stress_run=next(r for r in tables['runs'] if r['phase']=='stress')
            self.assertEqual(len(stress_run['failures']),len(outcome['failures']))
            self.assertEqual(stress_run['claim_status'],'stress_failures_unresolved')
            self.assertTrue(reporting.audit_artifacts(root/'report/findings.md')['passed'])

    def test_report_cannot_overwrite_a_canonical_artifact_directory(self):
        root=Path(self.protocol['config']['artifact_root']);before=(root/'manifest.json').read_bytes()
        try:
            with self.assertRaises((ValueError,IntegrityError)):
                reporting.build_report([self.root],root/'suites')
        finally:
            # No attempted write should alter the store or leave a bogus suite manifest.
            self.assertEqual((root/'manifest.json').read_bytes(),before)
            bad=root/'suites/manifest.json'
            if bad.exists():bad.unlink()
            for p in (root/'suites/tables',root/'suites/figures'):
                if p.exists():
                    import shutil
                    shutil.rmtree(p)
            (root/'suites/findings.md').unlink(missing_ok=True)

    def test_audit_checks_the_requested_report_file_exists(self):
        output=self.root/'named-report';reporting.build_report([self.root],output)
        with self.assertRaises((ValueError,IntegrityError,OSError)):
            reporting.audit_artifacts(output/'absent.md')

    def test_output_guard_covers_transitive_development_and_pilot_roots(self):
        for phase in ('selection','pilot'):
            with self.subTest(phase=phase),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);protocol=report_fixture(root)
                victim=Path(protocol[phase]['artifact']).parent
                marker=victim/'manifest.json'
                before=marker.read_bytes() if marker.exists() else None
                with self.assertRaises((ValueError,IntegrityError)):
                    reporting.build_report([root],victim)
                self.assertEqual(marker.read_bytes() if marker.exists() else None,before)
                self.assertFalse((victim/'findings.md').exists())

    def test_standalone_confirmation_derives_executed_upstream_stages(self):
        output=self.root/'closure-stages';reporting.build_report([self.root],output)
        tables=read_json(output/'tables/scalars.json');manifest=read_json(output/'manifest.json')
        references={r['path'] for r in manifest['references']}
        for stage,kind in (('development','selection'),('pilot','pilot')):
            self.assertEqual(tables['stages'][stage]['status'],'executed')
            receipt=str((Path(self.protocol[kind]['artifact']).parent/f'{kind}-admission.json').resolve())
            self.assertIn(receipt,references)
            self.assertIn(receipt,tables['stages'][stage]['evidence'])
        self.assertTrue(reporting.audit_artifacts(output/'findings.md')['passed'])

    def test_output_guard_preserves_retained_evidence_at_every_report_target(self):
        for relative in ('manifest.json','report-operation.json','findings.md','tables/scalars.json','figures/shear.png'):
            with self.subTest(relative=relative),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);output=root/'output';victim=output/relative
                victim.parent.mkdir(parents=True,exist_ok=True)
                original=(ROOT/'protocol/source_ledger.jsonl').read_bytes();victim.write_bytes(original)
                index=read_json(self.root/'report-input.json')
                source=next(r for r in index['references'] if r['kind']=='source_ledger')
                source.update(path=str(victim),sha256=file_hash(victim))
                (root/'report-input.json').write_bytes(canonical(index))
                with self.assertRaises((ValueError,IntegrityError)):
                    reporting.build_report([root],output)
                self.assertEqual(victim.read_bytes(),original)

    def test_replication_only_index_protects_linked_parent_root_and_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);protocol=report_fixture(root)
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):
                child=runner.confirm_replication(protocol,registry=Path(protocol['config']['registry_path']))
            child_protocol=read_json(child['protocol_artifact']);child_root=Path(child_protocol['config']['artifact_root'])
            index=read_json(root/'report-input.json')
            for ref in index['references']:
                if ref['kind']=='run':ref.update(path=str(child_root/'config.json'),sha256=file_hash(child_root/'config.json'))
                if ref['kind']=='protocol':ref.update(path=child['protocol_artifact'],sha256=child['protocol_sha256'])
            (root/'report-input.json').write_bytes(canonical(index))
            parent_root=Path(protocol['config']['artifact_root']);before=(parent_root/'manifest.json').read_bytes()
            with self.assertRaises((ValueError,IntegrityError)):reporting.build_report([root],parent_root)
            self.assertEqual((parent_root/'manifest.json').read_bytes(),before)
            output=root/'safe-report';manifest=reporting.build_report([root],output)
            self.assertIn(str(Path(child_protocol['replication']['parent_artifact']).resolve()),{r['path'] for r in manifest['references']})

    def test_output_guard_rejects_symlink_and_hardlink_evidence_aliases(self):
        import os
        for alias in ('hardlink','symlink'):
            with self.subTest(alias=alias),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);output=root/'output';output.mkdir()
                index=read_json(self.root/'report-input.json')
                source=root/'ledger.jsonl';original=(ROOT/'protocol/source_ledger.jsonl').read_bytes();source.write_bytes(original)
                ref=next(r for r in index['references'] if r['kind']=='source_ledger')
                ref.update(path=str(source),sha256=file_hash(source))
                canonical_arrays=Path(self.protocol['pilot']['artifact']).parent/'arrays'
                before=set(canonical_arrays.iterdir())
                if alias=='hardlink':os.link(source,output/'findings.md')
                else:(output/'figures').symlink_to(canonical_arrays,target_is_directory=True)
                (root/'report-input.json').write_bytes(canonical(index))
                with self.assertRaises((ValueError,IntegrityError)):reporting.build_report([root],output)
                self.assertEqual(source.read_bytes(),original)
                self.assertEqual(set(canonical_arrays.iterdir()),before)
