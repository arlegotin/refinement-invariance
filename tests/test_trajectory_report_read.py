"""Operation-scoped historical reads, including real frozen dependency graphs."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rilo.artifacts import IntegrityError, SuiteKey, SuiteStore, RowKey
from rilo.provenance import canonical, digest
from rilo.trajectory_evidence import file_reference, finalize_stage_receipt
from rilo.trajectory_protocol import prepare_trajectory_protocol, authorize_trajectory_protocol
from rilo.trajectory_report_inputs import REPORT_STAGES, build_trajectory_report_input, EvidenceClosure, protect_output
from rilo.trajectory_reporting import assemble_trajectory_report, _assemble_trajectory_report, build_trajectory_report, audit_trajectory_report
from rilo.trajectory_unfinished import snapshot_unfinished_stage, read_unfinished_stage
from rilo.trajectory_report_read import _ReportReadScope
from tests.test_trajectories import settings, case, request


def frozen_fixture(root, *, rows=False, config=None, protocol=None):
    root=Path(root).resolve();root.mkdir(parents=True,exist_ok=True)
    config=settings(root/'raw') if config is None else config
    if protocol is None:
        protocol=prepare_trajectory_protocol(config)
        authorize_trajectory_protocol(protocol,config['protocol_path'])
    else:
        path=Path(config['protocol_path']);path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(canonical(protocol))
    raw=Path(config['artifact_root']);raw.mkdir(parents=True,exist_ok=True)
    refs=[]
    if rows:
        from rilo.trajectories import run_twins,_row_path
        data=case(config)
        with SuiteStore(raw,protocol['provenance'],row_schema='trajectory_v1') as store:
            row=run_twins(data.task,request(config,data,'dense_gd'),store)
            key=RowKey(**{k:row[k] for k in RowKey.__dataclass_fields__})
            refs.append(file_reference(_row_path(store,key)))
    marker=raw/'stage-start.json';marker.write_bytes(canonical(dict(configuration_hash=digest(config))))
    key=SuiteKey(config['run_id'],config['replication_id'],'trajectories',config['suite_ids'][0])
    journal=raw/('suite-cost-'+digest(key.to_json())+'.jsonl');journal.write_bytes(b'{"kind":"start"}\n')
    pref=file_reference(config['protocol_path'])
    snapshot=snapshot_unfinished_stage(root/'input'/'unfinished.json',protocol=pref,reason='fixture stop',
        stage_start=file_reference(marker),suite_journals=[file_reference(journal)],terminal_rows=refs)
    stages={s:dict(status='not_run',reason='not authorized',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
    stages[config['stage']]=dict(status='incomplete',reason='stopped',receipts=[],protocols=[pref],attempts=[snapshot])
    build_trajectory_report_input(root/'input'/'report-input.json',stages=stages,controls_reason='not run')
    return root/'input',snapshot,config,protocol,journal


class ReportReadScopeTests(unittest.TestCase):
    def test_report_input_versions_are_closed_and_explicit_operations_choose_v2(self):
        from rilo.configuration import read_json
        from rilo.trajectory_report_inputs import load_trajectory_report_inputs
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);stages={s:dict(status='not_run',reason='not scheduled',receipts=[],protocols=[]) for s in REPORT_STAGES}
            for invalid in ({},'',()):
                with self.assertRaises(ValueError):
                    build_trajectory_report_input(root/'bad/report-input.json',stages=stages,controls_reason='not scheduled',operation_references=invalid)
            build_trajectory_report_input(root/'input/report-input.json',stages=stages,controls_reason='not scheduled',operation_references=[])
            index,_,_=load_trajectory_report_inputs([root/'input'])
            self.assertEqual((index['schema_version'],index['kind']),(2,'trajectory_report_input_v2'))
            for alteration in ('legacy','unknown','bool','extra'):
                value=dict(index)
                if alteration=='legacy':value.update(schema_version=1,kind='trajectory_report_input_v1')
                elif alteration=='unknown':value['operation_references']=[dict(path='/unknown',sha256='0'*64,kind='unknown_operation')]
                elif alteration=='bool':value['schema_version']=True
                else:value['operation_references']=None
                (root/'input/report-input.json').write_bytes(canonical(value))
                with self.subTest(alteration=alteration),self.assertRaises((IntegrityError,ValueError)):
                    load_trajectory_report_inputs([root/'input'])

    def test_new_field_operation_closure_is_required_and_guarded(self):
        from rilo.reporting import build_report
        from tests.test_reporting import report_fixture
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();report_fixture(root/'raw')
            build_report([root/'raw'],root/'report')
            manifest=file_reference(root/'report/manifest.json')
            operation=root/'report/report-operation.json'
            cold=EvidenceClosure();cold.walk(manifest);expected=cold.result()
            self.assertIn(file_reference(operation),expected)
            with _ReportReadScope() as owner:
                closure=EvidenceClosure(_report_read=owner);closure.walk(manifest)
                self.assertEqual(closure.result(),expected)
                owner.barrier(expected)
                operation.write_bytes(operation.read_bytes()+b' ')
                with self.assertRaises(IntegrityError):owner.barrier(expected)
            operation.unlink()
            with self.assertRaises((IntegrityError,ValueError,OSError)):
                cold=EvidenceClosure();cold.walk(manifest);cold.result()

    def test_field_contextual_mutation_does_not_enter_authoritative_barrier(self):
        from tests.test_trajectory_execution_recovery import retained_field_report_fixture
        for separately_retained in (False,True):
            with self.subTest(separately_retained=separately_retained), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp).resolve();citation=root/'context-only.txt';citation.write_text('original citation')
                citation_ref=file_reference(citation)
                manifest,field=retained_field_report_fixture(root/'field',citation=citation_ref)
                wrapper=root/'wrapper.jsonl';wrapper.write_text(json.dumps(manifest)+'\n')
                refs=[file_reference(wrapper),field['ledger']]
                cold=EvidenceClosure();cold.walk(refs);expected=cold.result()
                with _ReportReadScope() as owner:
                    # An independent authoritative route must survive contextual planning.
                    if separately_retained:owner.bytes(citation_ref)
                    owned=EvidenceClosure(_report_read=owner);owned.walk(refs);actual=owned.result()
                    self.assertEqual(actual,expected);self.assertEqual(owned.roots,cold.roots)
                    self.assertNotIn(citation_ref,actual);owner.barrier(actual)
                    citation.write_text('later contextual citation')
                    later=EvidenceClosure();later.walk(refs)
                    self.assertEqual(later.result(),expected);self.assertEqual(later.roots,cold.roots)
                    if separately_retained:
                        with self.assertRaises(IntegrityError):owner.barrier(actual)
                    else:
                        owner.barrier(actual)
                        Path(field['outputs'][0]['path']).write_text('changed retained output')
                        with self.assertRaises(IntegrityError):owner.barrier(actual)

    def test_admission_contextual_mutation_preserves_unfinished_proof(self):
        from tests.test_trajectory_execution_recovery import resolved_admission_fixture
        from rilo.trajectory_protocol import _hash_protocol
        import rilo.trajectory_unfinished as unfinished
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();admission,history=resolved_admission_fixture(root)
            # Existing, hash-matching live documents are still only contextual.
            for resolution in history['resolutions']:
                Path(resolution['original_document_path']).write_bytes(Path(resolution['immutable_snapshot']['path']).read_bytes())
            wrapper=root/'wrapper.jsonl';wrapper.write_text(json.dumps(admission)+'\n')
            refs=[file_reference(wrapper),history['snapshots'][0]['immutable_snapshot']]
            config=settings(root/'raw');protocol=prepare_trajectory_protocol(config)
            evidence=json.loads(Path(protocol['provenance_evidence']['path']).read_bytes())
            evidence['historical_context']=refs
            source=root/'detached-source.json';source.write_bytes(canonical(evidence))
            protocol['provenance_evidence']=file_reference(source);protocol['seal_hash']=_hash_protocol(protocol)
            _,ref,_,_,_=frozen_fixture(root,config=config,protocol=protocol)
            cold=EvidenceClosure();cold.walk(ref);expected=cold.result()
            with _ReportReadScope() as owner, patch.object(unfinished,'_validate',wraps=unfinished._validate) as calls:
                first=owner.unfinished(ref);self.assertIsNotNone(first.proof)
                owned=EvidenceClosure(_report_read=owner);owned.walk(ref);actual=owned.result()
                self.assertEqual(actual,expected);self.assertEqual(owned.roots,cold.roots)
                for original in history['originals']:self.assertNotIn(original,actual)
                owner.barrier(actual)
                for original in history['originals']:Path(original['path']).write_text('later live document')
                second=owner.unfinished(ref)
                self.assertEqual(first.payload_copy(),second.payload_copy())
                self.assertEqual(first.closure_view(),second.closure_view());self.assertEqual(calls.call_count,1)
                owner.barrier(actual)
                later=EvidenceClosure();later.walk(ref)
                self.assertEqual(later.result(),expected);self.assertEqual(later.roots,cold.roots)
                Path(history['resolutions'][0]['immutable_snapshot']['path']).write_text('changed retained snapshot')
                with self.assertRaises(IntegrityError):owner.unfinished(ref)
                with self.assertRaises(IntegrityError):owner.barrier(actual)
                with self.assertRaises(IntegrityError):read_unfinished_stage(ref)

    def test_unfinished_validation_once_per_assembly(self):
        import rilo.trajectory_unfinished as unfinished
        with tempfile.TemporaryDirectory() as tmp:
            folder,ref,_,_,_=frozen_fixture(tmp)
            with patch.object(unfinished,'_validate',wraps=unfinished._validate) as calls:
                tables,_,_=assemble_trajectory_report([folder])
            self.assertEqual(len(tables['resources']['unfinished_stages']),1)
            self.assertEqual(calls.call_count,1)
            self.assertIsNone(tables['primary']['qualification_snapshot'])
            self.assertFalse(read_unfinished_stage(ref)['observation_eligible'])

    def test_shared_historical_prefix_does_not_repeat_semantics(self):
        from tests.test_trajectory_execution_recovery import recovery_fixture
        import rilo.trajectory_unfinished as unfinished
        import rilo.trajectory_recovery as recovery
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();config,recovery_ref=recovery_fixture(root)
            value=recovery.read_execution_recovery(recovery_ref)
            protocol=prepare_trajectory_protocol(config,purpose='calibration',allocation=value['allocation'],
                admission=value['original_admission'],execution_recovery=recovery_ref)
            folder,ref,_,_,_=frozen_fixture(root/'current',config=config,protocol=protocol)
            cold=_assemble_trajectory_report([folder])
            with patch.object(unfinished,'_validate',wraps=unfinished._validate) as calls, \
                    patch.object(recovery,'_read_execution_recovery',wraps=recovery._read_execution_recovery) as recovery_calls:
                owned=assemble_trajectory_report([folder])
            self.assertEqual(canonical(cold),canonical(owned))
            self.assertEqual(calls.call_count,2)
            self.assertEqual(recovery_calls.call_count,1)
            self.assertEqual(len(owned[0]['resources']['unfinished_stages']),2)

    def test_owned_tables_equal_cold_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder,ref,_,_,_=frozen_fixture(tmp,rows=True)
            cold=_assemble_trajectory_report([folder],report_read=None)
            with _ReportReadScope() as owner:
                owned=_assemble_trajectory_report([folder],report_read=owner)
                owner.barrier(owned[1])
            self.assertEqual(canonical(cold),canonical(owned))
            self.assertEqual(owned[0]['resources']['unfinished_stages'][0]['partial_row_count'],1)

    def test_operations_and_public_readers_are_independently_cold(self):
        import rilo.trajectory_unfinished as unfinished
        with tempfile.TemporaryDirectory() as tmp:
            folder,ref,_,_,_=frozen_fixture(tmp)
            with patch.object(unfinished,'_validate',wraps=unfinished._validate) as calls:
                build_trajectory_report([folder],Path(tmp)/'report')
                self.assertEqual(calls.call_count,1)
                self.assertTrue(audit_trajectory_report(Path(tmp)/'report')['passed'])
                self.assertEqual(calls.call_count,2)
                read_unfinished_stage(ref);read_unfinished_stage(ref)
                self.assertEqual(calls.call_count,4)
            with _ReportReadScope() as owner:
                result=owner.unfinished(ref);value=result.payload_copy();value['closure'].clear()
                self.assertTrue(owner.unfinished(ref).payload_copy()['closure'])
                with self.assertRaisesRegex(IntegrityError,'in-progress'):
                    owner._validated(('cycle',),lambda:owner._validated(('cycle',),lambda:{}))
            with self.assertRaisesRegex(IntegrityError,'closed'):owner.recheck(result.proof)
            with _ReportReadScope() as other:
                with self.assertRaisesRegex(IntegrityError,'foreign'):other.recheck(result.proof)

    def test_opaque_child_prevents_ancestor_proof_reuse(self):
        from rilo.trajectory_protocol import freeze_trajectory_protocol
        from tests.test_trajectory_config import fixture_config
        import rilo.trajectory_unfinished as unfinished
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();config=fixture_config(root/'raw','confirmatory')
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            folder,ref,_,_,_=frozen_fixture(root,config=config,protocol=protocol)
            with _ReportReadScope() as owner, patch.object(unfinished,'_validate',wraps=unfinished._validate) as calls:
                for _ in range(2):
                    result=owner.unfinished(ref)
                    self.assertIsNone(result.proof)
                    self.assertFalse(result.payload_copy()['observation_eligible'])
                self.assertEqual(calls.call_count,2)

    def test_child_mutation_invalidates_completed_proof(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder,ref,_,_,_=frozen_fixture(tmp,rows=True)
            value=read_unfinished_stage(ref)
            paths=[Path(r['path']) for r in value['closure'] if Path(r['path']).suffix=='.npy']
            paths += [Path(value['suite_journals'][0]['archive']['path']),Path(value['terminal_rows'][0]['path'])]
            self.assertTrue(any(p.parent.name=='trajectory_tasks_arrays' for p in paths))
            self.assertTrue(any(p.parent.name=='trajectory_terminals_arrays' for p in paths))
            self.assertTrue(any(p.parent.name=='trajectory_curves_arrays' for p in paths))
            for path in paths:
                raw=path.read_bytes()
                with self.subTest(path=path),_ReportReadScope() as owner:
                    result=owner.unfinished(ref)
                    path.write_bytes(raw+b'corruption')
                    try:
                        with self.assertRaises(IntegrityError):owner.unfinished(ref)
                        with self.assertRaises(IntegrityError):owner.barrier([])
                        with self.assertRaises(IntegrityError):read_unfinished_stage(ref)
                    finally:path.write_bytes(raw)

    def test_kind_mode_namespace_and_closure_context_are_bound(self):
        from tests.test_trajectory_execution_recovery import resolved_admission_fixture
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();folder,ref,_,_,_=frozen_fixture(root/'run')
            with _ReportReadScope() as owner:
                owner.unfinished(ref)
                with self.assertRaises(IntegrityError):owner.unfinished(dict(ref,kind='wrong'))
                with self.assertRaises(ValueError):owner.unfinished(dict(ref,unexpected='field'))
                pref=read_unfinished_stage(ref)['protocol'];owner.protocol(pref)
                with self.assertRaises(ValueError):owner.protocol(dict(pref,unexpected='field'))
                with self.assertRaises(ValueError):owner.protocol(pref,sealed=True)
                with self.assertRaises(IntegrityError):owner.envelope(ref,'wrong')
            admin=root/'context';admin.mkdir();admission,fixture=resolved_admission_fixture(admin,foreign_report=True)
            cold=EvidenceClosure();cold.walk(admission);expected=cold.result()
            with _ReportReadScope() as owner:
                for items in ([admission,*expected],[*expected,admission]):
                    closure=EvidenceClosure(_report_read=owner);closure.walk(items)
                    self.assertEqual(closure.result(),expected)
                    self.assertEqual(closure._validated_view(),cold._validated_view())
                # A FIELD/admission role conflict must survive imported contexts.
                from rilo.trajectory_report_read import _ClosureView,_UnfinishedRead
                view=closure._validated_view();key=next(iter(closure._record_contexts))
                bad=_ClosureView(view.references,view.roots,(),((key,('wrong',None)),))
                with self.assertRaisesRegex(IntegrityError,'conflicting typed FIELD'):
                    closure._merge_unfinished(_UnfinishedRead(b'{}',bad,None))
                relative=dict(path=Path(admission['path']).name,sha256=admission['sha256'])
                owner.bytes(relative,root=Path(admission['path']).parent)
                with self.assertRaises(IntegrityError):owner.bytes(relative,root=root/'run')

    def test_mid_read_and_render_mutations_cannot_publish_success(self):
        import rilo.trajectory_figures as figures
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();folder,ref,_,_,_=frozen_fixture(root)
            index=folder/'report-input.json';original=Path.open
            # Replace the input after its fd was opened: both bytes can be valid,
            # but identity changed and cannot be blessed by a later file_hash.
            replaced=False
            def opening(path,*args,**kwargs):
                nonlocal replaced
                stream=original(path,*args,**kwargs)
                if path==index and not replaced:
                    replaced=True;replacement=index.with_suffix('.new');replacement.write_bytes(index.read_bytes())
                    replacement.replace(index)
                return stream
            with patch.object(Path,'open',opening):
                with self.assertRaises(IntegrityError):assemble_trajectory_report([folder])
            alias=root/'input-alias';alias.symlink_to(folder,target_is_directory=True)
            alternate=root/'alternate';alternate.mkdir();(alternate/'report-input.json').write_bytes(index.read_bytes())
            with _ReportReadScope() as owner:
                owner.read_input(alias/'report-input.json')
                alias.unlink();alias.symlink_to(alternate,target_is_directory=True)
                with self.assertRaises(IntegrityError):owner.barrier([])
            archive=Path(read_unfinished_stage(ref)['stage_start']['archive']['path']);raw=archive.read_bytes()
            real=figures.export_trajectory_figures
            def render(*args,**kwargs):
                result=real(*args,**kwargs);archive.write_bytes(raw+b'changed');return result
            with patch.object(figures,'export_trajectory_figures',side_effect=render):
                with self.assertRaises(IntegrityError):build_trajectory_report([folder],root/'failed')
            self.assertFalse((root/'failed'/'report-operation.json').exists())
            self.assertFalse((root/'failed'/'manifest.json').exists())
            archive.write_bytes(raw)
            build_trajectory_report([folder],root/'valid')
            with patch.object(figures,'export_trajectory_figures',side_effect=render):
                with self.assertRaises(IntegrityError):audit_trajectory_report(root/'valid')
            archive.write_bytes(raw)

    def test_overrun_and_output_alias_guards_survive_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();folder,ref,c,p,_=frozen_fixture(root)
            raw=Path(c['artifact_root']);pointer=raw/'selection.json'
            value=dict(schema_version=1,artifact_root=str(raw),provenance=p['provenance'],elapsed_ns=1,
                peak_rss_bytes=0,accounting_status='exact',resource_passed=True)
            finalized=finalize_stage_receipt(raw,'trajectory_selection_v1',value,pointer,config=c)
            receipt=json.loads(pointer.read_bytes());seal=raw/finalized['finalization_pointer'];saved=seal.read_bytes()
            # Put the finalized receipt below an unfinished ancestor, so guards
            # must survive both the stage proof and the outer snapshot proof.
            from rilo.trajectory_protocol import _hash_protocol
            from rilo.trajectory_evidence import finalization_references
            p['prior_stages']=[receipt];p['finalization_evidence']=finalization_references([receipt]);p['seal_hash']=_hash_protocol(p)
            Path(c['protocol_path']).write_bytes(canonical(p))
            pref=file_reference(c['protocol_path'])
            parent=snapshot_unfinished_stage(root/'guard-parent'/'unfinished.json',protocol=pref,reason='guard parent',
                stage_start=file_reference(raw/'stage-start.json'),suite_journals=[file_reference(root_path) for root_path in raw.glob('suite-cost-*.jsonl')],terminal_rows=[])
            for mode in ('overrun','missing','changed'):
                with self.subTest(mode=mode),_ReportReadScope() as owner:
                    owner.stage_payload(receipt)
                    result=owner.unfinished(parent)
                    self.assertIsNotNone(result.proof)
                    marker=Path(str(seal)+'.overrun')
                    if mode=='overrun':marker.write_text('late overrun')
                    elif mode=='missing':seal.unlink()
                    else:seal.write_bytes(saved+b'changed')
                    try:
                        with self.assertRaises(IntegrityError):owner.stage_payload(receipt)
                        with self.assertRaises(IntegrityError):owner.unfinished(parent)
                        with self.assertRaises(IntegrityError):owner.barrier([])
                    finally:
                        if marker.exists():marker.unlink()
                        seal.write_bytes(saved)
            with _ReportReadScope() as owner:
                owner.unfinished(parent);refs=[dict(path=r[0],sha256=r[1]) for r in owner.unfinished(parent).closure_view().references]
                output=root/'alias';output.mkdir()
                for mode in ('hard','symbolic'):
                    target=output/'findings.md'
                    os.link(ref['path'],target) if mode=='hard' else target.symlink_to(ref['path'])
                    with self.assertRaises(IntegrityError):protect_output(output,refs+[ref],[],['findings.md'])
                    target.unlink()

    def test_later_unreferenced_files_do_not_change_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();folder,ref,c,p,journal=frozen_fixture(root)
            before=build_trajectory_report([folder],root/'before')
            journal.write_bytes(journal.read_bytes()+b'{"kind":"later live event"}\n')
            (Path(c['artifact_root'])/'later-unreferenced.json').write_text('not even JSON')
            with ExitStack() as stack:
                for target in ('rilo.provenance.discover','rilo.trajectories.generate_regression_case',
                        'rilo.trajectory_tasks.trajectory_rng','rilo.analysis.bootstrap_interval',
                        'rilo.trajectory_protocol.prepare_trajectory_protocol'):
                    stack.enter_context(patch(target,side_effect=AssertionError('historical producer/discovery/RNG')))
                after=build_trajectory_report([folder],root/'after')
                self.assertTrue(audit_trajectory_report(root/'after')['passed'])
            self.assertEqual(before['outputs'],after['outputs'])
            self.assertEqual(before['references'],after['references'])

    def test_json_retention_is_bounded_and_defensive(self):
        with tempfile.TemporaryDirectory() as tmp,_ReportReadScope() as owner:
            owner._JSON_LIMIT=2048
            refs=[]
            for i in range(8):
                path=Path(tmp).resolve()/f'{i}.json';path.write_bytes(canonical({'value':[i]*20}));ref=file_reference(path);refs.append(ref)
                value=owner.json(ref,retain=True);value['value'].clear()
                self.assertLessEqual(owner._json_size,owner._JSON_LIMIT)
            self.assertEqual(owner.json(refs[0],retain=True),{'value':[0]*20})


    def test_plain_json_parser_matches_cold_encoding_contract(self):
        from rilo.configuration import read_json
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp).resolve()/'encoded.json'
            for raw in (b'\xef\xbb\xbf{"value":1}', '{"value":1}'.encode('utf-16')):
                with self.subTest(raw=raw):
                    path.write_bytes(raw)
                    with self.assertRaises(ValueError):read_json(path)
                    with _ReportReadScope() as owner:
                        with self.assertRaises(ValueError):owner.json(file_reference(path))

    def test_unfinished_root_resolution_guard_survives_reuse(self):
        from rilo.trajectory_protocol import _hash_protocol
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();config=settings(root/'raw')
            config['protocol_path']=str(root/'detached-protocol.json')
            protocol=prepare_trajectory_protocol(config)
            source=root/'detached-source.json';source.write_bytes(Path(protocol['provenance_evidence']['path']).read_bytes())
            protocol['provenance_evidence']=file_reference(source);protocol['seal_hash']=_hash_protocol(protocol)
            folder,ref,_,_,_=frozen_fixture(root,config=config,protocol=protocol)
            raw=Path(config['artifact_root']);parked=root/'parked';other=root/'other';other.mkdir()
            with _ReportReadScope() as owner:
                result=owner.unfinished(ref)
                self.assertTrue(all(not Path(path).is_relative_to(raw) for path,sha in result.proof.dependencies))
                raw.rename(parked)
                # The cold check observes resolution, not live existence/content.
                self.assertEqual(read_unfinished_stage(ref),owner.unfinished(ref).payload_copy())
                owner.barrier([])
                raw.mkdir();later=raw/'later-origin.jsonl';later.write_text('ordinary live origin change')
                self.assertEqual(read_unfinished_stage(ref),owner.unfinished(ref).payload_copy())
                owner.barrier([])
                later.unlink();raw.rmdir();raw.symlink_to(other,target_is_directory=True)
                try:
                    with self.assertRaises(IntegrityError):read_unfinished_stage(ref)
                    with self.assertRaises(IntegrityError):owner.unfinished(ref)
                    with self.assertRaises(IntegrityError):owner.barrier([])
                finally:raw.unlink();parked.rename(raw)

    def test_attempt_pointer_resolution_guard_survives_reuse(self):
        from rilo.trajectory_evidence import begin_producer_attempt,read_stage_receipt
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();folder,_,config,protocol,_=frozen_fixture(root)
            raw=Path(config['artifact_root']);pointer=raw/'calibration.json'
            attempt=begin_producer_attempt(config,pointer,'trajectory_calibration_v1')
            value=dict(schema_version=1,artifact_root=str(raw),provenance=protocol['provenance'],elapsed_ns=1,
                peak_rss_bytes=0,accounting_status='exact',resource_passed=True,attempt=attempt)
            finalize_stage_receipt(raw,'trajectory_calibration_v1',value,pointer,config=config)
            ref=json.loads(pointer.read_bytes());parked=raw/'calibration-saved.json'
            with _ReportReadScope() as owner:
                owner.stage_payload(ref)
                pointer.write_text('later ordinary pointer content, not consumed by the cold validator')
                self.assertEqual(read_stage_receipt(ref)[0],owner.stage_payload(ref))
                owner.barrier([])
                pointer.rename(parked);pointer.symlink_to(parked)
                try:
                    with self.assertRaises(IntegrityError):read_stage_receipt(ref)
                    with self.assertRaises(IntegrityError):owner.stage_payload(ref)
                    with self.assertRaises(IntegrityError):owner.barrier([])
                finally:pointer.unlink();parked.rename(pointer)
