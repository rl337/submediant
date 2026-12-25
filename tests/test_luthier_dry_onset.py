"""XA22. Check the decomposition, holdouts and injected prediction boundary."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_dry_onset_trial import DryOnsetTrial, DryOnsetSolver


class DryOnsetTests(unittest.TestCase):
    def test_attribution(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'base', Path(root)/'trial'
            self.assertEqual(main(['dry-onset-study','--output',str(a)]),0)
            self.assertEqual(main(['dry-onset-study','--baseline',str(a),'--output',str(b)]),0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdict'],'refuted')
            self.assertEqual([g['passed'] for g in report['groups']],[True,False])
            for group in report['groups']:
                self.assertEqual(len(group['cases']),54)
                for row in group['cases']:
                    self.assertNotIn(row['seed'], (17,29))
                    for i in range(3):
                        self.assertAlmostEqual(row['new_pressure_error'][i]+row['new_lag_error'][i],
                                               row['candidate_error'][i])
                        self.assertAlmostEqual(row['observed_pressure_control'][i]-row['target'][i],
                                               row['new_lag_error'][i])

    def test_pressure_offset(self):
        class Late(DryOnsetSolver):
            def predict(self, curve, ramp):
                pressure, lag = super().predict(curve,ramp)
                return [p+480 for p in pressure], lag

        class Control(LuthierConfig):
            def get_dry_onset_solver_class(self):
                return Late

        trial = get_injector(Control()).inject(DryOnsetTrial)
        group = trial.group(trial.measurement.baseline()['groups'][0])
        self.assertFalse(group['passed'])
        self.assertGreater(group['primary_frames']['candidate'],300)
        self.assertLess(group['primary_frames']['observed_pressure_control'],48)
        with self.assertRaisesRegex(ValueError, 'XA22 baseline mismatch'):
            trial.compare(b'{}')
