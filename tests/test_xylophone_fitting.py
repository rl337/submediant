"""Optimizer boundary, split discipline and meaningful rendered feature checks."""
from dataclasses import replace
import json
import unittest
import numpy as np
from submediant.instrument_description import InstrumentDescription
from submediant.xylophone_compiler import XylophoneCompiler,EffectiveBarProfile
from submediant.xylophone_runtime import XylophoneAudio,BarStrike
from submediant.xylophone_fitting import CalibrationHit,acoustic_features,fit_profiles
from test_instrument_description import description
from submediant.spectral_energy import BandAnalysisOptions,BandEnergyAnalyzer


class XylophoneFittingTests(unittest.TestCase):
    def setUp(self): self.analyzer=BandEnergyAnalyzer(BandAnalysisOptions())
    def test_rendered_features_are_level_invariant_and_reject_silence(self):
        wave=np.sin(2*np.pi*523.25*np.arange(12000)/24000)*np.exp(-np.arange(12000)/1200)
        np.testing.assert_allclose(acoustic_features(wave,self.analyzer),acoustic_features(wave*.1,self.analyzer),atol=1e-12)
        with self.assertRaises(ValueError): acoustic_features(np.zeros(12000),self.analyzer)

    def test_finer_band_shares_resolve_equal_energy_inside_old_low_band(self):
        t=np.arange(12000)/24000
        low=.2*np.sin(2*np.pi*120*t);high=.2*np.sin(2*np.pi*600*t)
        self.assertAlmostEqual(float(np.dot(low,low)),float(np.dot(high,high)),places=10)
        a=self.analyzer.analyze_samples(low,sample_rate=24000).composition_share
        b=self.analyzer.analyze_samples(high,sample_rate=24000).composition_share
        # Both tones lie inside the old 0–700 Hz bucket; the shared bank resolves them.
        residual_pp=100*(b-a)
        self.assertLess(residual_pp[1],-30)  # 90 Hz-centered share
        self.assertGreater(residual_pp[4],50)  # 720 Hz-centered share
        self.assertAlmostEqual(float(residual_pp.sum()),0,places=10)

    def test_actual_optimizer_selects_a_profile_and_records_disjoint_pitch_splits(self):
        data=description();template=data['bars'][0]
        data['bars']=[dict(template,id=f'bar-{p}',pitch=p) for p in range(72,84)]
        data['relations']=[dict(kind='struck',source=m,target=b['id']) for m in data['mallets'] for b in data['bars']]
        spec=InstrumentDescription.parse(json.dumps(data))
        profile=replace(EffectiveBarProfile(),ratios=(1.,4.,10.,16.))
        model=XylophoneCompiler().compile(spec,profile,policy='pitch-anchored-prior')
        hits=[]
        for pitch in range(72,84):
            event=BarStrike('fixture',0,f'bar-{pitch}',.6,.37,'hard')
            wave=XylophoneAudio(model).process((event,),{},12000).outputs['out']
            hits.append(CalibrationHit(pitch,tuple(wave)))
        class Probe(BandEnergyAnalyzer):
            calls=0
            def analyze_samples(self,*args,**kwargs):
                self.calls+=1;return super().analyze_samples(*args,**kwargs)
        analyzer=Probe(BandAnalysisOptions())
        fitted,report=fit_profiles(spec,hits,(('synthetic-test-fixture','a'*64,'authored-test-data'),),analyzer=analyzer,max_evaluations=1)
        self.assertGreater(analyzer.calls,12)
        self.assertEqual(len(report['candidates']),6)
        self.assertEqual(len(set(fitted.train_pitches+fitted.validation_pitches+fitted.test_pitches)),12)
        self.assertLess(report['heldout_log_energy_mse'],.02)
        self.assertAlmostEqual(report['baseline_heldout_log_energy_mse'],0,places=10)
        self.assertEqual(fitted.status,'audio-only-fit')
        self.assertEqual(set(report['heldout_absolute_rms_error_db']),set(fitted.test_pitches))
        self.assertEqual(len(report['feature_order']),17)
        for shares in report['band_shares']['rendered'].values():
            self.assertEqual(len(shares),11);self.assertAlmostEqual(sum(shares),1)
        for residuals in report['band_shares']['residual_pp'].values():
            self.assertAlmostEqual(sum(residuals),0,places=10)
        json.dumps(report,allow_nan=False)


if __name__=='__main__': unittest.main()
