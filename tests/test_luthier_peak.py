"""AIR04-v2. An equal shift in both spectra must fail the independent endpoint gate."""
import json
import unittest
from pyiv import get_injector
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_peak_trial import PeakEstimator, PeakTrial


class PeakTests(unittest.TestCase):
    def test_offset_control(self):
        class Offset(PeakEstimator):
            def estimate(self, z): return super().estimate(z)+.02

        class Control(LuthierConfig):
            def get_peak_solver_class(self): return Offset

        trial = get_injector(LuthierConfig()).inject(PeakTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result['verdict'],'verified')
        self.assertEqual(len(result['cases']),101)
        self.assertLess(result['cases'][0]['error_hz'],1e-9)
        self.assertEqual(get_injector(Control()).inject(PeakTrial).compare(raw)['verdict'],'refuted')
        with self.assertRaisesRegex(ValueError,'mismatch'):
            trial.compare(b'{}')
