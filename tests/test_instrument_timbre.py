"""Analytical and adversarial evidence for report-only timbre diagnostics."""
from dataclasses import replace
import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import wave
import numpy as np
from pyiv import get_injector
from submediant.instrument_timbre import InstrumentTimbreAnalyzer,TimbreOptions,TimbreAnalysisConfig


class InstrumentTimbreTests(unittest.TestCase):
    def setUp(self):
        self.analyzer=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer)
        self.t=np.arange(24000)/24000

    def tone(self,hz=400,slope=-30,level=.1):
        return level*10**(slope*self.t/20)*np.sin(2*np.pi*hz*self.t)

    def measure(self,x,ratios=(1,2),f0=400):
        return self.analyzer.analyze(x,sample_rate=24000,fundamental_hz=f0,partial_ratios=ratios).report()

    def test_analytical_power_db_decay_and_unequal_partials(self):
        result=self.measure(self.tone()+self.tone(800,-60,.07))
        for partial,expected in zip(result['partials'],(-30,-60)):
            self.assertEqual(partial['status'],'band-energy-only')
            self.assertEqual(partial['decay']['status'],'ok')
            self.assertAlmostEqual(partial['decay']['slopeDbPerSecond'],expected,delta=.1)
            self.assertGreater(partial['decay']['rSquared'],.999)

    def test_constant_rms_brightness_and_gain_invariance(self):
        low=self.tone();bright=self.tone(2400)
        bright*=np.linalg.norm(low)/np.linalg.norm(bright)
        a=self.measure(low);b=self.measure(bright);quiet=self.measure(low*.01)
        self.assertGreater(b['brightness'][0]['centroidHz'],a['brightness'][0]['centroidHz']+1500)
        self.assertGreater(b['brightness'][0]['above4F0Share'],.99)
        self.assertLess(a['brightness'][0]['above4F0Share'],.001)
        self.assertAlmostEqual(a['brightness'][0]['centroidHz'],quiet['brightness'][0]['centroidHz'])
        self.assertAlmostEqual(a['partials'][0]['decay']['slopeDbPerSecond'],quiet['partials'][0]['decay']['slopeDbPerSecond'])

    def test_inharmonic_targets_and_unresolved_neighbors(self):
        result=self.measure(self.tone()+self.tone(1100,-50),ratios=(1,2.75))
        self.assertEqual(result['partials'][1]['centerHz'],1100)
        self.assertAlmostEqual(result['partials'][1]['decay']['slopeDbPerSecond'],-50,delta=.1)
        unresolved=self.measure(self.tone(),ratios=(1,1.1))
        self.assertTrue(all(p['status']=='unavailable' for p in unresolved['partials']))

    def test_missing_band_nyquist_short_silence_and_unpitched(self):
        result=self.measure(self.tone(),ratios=(1,3,30))
        self.assertIn('presence',result['partials'][1]['reason'])
        self.assertIn('Nyquist',result['partials'][2]['reason'])
        short=self.measure(self.tone()[:100])
        self.assertEqual(short['brightness'][0]['status'],'unavailable')
        self.assertTrue(all(p['status']=='unavailable' for p in short['partials']))
        silent=self.measure(np.zeros(24000))
        self.assertEqual(silent['attack']['status'],'unavailable')
        unpitched=self.analyzer.analyze(self.tone(),sample_rate=24000).report()
        self.assertEqual(unpitched['partials'],[])
        self.assertIsNone(unpitched['brightness'][0]['centroidOverF0'])
        json.dumps(silent,allow_nan=False)

    def test_delayed_attack_and_secondary_rise(self):
        delayed=np.r_[np.zeros(1200),self.tone()[:-1200]]
        result=self.measure(delayed)
        self.assertAlmostEqual(result['attack']['peakCenterSeconds'],.0525)
        # Smaller re-excitation after a pronounced decay; global first peak stays first.
        x=self.tone(slope=-60);x[7200:]+=self.tone(slope=-60,level=.05)[:-7200]
        decay=self.measure(x)['partials'][0]['decay']
        self.assertEqual(decay['status'],'unavailable')
        self.assertTrue(decay['riseWithinFittedSegment'])

    def test_exact_minimum_span_at_different_offsets_and_renewal_after_gap(self):
        from submediant.instrument_timbre import decay_summary
        o=TimbreOptions();segment=10**(-100*np.arange(9)*.01/10)
        for offset in (0,1,7,31,81):
            power=np.r_[np.zeros(offset),segment,np.zeros(5),segment*.5]
            result,_,_=decay_summary(power,1,o)
            self.assertEqual(result['status'],'ok')
            self.assertEqual(result['frames'],9)
            self.assertAlmostEqual(result['slopeDbPerSecond'],-100)
            self.assertTrue(result['renewedEnergyAfterCutoff'])

    def test_steady_and_noise_bands_are_not_physical_decay_claims(self):
        self.assertIsNone(self.measure(self.tone(slope=0))['partials'][0]['decay'].get('slopeDbPerSecond'))
        noise=np.random.default_rng(7).normal(0,.02,24000)
        for partial in self.measure(noise)['partials']:
            self.assertIn(partial['status'],('unavailable','band-energy-only'))

    def test_validation_bounds_and_immutable_result(self):
        for values in (np.zeros((1000,2)),np.zeros(240001),np.array([float('nan')]),np.array([1.1]),np.array([1e308]),np.array([1],dtype=int)):
            with self.subTest(shape=values.shape),self.assertRaises(ValueError):self.measure(values)
        with self.assertRaises(ValueError):self.analyzer.analyze(self.tone(),sample_rate=48000)
        with self.assertRaises(ValueError):self.measure(self.tone(),ratios=tuple(range(1,26)))
        with self.assertRaises(ValueError):self.analyzer.compare(self.tone(),self.tone()[:-1],sample_rate=24000)
        result=self.analyzer.analyze(self.tone(),sample_rate=24000)
        data=result.report();data['brightness'].clear()
        self.assertEqual(len(result.report()['brightness']),2)

    def test_injection_and_automatic_modeler_report_without_extra_renders(self):
        from submediant.bar_auto_modeler import AutoModelerConfig,BarAutoModeler
        from submediant.struck_bar_response import EffectiveMode,StruckBarResponse
        calls=[]
        class Recording(InstrumentTimbreAnalyzer):
            def compare_render(self,*args,**kwargs):calls.append(1);return super().compare_render(*args,**kwargs)
        class Custom(AutoModelerConfig):
            def get_timbre_analyzer_class(self):return Recording
            def get_timbre_options(self):return replace(TimbreOptions(),hop_frames=480)
        modeler=get_injector(Custom()).inject(BarAutoModeler)
        response=StruckBarResponse((EffectiveMode(400,.1,.5),EffectiveMode(1600,.03,.2)),.0001,'synthetic')
        samples=modeler.renderer.render(response).samples
        reference=np.zeros(48000);reference[:len(samples)]=samples
        with patch.object(modeler.renderer,'render',wraps=modeler.renderer.render) as render:
            row=modeler.metrics(response,reference,400)
            self.assertEqual(render.call_count,1)
        self.assertEqual(calls,[1]);self.assertAlmostEqual(row['loss'],0,places=12)
        self.assertEqual(row['timbre']['reference']['options']['hop_frames'],480)
        self.assertEqual(row['timbre']['predictedMinusReference']['brightness'][0]['centroidHz'],0)

    def test_shared_command_and_exclusive_report(self):
        from scripts.instrument_timbre_study import main
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/'tone.wav';output=Path(directory)/'report.json'
            with wave.open(str(source),'wb') as stream:
                stream.setnchannels(1);stream.setsampwidth(2);stream.setframerate(24000)
                stream.writeframes((self.tone()*32767).astype('<i2').tobytes())
            args=['compare',str(source),str(source),'--output',str(output),'--f0','400','--partials','1','2']
            main(args);result=json.loads(output.read_text())
            self.assertEqual(result['predictedMinusReference']['brightness'][0]['centroidHz'],0)
            with self.assertRaises(FileExistsError):
                # Existing report is protected by the command's preflight.
                from scripts.instrument_timbre_study import write_new
                write_new(output,{})

    def test_ukulele_report_keeps_identical_pair_loss_zero(self):
        from scripts.ukulele_fit_study import services,measurements
        from submediant.ukulele_profile import load_ukulele_profile
        renderer,features=services();profile=load_ukulele_profile();f0=440*2**((60-69)/12)
        samples=features.observe(renderer.render(profile,60,f0))
        hits={60:(samples,dict(f0=f0),features.measure(samples,f0))}
        report=measurements(profile,hits,renderer,features)
        self.assertEqual(report['meanLoss'],0)
        self.assertEqual(report['rows'][0]['timbre']['predictedMinusReference']['brightness'][0]['centroidHz'],0)


if __name__=='__main__':unittest.main()
