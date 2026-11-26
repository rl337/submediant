"""Coverage accounting and shared-interval interpretation for retrospective audits."""
from pathlib import Path
import tempfile
import unittest
import numpy as np
from pyiv import get_injector
from submediant.instrument_timbre import InstrumentTimbreAnalyzer,TimbreOptions,TimbreAnalysisConfig
from scripts.mallet_timbre_backfill import summary,shared_decay_sensitivity,annotate,run


class MalletTimbreBackfillTests(unittest.TestCase):
    def setUp(self):
        t=np.arange(24000)/24000
        a=.1*10**(-100*t/20)*np.sin(2*np.pi*400*t)
        b=.1*10**(-50*t/20)*np.sin(2*np.pi*400*t)
        analyzer=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer)
        self.pair=analyzer.compare(a,b,sample_rate=24000,fundamental_hz=400,partial_ratios=(1,2))

    def test_fixed_window_recovers_known_slopes_and_retains_missing_bands(self):
        result=shared_decay_sensitivity(self.pair)
        self.assertEqual(result['bands'][0]['status'],'ok')
        self.assertAlmostEqual(result['bands'][0]['reference']['slopeDbPerSecond'],-100,delta=.1)
        self.assertAlmostEqual(result['bands'][0]['predicted']['slopeDbPerSecond'],-50,delta=.1)
        self.assertEqual(result['bands'][1]['status'],'unavailable')

    def test_coverage_denominators_do_not_treat_missing_as_zero_error(self):
        row=dict(family='marimba',condition='synthetic',timbre=self.pair)
        result=summary([row])['marimba/synthetic']
        self.assertEqual(result['decaySlopeDeltaDbPerSecond']['requested'],2)
        self.assertEqual(result['decaySlopeDeltaDbPerSecond']['available'],1)
        self.assertAlmostEqual(result['decaySlopeDeltaDbPerSecond']['median'],50,delta=.1)
        self.assertIsNone(result['decayByBand'][1]['deltaSlope']['median'])

    def test_out_of_band_native_center_is_flagged_without_retuning(self):
        row=dict(timbre=self.pair,pitchErrorCents=1200)
        annotate([row]);first=row['frequencyAttribution'][0]
        self.assertFalse(first['inside']);self.assertEqual(first['declaredNativeCenterHz'],800)
        self.assertEqual(self.pair['predicted']['fundamentalHz'],400)

    def test_existing_evidence_is_rejected_before_reading_corpus(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError,'already exists'):run(Path(directory))


if __name__=='__main__':unittest.main()
