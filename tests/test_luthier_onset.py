"""WIND02 stability and register-control checks."""
import json
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_onset_study import OMEGA, RATES, peak_fit, period_only
from submediant.luthier_onset_trial import OnsetTrial, RegisterDetector


class OnsetTests(unittest.TestCase):
    def test_pressure_peak_growth_units(self):
        for rate in RATES:
            t = np.arange(rate*4//25)/rate
            for slope in (-10, 10):
                pressure = np.exp(slope*t)*np.cos(OMEGA*t)
                self.assertAlmostEqual(peak_fit(pressure, rate), slope, places=4)
            with self.assertRaisesRegex(ValueError, 'Insufficient'):
                peak_fit(np.zeros_like(t), rate)

    def test_all_pressure_cells_and_registers(self):
        trial = get_injector(LuthierConfig()).inject(OnsetTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result, trial.compare(raw))
        self.assertEqual(result['verdict'], 'verified')
        self.assertEqual(len(result['results']), 8)
        for row in result['results']:
            self.assertEqual(len(row['cases']), 17)
            self.assertLess(abs(row['error_pa']), 2)
            self.assertTrue(any(r['growth_per_s'] > 0 and r['failed_attack'] for r in row['cases']))
        self.assertEqual([c['recovery_ms'] for c in result['locks'] if c['name'].endswith('-start')],
                         [40]*4)
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            trial.compare(b'{}')

    def test_injected_intended_period_misses_wrong_locks(self):
        class SingleLag(RegisterDetector):
            classify = staticmethod(period_only)

        class Control(LuthierConfig):
            def get_register_detector_class(self): return SingleLag

        trial = get_injector(Control()).inject(OnsetTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        self.assertEqual(sum(not row['passed'] for row in result['locks']), 8)
