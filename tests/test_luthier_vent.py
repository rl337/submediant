"""WIND04 and P66 distinguish inlet impedance from propagation timing."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_vent_trial import VentSolver, VentTrial


class VentTests(unittest.TestCase):
    def test_paired_and_binary_controls(self):
        with TemporaryDirectory() as folder:
            a, b = Path(folder)/'before', Path(folder)/'after'
            self.assertEqual(main(['vent-study', '--output', str(a)]), 0)
            self.assertEqual(main(['vent-study', '--baseline', str(a), '--output', str(b)]), 0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdict'], 'verified')
            self.assertEqual(len(report['cases']), 24)
            for row in report['cases']:
                case = row['inputs']
                if not case['taper'] and not case['compliance_m3_pa'] and case['opening'] in (0, 1):
                    self.assertLess(row['before']['error'], 1e-8)
                if case['opening']==.25:
                    self.assertGreater(row['before']['error'], .01)
            closed, partial, full = report['cases'][::8]
            self.assertEqual(closed['target'][0][0], 319.125)
            self.assertGreater(partial['target'][2][0], closed['target'][2][0])
            self.assertLess(full['peak_change_db']['opening'][0], -8.)
            self.assertEqual([p['after']['frame'] for p in report['pulses']],
                             [None, 28, 28, None, 56, 56])
            wrong = json.loads(a.read_bytes())
            wrong['cases'][0]['inputs']['opening'] = 1.
            trial = get_injector(LuthierConfig()).inject(VentTrial)
            with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
                trial.compare(json.dumps(wrong).encode())

    def test_coincident_taps_fail_independently(self):
        class Coincident(VentSolver):
            def pulse(self, distance_m, area):
                return super().pulse(.1, area)

        class Control(LuthierConfig):
            def get_vent_solver_class(self): return Coincident

        trial = get_injector(Control()).inject(VentTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        self.assertTrue(result['spectral_pass'])
        self.assertFalse(result['pulse_pass'])
