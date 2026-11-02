"""Bounded retained bootstrap evidence and precision-only completion."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from rilo.artifacts import IntegrityError
from tests.test_analysis import rng_spec


def identity():
    return dict(configuration_hash='1'*64,source_tree_hash='2'*64,protocol_hash='3'*64,
                endpoint='primary',rng_spec=rng_spec())


def append(store, values):
    token=store.begin_batch(store.identity,store.count,count=len(values))
    ref=store.append_batch(np.asarray(values,dtype=np.float64),repetition_start=store.count)
    return store.commit_batch(token,ref)


class BootstrapSamplesTests(unittest.TestCase):
    def test_more_than_twenty_batches_complete_on_mc_only(self):
        from rilo.bootstrap_samples import BootstrapSamples,read_bootstrap_samples
        from rilo.analysis import bootstrap_interval_results_first
        # Alternating all-low/all-high independent-unit draws force B=26:
        # endpoint sample SD/sqrt(B)=.0099/sqrt(B-1), below .002 at26.
        class Draw:
            def __init__(self,repetition):self.repetition=repetition
            def integers(self,low,high,size):return np.full(size,(self.repetition//2000)%2,dtype=np.int64)
        for sign in (1.,-1.):
            with self.subTest(sign=sign),tempfile.TemporaryDirectory() as tmp:
                store=BootstrapSamples(Path(tmp).resolve()/'samples',identity=identity(),memory_bytes=131072)
                repetitions=[]
                def rng(*args,**kwargs):
                    repetitions.append(kwargs['repetition_id']);return Draw(kwargs['repetition_id']),None
                with patch('rilo.analysis.child_rng',side_effect=rng):
                    result=bootstrap_interval_results_first(sign*np.array([-.0099,.0099]),rng_spec=rng_spec(),h=.02,
                        samples=store,batch_resamples=2000)
                self.assertEqual(result['batches'],26);self.assertEqual(result['resamples'],52000)
                self.assertEqual(repetitions,list(range(52000)))
                self.assertTrue(all(x<.002 for x in result['endpoint_mc_se']))
                self.assertNotIn('batch_endpoints',result)
                self.assertEqual(read_bootstrap_samples(result['samples'],memory_bytes=131072).count,52000)
                np.testing.assert_allclose(result['endpoint_mc_se'],[.0099/5]*2,rtol=1e-14)

    def test_chunked_pooled_percentiles_and_audit_are_bounded(self):
        from rilo.bootstrap_samples import BootstrapSamples,read_bootstrap_samples
        from rilo.trajectory_oracle import audit_bootstrap_samples
        chunks=[np.array([3.,-4.,2.,1.])*((i%3)+1) for i in range(33)]
        expected=np.concatenate(chunks)
        with tempfile.TemporaryDirectory() as tmp:
            store=BootstrapSamples(Path(tmp).resolve()/'samples',identity=identity(),memory_bytes=65536)
            for block in chunks:append(store,block)
            concatenate=np.concatenate
            def bounded_concat(arrays,*args,**kwargs):
                self.assertLessEqual(sum(np.asarray(a).size for a in arrays),16)
                return concatenate(arrays,*args,**kwargs)
            with patch('numpy.concatenate',side_effect=bounded_concat):
                quantiles=store.percentiles((.025,.975))
                ref=store.seal()
                loaded=read_bootstrap_samples(ref,memory_bytes=65536)
                audit=audit_bootstrap_samples(ref,memory_bytes=65536)
            np.testing.assert_allclose(quantiles,np.quantile(expected,[.025,.975]),rtol=0,atol=1e-14)
            np.testing.assert_allclose(audit['percentiles'],quantiles,rtol=0,atol=1e-14)
            endpoints=np.array([np.quantile(a,[.025,.975]) for a in chunks])
            np.testing.assert_allclose(audit['endpoint_mc_se'],np.std(endpoints,axis=0,ddof=1)/np.sqrt(33))
            self.assertEqual(loaded.count,132)
            self.assertGreater(store.merge_passes,1)
            self.assertLessEqual(store.working_bytes,65536)
            self.assertFalse(any(isinstance(v,list) for v in vars(loaded).values()))

    def test_journal_identity_count_capacity_and_unknown_work_reject(self):
        from rilo.bootstrap_samples import BootstrapSamples,read_bootstrap_samples
        for failure in ('count','start','dtype','identity','capacity','orphan','unclosed'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp).resolve()/'samples';store=BootstrapSamples(root,identity=identity(),memory_bytes=65536)
                if failure=='identity':
                    with self.assertRaises((ValueError,IntegrityError)):store.begin_batch(dict(identity(),endpoint='D'),0,count=2)
                elif failure=='capacity':
                    with self.assertRaises((ValueError,IntegrityError)):store.begin_batch(identity(),0,count=2**32+1)
                else:
                    token=store.begin_batch(identity(),0,count=2)
                    if failure=='count':
                        with self.assertRaises((ValueError,IntegrityError)):store.append_batch(np.ones(3),repetition_start=0)
                    elif failure=='start':
                        with self.assertRaises((ValueError,IntegrityError)):store.append_batch(np.ones(2),repetition_start=1)
                    elif failure=='dtype':
                        with self.assertRaises((ValueError,IntegrityError)):store.append_batch(np.ones(2,dtype=np.float32),repetition_start=0)
                    else:
                        ref=store.append_batch(np.ones(2),repetition_start=0)
                        if failure=='unclosed':store.commit_batch(token,ref)
                        with self.assertRaises((ValueError,IntegrityError)):BootstrapSamples(root,identity=identity(),memory_bytes=65536)
                        if failure=='orphan':
                            with self.assertRaises((ValueError,IntegrityError)):store.seal()

    def test_saved_chunk_tampering_and_reordering_reject(self):
        from rilo.bootstrap_samples import BootstrapSamples,read_bootstrap_samples
        for failure in ('tamper','missing','swap','extra'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as tmp:
                store=BootstrapSamples(Path(tmp).resolve()/'samples',identity=identity(),memory_bytes=65536)
                append(store,[1.,2.]);append(store,[3.,4.]);ref=store.seal()
                files=sorted(store.root.glob('chunk-*.f64'))
                if failure=='tamper':files[0].write_bytes(b'0'*16)
                elif failure=='missing':files[0].unlink()
                elif failure=='swap':
                    a,b=files[0].read_bytes(),files[1].read_bytes();files[0].write_bytes(b);files[1].write_bytes(a)
                else:(store.root/'chunk-9999999999.f64').write_bytes(b'0'*16)
                with self.assertRaises((ValueError,IntegrityError)):read_bootstrap_samples(ref,memory_bytes=65536)

    def test_typed_closure_revalidates_at_barriers_and_blocks_child_aliases(self):
        from rilo.bootstrap_samples import BootstrapSamples
        from rilo.trajectory_report_inputs import EvidenceClosure,protect_output
        from rilo.trajectory_report_read import _ReportReadScope
        import os
        for owned in (False,True):
            with self.subTest(owned=owned),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp).resolve();store=BootstrapSamples(root/'samples',identity=identity(),memory_bytes=65536)
                for i in range(12):append(store,[float(i),float(i+1)])
                ref=store.seal()
                with _ReportReadScope() as reader:
                    closure=EvidenceClosure(_report_read=reader if owned else None);closure.walk(ref)
                    refs=closure.result()
                    self.assertEqual(len(refs),1)
                    self.assertIn(str(store.root),closure.roots)
                    out=root/'output';out.mkdir();chunk=next(store.root.glob('chunk-*.f64'))
                    os.link(chunk,out/'scalars.json')
                    with self.assertRaises(IntegrityError):protect_output(out,refs,closure.roots,['scalars.json'])
                    view=closure._validated_view()
                    self.assertEqual(len(view.bootstrap_roots),1)
                    chunk.write_bytes(b'0'*16)
                    with self.assertRaises(IntegrityError):
                        reader.barrier(refs) if owned else closure.result()

    def test_nested_closure_views_keep_streamed_barrier_obligations(self):
        from rilo.bootstrap_samples import BootstrapSamples
        from rilo.trajectory_report_inputs import EvidenceClosure
        from rilo.trajectory_report_read import _ReportReadScope
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            store=BootstrapSamples(Path(tmp).resolve()/'samples',identity=identity(),memory_bytes=65536)
            append(store,[1.,2.]);ref=store.seal()
            child=EvidenceClosure();child.walk(ref);view=child._validated_view()
            with _ReportReadScope() as reader:
                parent=EvidenceClosure(_report_read=reader)
                parent._merge_unfinished(SimpleNamespace(proof=None,closure_view=lambda:view))
                self.assertEqual(parent._validated_view().bootstrap_roots,view.bootstrap_roots)
                refs=parent.result()
                next(store.root.glob('commit-*.json')).write_text('{}')
                with self.assertRaises((ValueError,IntegrityError)):reader.barrier(refs)

    def test_resource_boundaries_preserve_unknown_work_and_preflight_input_memory(self):
        from rilo.bootstrap_samples import BootstrapSamples
        from rilo.analysis import bootstrap_interval_results_first
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            samples=BootstrapSamples(root/'memory',identity=identity(),memory_bytes=65536)
            with patch('rilo.analysis.child_rng',side_effect=AssertionError('RNG')):
                with self.assertRaises(MemoryError):bootstrap_interval_results_first(np.ones(10000),rng_spec=rng_spec(),h=.02,samples=samples,batch_resamples=4)
            self.assertFalse(any(samples.root.glob('begin-*')))
            samples=BootstrapSamples(root/'physical',identity=identity(),memory_bytes=65536)
            def boundary(label):
                if label=='bootstrap_batch_publication':raise MemoryError('measured physical stop')
            with self.assertRaises(MemoryError):bootstrap_interval_results_first(np.ones(2),rng_spec=rng_spec(),h=.02,samples=samples,batch_resamples=4,boundary=boundary)
            self.assertTrue(any(samples.root.glob('begin-*')))
            self.assertFalse(any(samples.root.glob('commit-*')))
            with self.assertRaises(IntegrityError):BootstrapSamples(samples.root,identity=identity(),memory_bytes=65536)

    def test_audit_memory_growth_is_bounded_across_many_batches(self):
        import subprocess
        import sys
        # Prior suite work can trigger a process-global sys.intern table resize
        # in pathlib during the audit. Isolate that baseline, retaining every
        # working-memory and RSS assertion in the actual measured child.
        code=('from tests.test_bootstrap_samples import BootstrapSamplesTests; '
              'BootstrapSamplesTests("test_audit_memory_growth_is_bounded_across_many_batches")._audit_memory_growth_case()')
        result=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        print(result.stdout.strip(),flush=True)

    def _audit_memory_growth_case(self):
        import resource
        import sys
        import tracemalloc
        from rilo.bootstrap_samples import BootstrapSamples,read_bootstrap_samples
        from rilo.trajectory_oracle import audit_bootstrap_samples
        with tempfile.TemporaryDirectory() as tmp:
            # Fixed tiny literal batches isolate growth in metadata and audit
            # passes. Baseline includes the already imported NumPy/SciPy process.
            store=BootstrapSamples(Path(tmp).resolve()/'samples',identity=identity(),memory_bytes=2**20)
            for i in range(128):append(store,[1.,2.,3.,4.])
            ref=store.seal();audit_bootstrap_samples(ref,memory_bytes=2**20)
            baseline=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            tracemalloc.start()
            audit_bootstrap_samples(ref,memory_bytes=2**20)
            current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            multiplier=1 if sys.platform=='darwin' else 1024
            self.assertLess(peak,2**20)
            self.assertLessEqual((rss-baseline)*multiplier,2**20+4*2**20)
            loaded=read_bootstrap_samples(ref,memory_bytes=2**20)
            self.assertLess(sys.getsizeof(vars(loaded)),2048)
            print('RF5_MEMORY',dict(batches=128,draws=512,buffer_bytes=2**20,tracemalloc_peak=peak,
                baseline_peak_rss_bytes=baseline*multiplier,peak_rss_bytes=rss*multiplier,
                rss_growth_bytes=(rss-baseline)*multiplier),flush=True)

    def test_sealed_sorted_runs_are_reused_without_scratch_rewrite_or_deletion(self):
        from rilo.bootstrap_samples import BootstrapSamples
        with tempfile.TemporaryDirectory() as tmp:
            samples=BootstrapSamples(Path(tmp).resolve()/'samples',identity=identity(),memory_bytes=65536)
            for i in range(5):append(samples,[float(i),float(10-i)])
            expected=samples.percentiles((.025,.975));samples.seal()
            original=Path.open
            def readonly(path,mode='r',*args,**kwargs):
                if 'sort-scratch' in path.parts and any(flag in mode for flag in 'wxa'):
                    raise AssertionError('retained sort scratch rewritten')
                return original(path,mode,*args,**kwargs)
            with patch.object(Path,'open',readonly),patch.object(Path,'unlink',side_effect=AssertionError('scratch deleted')):
                self.assertEqual(samples.percentiles((.025,.975)),expected)

    def test_store_budget_includes_sort_and_audit_scratch_before_begin(self):
        from rilo.bootstrap_samples import BootstrapSamples
        with tempfile.TemporaryDirectory() as tmp:
            samples=BootstrapSamples(Path(tmp).resolve()/'samples',identity=identity(),memory_bytes=131072)
            # 3000 raw float64 values fit, but their input/sort/linear-quantile
            # and independent rank-count scratch does not fit this allowance.
            with self.assertRaises(MemoryError):samples.begin_batch(identity(),0,count=3000)
            self.assertFalse(any(samples.root.glob('begin-*')))
