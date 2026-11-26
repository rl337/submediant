"""Causal diagnostics distinguish spectral shape, timing and gain."""
import unittest
import numpy as np
from pyiv import get_injector
from submediant.bowed_resonance_diagnostics import ResonanceConfig,ResonanceAnalyzer

class ResonanceTests(unittest.TestCase):
    def setUp(self):
        self.a=get_injector(ResonanceConfig()).inject(ResonanceAnalyzer)
        self.t=np.arange(24000)/24000
    def test_gain_and_polarity_do_not_change_shape(self):
        x=.1*np.sin(2*np.pi*200*self.t)+.03*np.sin(2*np.pi*600*self.t)
        r=self.a.compare(x,-x*.3,(200.,200.),200.)
        self.assertLess(r['shapeErrorPercent'],1e-10)
        self.assertAlmostEqual(r['rawModelToReferenceRms'],.3)
    def test_fixed_frequency_excess_and_harmonic_support(self):
        x=.1*np.sin(2*np.pi*200*self.t);y=x+.08*np.sin(2*np.pi*2400*self.t)
        r=self.a.compare(x,y,(200.,200.),200.)
        self.assertGreater(r['shapeErrorPercent'],20)
        self.assertGreater(r['absolute']['modelShares'][13],r['absolute']['referenceShares'][13])
    def test_gain_change_event_not_mislabeled_as_shape(self):
        x=.1*np.sin(2*np.pi*200*self.t);y=x.copy();y[12000:]*=2
        rows=self.a.events(x,y,[(0,2400,'attack'),(4800,10000,'interior'),(15000,22000,'late')])
        self.assertLess(rows[0]['shapeErrorPercent'],1e-10)
        self.assertLess(rows[-1]['shapeErrorPercent'],1e-10)
        self.assertGreater(rows[-1]['fixedGainErrorPercent'],1)
    def test_harmonic_masks_share_paired_pitch_support(self):
        x=.1*np.sin(2*np.pi*200*self.t)+.03*np.sin(2*np.pi*600*self.t)
        r=self.a.compare(x,x,(198.,202.),200.)
        for h in r['harmonics']:
            if h['resolved']:self.assertAlmostEqual(h['referenceShare'],h['modelShare'])
        self.assertGreater(r['harmonics'][2]['referenceShare'],.05)
    def test_silence_and_config(self):
        with self.assertRaises(ValueError):self.a.compare(np.zeros(24000),np.ones(24000),(200.,200.),200.)
        class Marker(ResonanceAnalyzer):pass
        class Custom(ResonanceConfig):
            def get_resonance_analyzer_class(self):return Marker
        self.assertIsInstance(get_injector(Custom()).inject(ResonanceAnalyzer),Marker)

    def test_attack_local_texture_and_silent_model_window_stay_explicit(self):
        x=.1*np.sin(2*np.pi*200*self.t);y=x.copy();y[:2400]+=.1*np.sin(2*np.pi*1700*self.t[:2400])
        rows=self.a.events(x,y,[(0,2400,'attack'),(4800,21600,'interior')])
        self.assertGreater(rows[0]['shapeErrorPercent'],20)
        self.assertLess(rows[1]['shapeErrorPercent'],1e-10)
        y=x.copy();y[:2400]=0
        rows=self.a.events(x,y,[(0,2400,'attack')])
        self.assertIsNone(rows[0]['shapeErrorPercent'])
        self.assertAlmostEqual(rows[0]['fixedGainErrorPercent'],100)

    def test_harmonic_notch_follows_order_across_pitch(self):
        for f0 in (200.,350.):
            x=sum(.1/h*np.sin(2*np.pi*h*f0*self.t) for h in range(1,13))
            y=x-.1/8*np.sin(2*np.pi*8*f0*self.t)
            r=self.a.compare(x,y,(f0,f0),f0)
            self.assertLess(r['harmonics'][7]['deltaDb'],-50)
            self.assertLess(abs(r['harmonics'][6]['deltaDb']),1)
