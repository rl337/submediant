"""RE12. Held-out seed transfer and balanced weighting."""
import json
import unittest

from pyiv import get_injector
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_seed_clock_trial import SeedClockSolver, SeedClockTrial


class SeedClockTests(unittest.TestCase):
    def test_offsets(self):
        trial = get_injector(LuthierConfig()).inject(SeedClockTrial)
        rows = [dict(seed=s,target=[s]*3,output=[0]*3) for s in [1,1,1,1,3,8]]
        self.assertEqual(trial.solver.offset(rows,'output'),[3]*3)
        baseline = trial.measurement.baseline()
        report = trial.compare(json.dumps(baseline).encode())
        self.assertEqual(report['verdict'],'refuted')
        for group in report['groups']:
            self.assertFalse(group['passed'])
            self.assertEqual(len(group['cases']),80)
            self.assertEqual(len({r['seed'] for r in group['training']}),12)
            self.assertGreater(group['primary_frames']['candidate'],group['primary_frames']['affine'])
        baseline['groups'][0]['training'].pop()
        with self.assertRaisesRegex(ValueError,'RE12 baseline mismatch'):
            trial.compare(json.dumps(baseline).encode())

    def test_injected_no_offset(self):
        class Unchanged(SeedClockSolver):
            def offset(self, training, key):
                return [0.]*3

        class Control(LuthierConfig):
            def get_seed_clock_solver_class(self):
                return Unchanged

        trial = get_injector(Control()).inject(SeedClockTrial)
        for row in trial.group(trial.measurement.baseline()['groups'][0])['cases']:
            self.assertEqual(row['affine'],row['candidate'])
            self.assertEqual(row['output'],row['matched'])
