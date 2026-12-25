"""Dry tonewheel routing and coherent overlap checks."""
import json
import unittest

from pyiv import get_injector
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_wheel_trial import WheelBank, WheelTrial


class WheelTests(unittest.TestCase):
    def test_folds_and_rotation(self):
        trial = get_injector(LuthierConfig()).inject(WheelTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result, trial.compare(raw))
        self.assertEqual(result['verdict'], 'verified')
        self.assertEqual(len(result['cases']), 18)
        self.assertEqual([edge['route'][1] for edge in result['edges']], [19, 19, 31, 30, 18, 18])
        self.assertLess(abs(result['eccentric_correlation']), .001)
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            trial.compare(b'{}')

    def test_injected_adjacent_pitch_loses_physical_donor(self):
        class PitchLeak(WheelBank):
            def route(self, contact):
                wheel, _ = super().route(contact)
                return wheel, 12+(wheel-12+1) % 24

        class Config(LuthierConfig):
            def get_wheel_bank_class(self): return PitchLeak

        trial = get_injector(Config()).inject(WheelTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        self.assertFalse(any(c['passed'] for c in result['cases']))
