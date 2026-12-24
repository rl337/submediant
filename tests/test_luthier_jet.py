"""AIR02 reference identity, millisecond units and alternate transit controls."""
import json
import unittest

from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_jet_study import ATTACKS
from submediant.luthier_jet_trial import JetTransit, JetTrial


class JetTests(unittest.TestCase):
    def test_external_attack_clock(self):
        trial = get_injector(LuthierConfig()).inject(JetTrial)
        self.assertAlmostEqual(trial.transit.delay_ms(8, 20, .2), 2)
        self.assertTrue(trial.measurement.score(ATTACKS[0], 24, 2620)['register_miss'])
        before = trial.measurement.baseline()
        data = json.dumps(before).encode()
        report = trial.compare(data)
        self.assertEqual(report, trial.compare(data))
        self.assertEqual(report['verdict'], 'refuted')
        self.assertEqual([g['edge'] for g in report['groups']], [4, 0])
        for group in report['groups']:
            self.assertEqual(len(group['cases']), 6)
            self.assertEqual(group['misses'], 0)
            self.assertAlmostEqual(group['median_error_ms'], 7.20105796)
            self.assertAlmostEqual(group['reduction_ms'], -1.20105796)
        before['groups'][0]['cases'][0]['target']['onset_ms'] += 1
        with self.assertRaisesRegex(ValueError, 'replay mismatch'):
            trial.compare(json.dumps(before).encode())

    def test_constant_transit_reproduces_prescribed_clock(self):
        class Fixed(JetTransit):
            def delay_ms(self, distance_mm, speed_m_s, fraction): return 3.

        class Control(LuthierConfig):
            def get_jet_transit_class(self): return Fixed

        trial = get_injector(Control()).inject(JetTrial)
        before = trial.measurement.baseline()
        report = trial.compare(json.dumps(before).encode())
        for g in report['groups']:
            self.assertEqual(g['median_error_ms'], 6)
            self.assertTrue(all(r['error_reduction_ms'] == 0 for r in g['cases']))
