"""Energy shares conserve power, expose timbre changes, and ignore file read chunks."""
from dataclasses import replace
from pathlib import Path
import json,tempfile,unittest,wave
import numpy as np
from submediant.spectral_energy import *


def save(path,values,rate=RATE):
    values=np.asarray(values,dtype='<i2');channels=values.shape[1] if values.ndim==2 else 1
    with wave.open(str(path),'wb') as f:f.setparams((channels,2,rate,0,'NONE','not compressed'));f.writeframes(values.tobytes())


class SpectralEnergyTests(unittest.TestCase):
    def analyze(self,values,options=None):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'source.wav';save(path,values)
            return BandEnergyAnalyzer(options or BandAnalysisOptions()).analyze_wav(path)
    def test_eleven_band_partition_and_parseval(self):
        o=BandAnalysisOptions();weights=partition(o)
        self.assertEqual(weights.shape,(11,1025));np.testing.assert_allclose(weights.sum(0),1,atol=1e-15,rtol=0)
        x=np.rint(np.sin(2*np.pi*720*np.arange(24000)/RATE)*12000).astype('<i2')
        a=self.analyze(x);i=20;center=i*o.hop_frames;n=o.window_frames;window=x[center-n//2:center+n//2].astype(float)/32768
        window-=window.mean();w=np.hanning(n);expected=np.dot(window*w,window*w)/np.dot(w,w)
        self.assertAlmostEqual(float(a.band_power[i].sum()),expected,places=14)
        self.assertEqual(int(np.argmax(a.composition_share)),4)
        self.assertAlmostEqual(float(a.composition_share.sum()),1,places=14)
        with self.assertRaises(ValueError):a.band_power.setflags(write=True)
    def test_equal_loudness_different_harmonic_balance_changes_shares(self):
        t=np.arange(24000)/RATE;low=.5*np.sin(2*np.pi*180*t);mixed=.5/np.sqrt(2)*(np.sin(2*np.pi*180*t)+np.sin(2*np.pi*1440*t))
        a=self.analyze(np.rint(np.r_[low,mixed]*32767).astype('<i2'))
        before=a.band_power[40:90].mean(0);after=a.band_power[140:190].mean(0)
        self.assertLess(abs(before.sum()-after.sum()),.0001)
        before/=before.sum();after/=after.sum()
        self.assertGreater(before[2]-after[2],.4);self.assertGreater(after[5]-before[5],.4)
    def test_stereo_averages_power_without_phase_cancellation(self):
        x=np.rint(np.sin(2*np.pi*720*np.arange(6000)/RATE)*10000).astype('<i2')
        mono=self.analyze(x);stereo=self.analyze(np.column_stack((x,-x)))
        np.testing.assert_allclose(mono.band_power,stereo.band_power,atol=1e-15,rtol=0)
    def test_read_partition_does_not_change_results_or_identity(self):
        x=np.arange(6037,dtype=np.int16)*3
        a=self.analyze(x)
        b=self.analyze(x,replace(BandAnalysisOptions(),read_frames=37))
        np.testing.assert_array_equal(a.band_power,b.band_power);np.testing.assert_array_equal(a.mean_power_spectrum,b.mean_power_spectrum)
        self.assertEqual(a.analysis_id,b.analysis_id)
    def test_gain_crossing_display_gate_preserves_composition(self):
        x=np.rint(np.sin(2*np.pi*180*np.arange(12000)/RATE)*250).astype('<i2')
        options=replace(BandAnalysisOptions(),quiet_dbfs=-30)
        loud=self.analyze(x*16,options);quiet=self.analyze(x,options)
        self.assertTrue(loud.active.any());self.assertFalse(quiet.active.any())
        np.testing.assert_allclose(loud.composition_share,quiet.composition_share,atol=2e-15,rtol=0)
        self.assertTrue(all(row['shares'] is None for row in quiet.report()['timeline']))
    def test_silence_short_input_and_boundary_impulses(self):
        silent=self.analyze(np.zeros(31,dtype='<i2'));self.assertIsNone(silent.composition_share)
        self.assertEqual(silent.report()['timeline'],[dict(seconds=0.,shares=None)])
        self.assertNotIn('NaN',json.dumps(silent.report(),allow_nan=False))
        shares=[]
        for pos in (0,1999):
            x=np.zeros(2000,dtype='<i2');x[pos]=12000;a=self.analyze(x)
            self.assertTrue(np.isfinite(a.band_power).all());self.assertAlmostEqual(a.composition_share.sum(),1)
            shares.append(a.composition_share)
        self.assertLess(float(np.max(abs(shares[0]-shares[1]))),.005)
    def test_common_rate_invalid_options_and_interval_fail(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'different.wav';save(path,np.ones(200,dtype='<i2'),48000)
            with self.assertRaisesRegex(ValueError,'24 kHz'):BandEnergyAnalyzer(BandAnalysisOptions()).analyze_wav(path)
            save(path,np.ones(200,dtype='<i2'))
            with self.assertRaises(ValueError):BandEnergyAnalyzer(BandAnalysisOptions()).analyze_wav(path,duration_seconds=1)
        for changes in (dict(centers_hz=(0,100)),dict(centers_hz=(100,90)),dict(window_frames=1000),dict(hop_frames=2048),dict(quiet_dbfs=float('nan'))):
            with self.subTest(changes=changes),self.assertRaises(ValueError):replace(BandAnalysisOptions(),**changes)

    def test_real_injected_analyzer_and_options_are_used(self):
        from pyiv import get_injector
        class Probe(BandEnergyAnalyzer):
            implementation_id='test.spectral-analyzer'
            calls=0
            def analyze_wav(self,*args,**kwargs):
                type(self).calls+=1;return super().analyze_wav(*args,**kwargs)
        class Config(BandAnalysisConfig):
            def get_options(self):return replace(BandAnalysisOptions(),read_frames=37)
            def get_analyzer_class(self):return Probe
        analyzer=get_injector(Config()).inject(BandEnergyAnalyzer)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'probe.wav';save(path,np.arange(400,dtype='<i2'))
            result=analyzer.analyze_wav(path)
        self.assertEqual(Probe.calls,1);self.assertEqual(analyzer.options.read_frames,37)
        self.assertEqual(result.report()['implementationId'],'test.spectral-analyzer')

    def test_maximum_hop_covers_tail_and_display_protocol_is_recorded(self):
        x=np.zeros(2000,dtype='<i2');x[-1]=12000
        a=self.analyze(x,replace(BandAnalysisOptions(),hop_frames=1024))
        self.assertIsNotNone(a.composition_share)
        self.assertAlmostEqual(float(a.composition_share.sum()),1)
        display=a.report(.1)['displayAggregation']
        self.assertEqual(display['windowsPerBin'],2)
        self.assertAlmostEqual(display['effectiveSeconds'],2048/RATE)

    def test_composition_weights_energy_instead_of_averaging_percentages(self):
        o=BandAnalysisOptions();powers=np.zeros((2,11));powers[0,0]=1;powers[1,1]=9
        a=SpectralEnergyAnalysis(o,'a'*64,'synthetic.wav',0,480,1,powers,np.ones(1025))
        np.testing.assert_allclose(a.composition_share[:2],[.1,.9])
        np.testing.assert_allclose(a.report(.02)['timeline'][0]['shares'][:2],[.1,.9])

    def test_interval_truncation_and_record_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'source.wav';x=np.arange(2000,dtype='<i2');save(path,x)
            a=BandEnergyAnalyzer(BandAnalysisOptions()).analyze_wav(path,start_seconds=500/RATE,duration_seconds=1000/RATE)
            b=self.analyze(x[500:1500]);np.testing.assert_array_equal(a.band_power,b.band_power)
            with self.assertRaisesRegex(ValueError,'record limit'):
                BandEnergyAnalyzer(replace(BandAnalysisOptions(),max_windows=1)).analyze_wav(path)
            raw=path.read_bytes();path.write_bytes(raw[:-100])
            with self.assertRaisesRegex(ValueError,'Truncated'):
                BandEnergyAnalyzer(BandAnalysisOptions()).analyze_wav(path)
