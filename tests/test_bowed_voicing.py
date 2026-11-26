"""Harmonic balance distinguishes harmonic richness from off-grid tone energy."""
import unittest
import numpy as np
from submediant.bowed_voicing import BowedVoicingAnalyzer,VoicingOptions
class VoicingTests(unittest.TestCase):
    def test_harmonic_layer_and_separate_tone(self):
        a=BowedVoicingAnalyzer(VoicingOptions());t=np.arange(4096)/24000
        x=np.sin(2*np.pi*440*t);base=a.analyze(x,(440,440))
        rich=a.analyze(x+.5*np.sin(2*np.pi*880*t),(440,440))
        extra=a.analyze(x+.5*np.sin(2*np.pi*613*t),(440,440))
        self.assertLess(base['off_share'],.001);self.assertLess(rich['off_share'],.001)
        self.assertAlmostEqual(rich['harmonic_shares'][1],.2,places=2)
        self.assertGreater(extra['off_share'],.19)
    def test_resolution_silence_and_shape_reject(self):
        a=BowedVoicingAnalyzer(VoicingOptions())
        for x,bounds in ((np.zeros(4096),(440,440)),(np.ones(100),(440,440))):
            with self.assertRaises(ValueError):a.analyze(x,bounds)

    def test_overlap_keeps_total_coverage_but_marks_attribution(self):
        a=BowedVoicingAnalyzer(VoicingOptions());t=np.arange(4096)/24000
        r=a.analyze(np.sin(2*np.pi*440*t),(400,500))
        self.assertTrue(r['unresolved_harmonics'])
        self.assertAlmostEqual(r['first16_union_share']+r['higher_harmonic_exclusive_share']+r['off_share'],1)
    def test_modulation_is_off_harmonic_without_asserting_second_voice(self):
        a=BowedVoicingAnalyzer(VoicingOptions());t=np.arange(4096)/24000
        x=np.sin(2*np.pi*440*t)*(1+.5*np.cos(2*np.pi*100*t))
        r=a.analyze(x,(440,440))
        self.assertGreater(r['off_share'],.10)
        peaks=[p['hz'] for p in r['residual_peaks']]
        self.assertTrue(any(abs(p-340)<6 for p in peaks));self.assertTrue(any(abs(p-540)<6 for p in peaks))
    def test_analyzer_config_substitution(self):
        from pyiv import get_injector
        from scripts.bowed_voicing_study import VoicingConfig
        class Marker(BowedVoicingAnalyzer):pass
        class Custom(VoicingConfig):
            def get_voicing_analyzer_class(self):return Marker
        self.assertIsInstance(get_injector(Custom()).inject(BowedVoicingAnalyzer),Marker)
