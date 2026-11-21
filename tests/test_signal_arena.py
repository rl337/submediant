"""Fixed arena ownership, fragmentation, stale leases and real partial I/O."""
from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
import numpy as np
from submediant.signal_spool import SignalStoreBuilder,SpoolOptions,_write_extent


def coverage(test,storage):
    spans=[*storage.free,*storage.ranges.values()]
    if storage.pending is not None: spans.append((storage.pending.offset,storage.pending.count))
    position=0
    for offset,count in sorted(spans):
        test.assertEqual(offset,position);position+=count
    test.assertEqual(position,storage.options.cache_samples)
    test.assertEqual(storage.resident_samples+storage.staging_samples+sum(n for _,n in storage.free),position)


class SignalArenaTests(unittest.TestCase):
    def test_partial_commit_release_coalescing_and_stale_leases(self):
        with SignalStoreBuilder(SpoolOptions(cache_samples=13,chunk_samples=7)) as writer:
            s=writer._storage;pointer=s.arena.ctypes.data
            page=s.begin_page(7);page.write(0,np.arange(7,dtype=float));coverage(self,s)
            key=s.commit_page(page,3);coverage(self,s)
            np.testing.assert_array_equal(s.cache[key],[0,1,2])
            with self.assertRaisesRegex(ValueError,'released'): page.view()
            with self.assertRaisesRegex(ValueError,'released'): s.release_page(page)
            next_page=s.begin_page(5);coverage(self,s);s.release_page(next_page);coverage(self,s)
            self.assertEqual(s.free,[(0,13)])
            self.assertEqual(s.arena.ctypes.data,pointer)

    def test_fragmentation_evicts_until_a_contiguous_span_fits(self):
        with SignalStoreBuilder(SpoolOptions(cache_samples=11,chunk_samples=3)) as writer:
            s=writer._storage
            a=s.append(np.arange(3,dtype=float));b=s.append(np.arange(3,dtype=float)+10);c=s.append(np.arange(3,dtype=float)+20)
            s.discard(b);coverage(self,s)
            d=s.append(np.arange(5,dtype=float)+30);coverage(self,s)
            self.assertIn(a,s.disk);np.testing.assert_array_equal(s.cache[c],[20,21,22])
            np.testing.assert_array_equal(s.cache[d],[30,31,32,33,34])
            np.testing.assert_array_equal(s.read(a),[0,1,2]);coverage(self,s)
            self.assertTrue(all(np.shares_memory(values,s.arena) for values in s.cache.values()))

    def test_spill_failure_preserves_cached_data_and_ownership(self):
        with SignalStoreBuilder(SpoolOptions(cache_samples=7,chunk_samples=7)) as writer:
            s=writer._storage;key=s.append(np.arange(7,dtype=float));before=s.ranges.copy()
            with patch('submediant.signal_spool._write_extent',side_effect=OSError('disk full')):
                with self.assertRaisesRegex(OSError,'disk full'): s.append(np.ones(1))
            self.assertEqual(s.ranges,before);np.testing.assert_array_equal(s.cache[key],np.arange(7));coverage(self,s)

    def test_multiple_outputs_and_public_copies_survive_repeated_reuse(self):
        for capacity in (5,7,11):
            with self.subTest(capacity=capacity):
                with SignalStoreBuilder(SpoolOptions(cache_samples=capacity,chunk_samples=7,read_samples=1)) as writer:
                    pointer=writer._storage.arena.ctypes.data
                    def blocks():
                        for start in (0,3,6):
                            values=np.arange(start,min(9,start+3),dtype=float)
                            yield {'a':values,'b':-values,'c':values*2}
                            coverage(self,writer._storage)
                    writer.add_blocks(('a','b','c'),blocks(),9)
                    public=writer['a'][:]
                    for i in range(15):
                        writer.add('scratch',np.arange(19,dtype=float)+i);writer.discard('scratch');coverage(self,writer._storage)
                    np.testing.assert_array_equal(public,np.arange(9))
                    np.testing.assert_array_equal(writer['b'][:],-np.arange(9))
                    np.testing.assert_array_equal(writer['c'][:],np.arange(9)*2)
                    self.assertEqual(writer._storage.arena.ctypes.data,pointer)
                    with self.assertRaises(ValueError): public.setflags(write=True)

    def test_partial_system_writes_are_completed_and_zero_writes_fail(self):
        original=Path.open
        class Writer:
            def __init__(self,stream,zero): self.stream,self.zero=stream,zero
            def __enter__(self): return self
            def __exit__(self,*args): self.stream.close()
            def write(self,payload): return 0 if self.zero else self.stream.write(payload[:3])
        for zero in (False,True):
            with self.subTest(zero=zero),tempfile.TemporaryDirectory() as directory:
                path=Path(directory)/'page.f64';values=np.arange(7,dtype=float)
                def opened(p,*args,**kwargs):
                    stream=original(p,*args,**kwargs)
                    return Writer(stream,zero) if p.suffix=='.partial' else stream
                with patch.object(Path,'open',opened):
                    if zero:
                        with self.assertRaisesRegex(ValueError,'Short'): _write_extent(path,values)
                    else: _write_extent(path,values)
                self.assertFalse(path.with_suffix('.partial').exists())
                if zero: self.assertFalse(path.exists())
                else: self.assertEqual(path.read_bytes(),values.tobytes())

    def test_partial_disk_reads_and_truncation_release_loading_span(self):
        original=Path.open
        class Reader:
            def __init__(self,stream): self.stream=stream
            def __enter__(self): return self
            def __exit__(self,*args): self.stream.close()
            def readinto(self,payload): return self.stream.readinto(payload[:3])
        for truncate in (False,True):
            with self.subTest(truncate=truncate),SignalStoreBuilder(SpoolOptions(cache_samples=7,chunk_samples=7)) as writer:
                s=writer._storage;key=s.append(np.arange(7,dtype=float));s.append(np.ones(7))
                if truncate: (s.directory/f'{key}.f64').write_bytes(b'broken')
                def opened(p,*args,**kwargs):
                    stream=original(p,*args,**kwargs)
                    return Reader(stream) if p.suffix=='.f64' and args and args[0]=='rb' else stream
                with patch.object(Path,'open',opened):
                    if truncate:
                        with self.assertRaisesRegex(ValueError,'Truncated'): s.read(key)
                        self.assertNotIn(key,s.cache)
                    else: np.testing.assert_array_equal(s.read(key),np.arange(7))
                coverage(self,s)
