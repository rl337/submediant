"""Grip study. Independent controls for timing, modal symmetry and nodes."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_grip_trial import GripSolver, GripTrial


class GripTests(unittest.TestCase):
    def test_paired_controls(self):
        with TemporaryDirectory() as root:
            before, after = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['grip-study','--output',str(before)]),0)
            self.assertEqual(main(['grip-study','--output',str(after),'--baseline',str(before)]),0)
            report = json.loads(after.read_bytes())
            self.assertEqual(report['verdicts'],dict(MOVE22='verified',XK12='verified',P38a='verified'))
            self.assertEqual(len(report['moves']),210)
            cases = {(m['inputs']['span_mm'],m['inputs']['alternate'],m['inputs']['target_mm'],
                      m['inputs']['gap_frames']):m['after'] for m in report['moves']}
            self.assertFalse(cases[0,False,0,1680]['accepted'])
            self.assertTrue(cases[0,True,0,1680]['accepted'])
            self.assertTrue(cases[80,False,120,3360]['collision'])
            self.assertFalse(cases[80,False,80,3360]['collision'])
            self.assertAlmostEqual(cases[120,False,0,3360]['remaining'],.201896518,places=8)
            self.assertEqual(cases[120,False,0,720]['remaining'],1.)
            self.assertEqual(len(report['sections']),12)
            for row in report['sections']:
                x,p = row['strike_mm'], row['pickup_mm']
                self.assertAlmostEqual(row['after'][0],.025*(1+x*p/144))
            self.assertEqual(len(report['nodes']),42)
            centers = [r for r in report['nodes'] if not r['offset']]
            self.assertEqual(len(centers),14)
            self.assertLess(max(r['after'] for r in centers),1e-8)
            self.assertEqual(centers[0]['before'],1.)
            changed = json.loads(before.read_bytes())
            changed['moves'].pop()
            with self.assertRaisesRegex(ValueError,'MOVE22 evidence mismatch'):
                get_injector(LuthierConfig()).inject(GripTrial).compare(json.dumps(changed))

    def test_independent_refutations(self):
        class NoRecovery(GripSolver):
            def move(self, move):
                return dict(super().move(move),accepted=True)

        class Symmetric(GripSolver):
            def velocity(self, strike_mm, pickup_mm):
                return super().velocity(0,pickup_mm)

        class Uniform(GripSolver):
            def weight(self, beta, position):
                return 1.

        class Control(LuthierConfig):
            def get_grip_solver_class(self):
                return solver

        for solver, failed in ((NoRecovery,'MOVE22'),(Symmetric,'XK12'),(Uniform,'P38a')):
            trial = get_injector(Control()).inject(GripTrial)
            result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
            self.assertEqual(result['verdict'],'refuted')
            self.assertEqual([k for k,v in result['verdicts'].items() if v=='refuted'],[failed])
