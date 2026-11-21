"""Disk eviction, bounded reads and ownership of performance captures."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from submediant.signal_spool import SpoolOptions,SignalStoreBuilder


class SignalSpoolTests(unittest.TestCase):
    def test_global_cache_eviction_and_exact_readback(self):
        with SignalStoreBuilder(SpoolOptions(cache_samples=11,chunk_samples=7,read_samples=4)) as writer:
            writer.add('a',np.arange(29,dtype=float))
            writer.add('b',-np.arange(23,dtype=float))
            self.assertLessEqual(writer.resident_samples,11)
            directory=writer.directory
            self.assertTrue(list(directory.glob('*.f64')))
            store=writer.finish()
        with store:
            for key,size,sign in [('a',29,1),('b',23,-1)]:
                reader=store[key]
                for start in range(size):
                    np.testing.assert_array_equal(reader.read_slice(start,min(size,start+9)),sign*np.arange(size)[start:start+9])
                    self.assertLessEqual(store.resident_samples,11)
                sample=reader[:3]
                with self.assertRaises(ValueError): sample.setflags(write=True)
                with self.assertRaises(TypeError): np.asarray(reader)
        self.assertFalse(directory.exists())
        with self.assertRaisesRegex(ValueError,'closed'): reader[:1]

    def test_failure_removes_temporary_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            options=SpoolOptions(cache_samples=3,chunk_samples=3,read_samples=2,directory=Path(directory))
            with self.assertRaises(OSError):
                with SignalStoreBuilder(options) as writer:
                    with patch('submediant.signal_spool._write_extent',side_effect=OSError('disk full')):
                        writer.add('a',np.arange(7,dtype=float))
            self.assertEqual(list(Path(directory).iterdir()),[])

    def test_metadata_cap_and_invalid_options(self):
        for values in [dict(cache_samples=0),dict(chunk_samples=0),dict(read_samples=True),dict(cache_samples=30_000_001),dict(chunk_samples=1_000_001),dict(max_chunks=100_001)]:
            with self.subTest(values=values),self.assertRaises(ValueError): SpoolOptions(**values)
        with self.assertRaisesRegex(ValueError,'extent limit'):
            with SignalStoreBuilder(SpoolOptions(cache_samples=2,chunk_samples=2,max_chunks=2)) as writer:
                writer.add('a',np.arange(7,dtype=float))

    def test_cold_short_read_uses_only_requested_disk_bytes(self):
        from submediant.signal_spool import _Storage
        with SignalStoreBuilder(SpoolOptions(cache_samples=11,chunk_samples=7,read_samples=4)) as writer:
            writer.add('a',np.arange(29,dtype=float));store=writer.finish()
        with store:
            before=store.resident_samples
            with patch.object(_Storage,'read',side_effect=AssertionError('whole extent loaded')):
                np.testing.assert_array_equal(store['a'].read_slice(1,3),[1.,2.])
            self.assertEqual(before,store.resident_samples)
