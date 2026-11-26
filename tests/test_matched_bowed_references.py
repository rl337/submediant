import unittest
import numpy as np
from pyiv import get_injector
from submediant.matched_bowed_references import MatchedReferenceAnalyzer,MatchedReferenceConfig,share_distance
from submediant.bowed_resonance_diagnostics import ResonanceAnalyzer

class MatchedReferenceTests(unittest.TestCase):
    def test_symmetric_bounded_distance(self):
        self.assertEqual(share_distance([1,0],[0,1]),100)
        self.assertEqual(share_distance([.5,.5],[.5,.5]),0)
        self.assertEqual(share_distance([.3,.7],[.8,.2]),share_distance([.8,.2],[.3,.7]))
    def test_tuning_vibrato_and_broadband_control(self):
        inj=get_injector(MatchedReferenceConfig());a=inj.inject(MatchedReferenceAnalyzer);r=inj.inject(ResonanceAnalyzer);t=np.arange(24000)/24000
        def wave(f,vibrato=False):
            instantaneous=f*(1+.004*np.sin(2*np.pi*5*t)) if vibrato else np.full(len(t),f)
            phase=2*np.pi*np.cumsum(instantaneous)/24000
            return sum(.08/h*np.sin(h*phase) for h in range(1,13))
        x=wave(220);y=wave(222,True)
        px=r.mean_spectrum(x);py=r.mean_spectrum(y);spectra=dict(iowa=px,tinysol=py,modelIowa=px,modelTinysol=py)
        result=a.compare(spectra,dict(iowa=220.,tinysol=222.),dict(iowa=(220.,220.),tinysol=(221.,223.)))
        self.assertLess(result['harmonicShareDistance']['referenceReference'],3)
        for v in result['vectors'].values():self.assertAlmostEqual(sum(v),1)
        rng=np.random.default_rng(7);noisy=r.mean_spectrum(y+.03*rng.standard_normal(len(y)))
        added=a.compare(dict(spectra,tinysol=noisy),dict(iowa=220.,tinysol=222.),dict(iowa=(220.,220.),tinysol=(221.,223.)))
        self.assertGreater(added['harmonicShareDistance']['referenceReference'],result['harmonicShareDistance']['referenceReference']+10)
        self.assertGreater(added['coverage']['tinysol']['complementShare'],result['coverage']['tinysol']['complementShare'])
    def test_config_substitution(self):
        class Marker(MatchedReferenceAnalyzer):pass
        class Custom(MatchedReferenceConfig):
            def get_matched_reference_analyzer_class(self):return Marker
        self.assertIsInstance(get_injector(Custom()).inject(MatchedReferenceAnalyzer),Marker)
