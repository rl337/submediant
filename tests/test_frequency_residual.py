"""Paired frequency ablation, energy accounting and residual sonification."""
import unittest
import numpy as np
from submediant.frequency_residual import FrequencyResidualAnalyzer,FrequencyResidualOptions
class FrequencyResidualTests(unittest.TestCase):
    def setUp(self):
        self.a=FrequencyResidualAnalyzer(FrequencyResidualOptions());self.t=np.arange(24000)/24000
        self.notes=[dict(index=0,start_frame=0,duration_frames=24000)]
    def prepared(self,x,y):
        r=self.a.transform(x);m=self.a.transform(y);w,s=self.a.weights(r,self.notes,len(x));return r,m,w
    def test_reconstruction_and_phase_insensitivity(self):
        x=np.sin(2*np.pi*440*self.t)
        r,m,w=self.prepared(x,-x)
        np.testing.assert_allclose(self.a.restore(r,len(x)),x,atol=1e-14,rtol=0)
        score=self.a.score(r,m,np.ones(len(self.a.freq)),w)
        self.assertEqual(score['normalized_error_percent'],0)
        missing,excess=self.a.residuals(r,m)
        self.assertFalse(np.any(missing));self.assertFalse(np.any(excess))
    def test_frequency_removal_and_complementary_error_energy(self):
        x=np.sin(2*np.pi*440*self.t)+.5*np.sin(2*np.pi*3000*self.t)
        y=np.sin(2*np.pi*440*self.t)+.1*np.sin(2*np.pi*3000*self.t)
        r,m,w=self.prepared(x,y);lp,hp=self.a.cutoff(1500)
        np.testing.assert_allclose(lp*lp+hp*hp,1,atol=4e-16)
        all_=self.a.score(r,m,np.ones(len(lp)),w);low=self.a.score(r,m,lp,w);high=self.a.score(r,m,hp,w)
        self.assertLess(low['normalized_error_percent'],.01)
        self.assertGreater(high['normalized_error_percent'],75)
        self.assertAlmostEqual(low['squared_error']+high['squared_error'],all_['squared_error'],places=13)
        self.assertAlmostEqual(low['reference_retained_fraction']+high['reference_retained_fraction'],1,places=13)
    def test_residual_missing_excess_and_same_gain(self):
        x=np.sin(2*np.pi*440*self.t)+.5*np.sin(2*np.pi*3000*self.t)
        y=np.sin(2*np.pi*440*self.t)+.1*np.sin(2*np.pi*3000*self.t)
        r,m,w=self.prepared(x,y);missing,excess=self.a.residuals(r,m)
        audio=self.a.restore(missing,len(x));spectrum=abs(np.fft.rfft(audio[4096:-4096]))
        peak=np.fft.rfftfreq(len(audio[4096:-4096]),1/24000)[np.argmax(spectrum)]
        self.assertLess(abs(peak-3000),2)
        self.assertGreater(np.linalg.norm(missing),100*np.linalg.norm(excess))
        score=self.a.score(r,m,np.ones(len(self.a.freq)),w)
        self.assertAlmostEqual(score['missing_squared_error']+score['excess_squared_error'],score['squared_error'])
    def test_low_energy_and_insufficient_note_support(self):
        x=np.sin(2*np.pi*440*self.t);r,m,w=self.prepared(x,x*.8)
        _,hp=self.a.cutoff(8000);s=self.a.score(r,m,hp,w)
        self.assertIsNone(s['normalized_error_percent']);self.assertLess(s['reference_retained_fraction'],.01)
        with self.assertRaises(ValueError):self.a.weights(r,[dict(index=0,start_frame=0,duration_frames=100)],len(x))
        with self.assertRaises(ValueError):self.a.transform(np.full(4096,np.nan))
    def test_model_only_band_is_visible_despite_unavailable_ratio(self):
        x=np.sin(2*np.pi*440*self.t);y=x+.3*np.sin(2*np.pi*6000*self.t)
        r,m,w=self.prepared(x,y);_,hp=self.a.cutoff(4000);score=self.a.score(r,m,hp,w)
        self.assertIsNone(score['normalized_error_percent']);self.assertGreater(score['excess_squared_error'],.08)
    def test_gain_whole_phrase_and_silent_short_rejection(self):
        x=np.sin(2*np.pi*440*self.t);r=self.a.transform(x);m=self.a.transform(.8*x)
        a=self.a.score(r,m,np.ones(len(self.a.freq)),self.a.whole_weights(r))
        self.assertAlmostEqual(a['normalized_error_percent'],20)
        b=self.a.score(r*2,m*2,np.ones(len(self.a.freq)),self.a.whole_weights(r*2))
        self.assertAlmostEqual(a['normalized_error_percent'],b['normalized_error_percent'])
        np.testing.assert_array_equal(self.a.restore(r,len(x)),self.a.restore(r,len(x)))
        with self.assertRaises(ValueError):self.a.transform(np.ones(100))
        with self.assertRaises(ValueError):self.a.whole_weights(self.a.transform(np.zeros(24000)))
    def test_actual_config_substitution_and_band_complement(self):
        from pyiv import get_injector
        from scripts.frequency_residual_study import FrequencyResidualConfig
        class Marker(FrequencyResidualAnalyzer):pass
        class Custom(FrequencyResidualConfig):
            def get_frequency_residual_analyzer_class(self):return Marker
        self.assertIsInstance(get_injector(Custom()).inject(FrequencyResidualAnalyzer),Marker)
        kept,removed=self.a.bandpass(1900,3400)
        np.testing.assert_allclose(kept*kept+removed*removed,1,atol=4e-16)
