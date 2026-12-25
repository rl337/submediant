"""MOVE16 and XS05. Matched endpoints and independent failure controls."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_legato_trial import LegatoSolver, LegatoTrial


class LegatoTests(unittest.TestCase):
    def test_motion_and_excursion(self):
        with TemporaryDirectory() as root:
            before, after = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['legato-study', '--output', str(before)]), 0)
            self.assertEqual(main(['legato-study', '--baseline', str(before),
                                   '--output', str(after)]), 0)
            data = json.loads(after.read_bytes())
            self.assertEqual(data['verdicts'], {'MOVE16':'verified', 'XS05':'verified'})
            rows = data['gestures']
            self.assertEqual(len(rows), 18)
            for i in range(0,18,3):
                free, near, far = [r['after'] for r in rows[i:i+3]]
                self.assertGreater(free['remaining_j'],near['remaining_j'])
                self.assertGreater(near['remaining_j'],far['remaining_j'])
                self.assertEqual(free['new_picks'],0)
                if i in (0,9):
                    self.assertEqual(free['crossings'],[75,225,375,525,675])
                    self.assertGreater(free['travel_m'],.12)
                else:
                    self.assertEqual(free['crossings'],[])
                    self.assertEqual(free['travel_m'],0)
                self.assertEqual(free['landed'],int(i==6))
                self.assertEqual(free['lifted'],int(i==15))
                self.assertEqual(free['finger_attacks'],int(i in (6,15)))
            self.assertEqual(len(data['ratios']),2)
            for ratio in data['ratios']:
                self.assertAlmostEqual(ratio,4,delta=.001)
            changed = json.loads(before.read_bytes())
            changed['stretch'][0]['target_cents'] *= 2
            trial = get_injector(LuthierConfig()).inject(LegatoTrial)
            with self.assertRaisesRegex(ValueError,'MOVE16 baseline mismatch'):
                trial.compare(json.dumps(changed).encode())

    def test_independent_failures(self):
        class Fixed(LegatoSolver):
            def excursion(self, course, fret, amplitude):
                return 0.

        class Free(LegatoSolver):
            def energy(self, course, g):
                return super().energy(course,replace(g,mute_fraction=None))

        class Control(LuthierConfig):
            def get_legato_solver_class(self):
                return solver

        for solver, failed in ((Free,'MOVE16'), (Fixed,'XS05')):
            trial = get_injector(Control()).inject(LegatoTrial)
            raw = json.dumps(trial.measurement.baseline()).encode()
            result = trial.compare(raw)
            self.assertEqual(result['verdict'],'refuted')
            for key, value in result['verdicts'].items():
                self.assertEqual(value,'refuted' if key==failed else 'verified')
            if solver is Free:
                self.assertEqual(result['mute_checks'],[False]*6)
            else:
                self.assertEqual(result['ratios'],[None,None])
