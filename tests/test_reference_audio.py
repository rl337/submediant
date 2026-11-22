"""Offline AIFF decoding and sample-rate conversion without a subprocess."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

from submediant.reference_audio import read_reference_audio


@unittest.skipUnless(importlib.util.find_spec('soundfile'),'Install .[research] for AIFF conversion checks')
class ReferenceAudioTests(unittest.TestCase):
    def test_aiff_stereo_downmix_resampling_and_repeatability(self):
        import soundfile as sf
        rate=44100;t=np.arange(rate)/rate
        source=np.column_stack((.3*np.sin(2*np.pi*1000*t),.1*np.sin(2*np.pi*1000*t)))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'reference.aif'
            sf.write(path,source,rate,format='AIFF',subtype='PCM_24')
            with patch('subprocess.run',side_effect=AssertionError('No external conversion process')):
                first,metadata=read_reference_audio(path)
                second,_=read_reference_audio(path)
        np.testing.assert_array_equal(first,second)
        self.assertEqual(first.shape,(24000,))
        self.assertEqual(metadata['source_rate'],44100)
        self.assertEqual(metadata['source_channels'],2)
        spectrum=np.abs(np.fft.rfft(first))
        self.assertEqual(int(np.argmax(spectrum)),1000)
        self.assertAlmostEqual(float(np.sqrt(np.mean(first[100:-100]**2))),.2/np.sqrt(2),delta=.001)

    def test_no_resampling_preserves_decoded_mono_samples(self):
        import soundfile as sf
        source=np.arange(-100,100,dtype=float)/32768
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'reference.aif'
            sf.write(path,source,24000,format='AIFF',subtype='PCM_16')
            actual,metadata=read_reference_audio(path)
        np.testing.assert_array_equal(actual,source)
        self.assertEqual(metadata['resample_up'],1)
        self.assertEqual(metadata['resample_down'],1)

    def test_invalid_channel_count_and_oversized_recording_rejected(self):
        import soundfile as sf
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'reference.wav'
            for samples,rate in ((np.zeros((10,3)),24000),(np.zeros(24001),24000)):
                with self.subTest(shape=samples.shape):
                    sf.write(path,samples,rate)
                    with self.assertRaises(ValueError): read_reference_audio(path,max_seconds=1)


if __name__=='__main__': unittest.main()
