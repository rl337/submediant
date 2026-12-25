"""WIND05 and RE01. Check exact arrivals, retained failures and injected controls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_jet_growth_trial import JetGrowthDesign, JetGrowthTrial
from submediant.luthier_jet_study import ATTACKS


class JetGrowthTests(unittest.TestCase):
    def test_replay_against_new_ramps(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['jet-growth-study','--output',str(a)]),0)
            self.assertEqual(main(['jet-growth-study','--baseline',str(a),'--output',str(b)]),0)
            result = json.loads(b.read_bytes())
            trial = get_injector(LuthierConfig()).inject(JetGrowthTrial)
            self.assertEqual(result, trial.compare(a.read_bytes()))
            self.assertEqual(result['verdicts'], dict(WIND05='verified', P67a='verified',
                                                       P67b='verified', RE01='refuted'))
            self.assertEqual(len(result['controls']),8)
            self.assertEqual(result['controls'][0]['through']['echo'],63)
            for g, expected in zip(result['groups'], (7.481272,6.653751,7.481272,5.653751),
                                   strict=True):
                self.assertAlmostEqual(g['current_ms'],expected,places=5)
                self.assertEqual(g['misses'],0)
                self.assertTrue(all(pair['predicted_ms'] > 0 for pair in g['leads']))
                if g['role']=='development':
                    self.assertAlmostEqual(g['previous_ms'],7.20105796)
                else:
                    self.assertEqual(g['leads'][0]['observed_ms'],0 if g['hiss'] else 1)
            before = json.loads(a.read_bytes())
            delay = before['calibration_transit_ms']
            cal = ATTACKS[0]
            self.assertAlmostEqual(trial.design.growth_ms(cal,cal,delay)+delay,cal.onset_ms)
            before['groups'][1]['cases'][0]['target']['onset_ms'] += 1
            with self.assertRaisesRegex(ValueError, 'replay mismatch'):
                trial.compare(json.dumps(before).encode())

    def test_bypass_cannot_establish_feedback(self):
        class Bypass(JetGrowthDesign):
            def through_drive(self, probe): return probe.bypass()

            def membrane(self, probe, coupled): return super().membrane(probe,False)

        class Control(LuthierConfig):
            def get_jet_growth_design_class(self): return Bypass

        trial = get_injector(Control()).inject(JetGrowthTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdicts'], dict(WIND05='refuted', P67a='verified',
                                                   P67b='refuted', RE01='inconclusive'))
