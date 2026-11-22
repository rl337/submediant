"""Array analysis uses the same eleven-band protocol as exact decoded WAV PCM."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from submediant.spectral_energy import BandAnalysisOptions,BandEnergyAnalyzer
from test_spectral_energy import save


class SpectralSamplesTests(unittest.TestCase):
    def test_array_and_wav_powers_are_exact_including_final_boundary(self):
        for channels in (1,2):
            with self.subTest(channels=channels),tempfile.TemporaryDirectory() as directory:
                values=((np.arange(6037,dtype=np.int16)*3)%30000).astype('<i2')
                if channels==2: values=np.column_stack((values,-values))
                path=Path(directory)/'fixture.wav';save(path,values)
                analyzer=BandEnergyAnalyzer(BandAnalysisOptions())
                wav=analyzer.analyze_wav(path)
                array=analyzer.analyze_samples(values.astype(float)/32768,sample_rate=24000)
                np.testing.assert_array_equal(wav.band_power,array.band_power)
                np.testing.assert_array_equal(wav.mean_power_spectrum,array.mean_power_spectrum)
                np.testing.assert_array_equal(wav.composition_share,array.composition_share)
                with self.assertRaises(ValueError): array.band_power.setflags(write=True)

    def test_power_aggregation_quiet_gating_and_stereo(self):
        options=replace(BandAnalysisOptions(),quiet_dbfs=-30)
        analyzer=BandEnergyAnalyzer(options);t=np.arange(12000)/24000
        x=np.r_[.3*np.sin(2*np.pi*180*t),.003*np.sin(2*np.pi*1440*t)]
        a=analyzer.analyze_samples(x,sample_rate=24000)
        b=analyzer.analyze_samples(np.column_stack((x,-x)),sample_rate=24000)
        np.testing.assert_allclose(a.band_power,b.band_power,atol=3e-17,rtol=0)
        self.assertGreater(a.composition_share[2],.9)
        active=a.band_power.sum(1)>0
        mean=(a.band_power[active]/a.band_power[active].sum(1)[:,None]).mean(0)
        self.assertGreater(a.composition_share[2]-mean[2],.3)
        scaled=analyzer.analyze_samples(x*.01,sample_rate=24000)
        np.testing.assert_allclose(a.composition_share,scaled.composition_share,atol=1e-14,rtol=0)
        self.assertFalse(scaled.active.any())

    def test_silence_dc_short_and_source_encoding(self):
        analyzer=BandEnergyAnalyzer(BandAnalysisOptions())
        self.assertIsNone(analyzer.analyze_samples(np.zeros(31),sample_rate=24000).composition_share)
        # DC is removed within full windows; padded clip boundaries are steps.
        dc=analyzer.analyze_samples(np.full(12000,.5),sample_rate=24000)
        np.testing.assert_array_equal(dc.band_power[10:-10],0)
        plus=analyzer.analyze_samples(np.zeros(31),sample_rate=24000)
        minus=analyzer.analyze_samples(-np.zeros(31),sample_rate=24000)
        self.assertNotEqual(plus.source_sha256,minus.source_sha256)
        self.assertIn('signed-zero-preserved',plus.report()['sourceEncoding'])

    def test_invalid_or_oversized_arrays_fail_before_metadata_allocation(self):
        analyzer=BandEnergyAnalyzer(replace(BandAnalysisOptions(),max_windows=1))
        for x,rate in ((np.zeros(241),24000),(np.zeros((20,3)),24000),
                       (np.array([float('nan')]),24000),(np.zeros(0),24000),
                       (np.zeros(12),48000),(np.zeros(12,dtype=int),24000)):
            with self.subTest(shape=x.shape,rate=rate),patch('submediant.spectral_energy.np.empty',side_effect=AssertionError('metadata allocated')):
                with self.assertRaises(ValueError): analyzer.analyze_samples(x,sample_rate=rate)


if __name__=='__main__': unittest.main()
