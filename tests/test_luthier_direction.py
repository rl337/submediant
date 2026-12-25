"""Directional path cancellation, addition and motion controls."""
import json
import unittest
from dataclasses import replace

from pyiv import get_injector
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_direction_trial import DirectionTrial, PatchRadiation


class DirectionTests(unittest.TestCase):
    def test_retarded_paths(self):
        trial = get_injector(LuthierConfig()).inject(DirectionTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result, trial.compare(raw))
        self.assertEqual(result['verdict'], 'verified')
        self.assertEqual(len(result['cases']), 20)
        center = [r['candidate']['level_ratios'] for r in result['cases']
                  if r['before']['offset_m'] == 0]
        self.assertEqual(center[0], [0.]*3)
        for x in center[1]:
            self.assertAlmostEqual(x, 2.)
        self.assertGreater(center[2][-1], .01)
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            trial.compare(b'{}')

    def test_injected_instantaneous_positions(self):
        class Static(PatchRadiation):
            def transfer(self, passage, dry):
                return super().transfer(replace(passage, velocity_m_s=0.), dry)

        class Control(LuthierConfig):
            def get_patch_radiation_class(self): return Static

        trial = get_injector(Control()).inject(DirectionTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        for case in result['cases']:
            self.assertEqual(case['passed'], case['before']['velocity_m_s'] == 0)
