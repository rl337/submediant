"""HIT09. NESS fixture preservation and disconnected nonlinear force."""
from dataclasses import replace
import json
import unittest
from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_crash_trial import CrashSolver, CrashTrial


class CrashTests(unittest.TestCase):
    def test_high_mode(self):
        trial = get_injector(LuthierConfig()).inject(CrashTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result['verdict'], 'verified')
        self.assertEqual([row['peak_bin_delta'] for row in result['cases']], [0,0])
        self.assertLess(max(r['max_step_gain'] for r in result['cases']), 0.)
        with self.assertRaisesRegex(ValueError,'mismatch'):
            trial.compare(b'{}')

    def test_linear(self):
        class Independent(CrashSolver):
            def solve(self, plate, speed):
                return super().solve(replace(plate,potential=(0.,)*5),speed)

        class Control(LuthierConfig):
            def get_crash_solver_class(self): return Independent

        trial = get_injector(Control()).inject(CrashTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        self.assertTrue(all(r['curve']==r['before']['linear'] for r in result['cases']))
