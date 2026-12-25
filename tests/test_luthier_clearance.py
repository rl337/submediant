"""AIR06. Flow at the plate and pressure-driven growth."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_clearance_study import L, W
from submediant.luthier_clearance_trial import ClearanceSolver, ClearanceTrial


class ClearanceTests(unittest.TestCase):
    def test_static_limit(self):
        solver = ClearanceSolver()
        for g in (25e-6, 50e-6, 100e-6):
            a, slope = solver.aperture(g, 0.)
            self.assertAlmostEqual(a/g, W + 2*L)
            self.assertEqual(slope, 0.)
            a, slope = solver.aperture(g, -10e-6)
            self.assertEqual(solver.aperture(g, 10e-6), (a, -slope))

    def test_both_directions(self):
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'a', Path(tmp)/'b'
            self.assertEqual(main(['clearance-study', '--output', str(a)]), 0)
            self.assertEqual(main(['clearance-study', '--baseline', str(a), '--output', str(b)]), 0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdict'], 'verified')
            self.assertEqual(len(result['static']), 30)
            self.assertEqual(len(result['cases']), 6)
            for row in result['cases']:
                self.assertLess(row['threshold_delta_pa'], -100)
                self.assertGreater(row['paired']['span_cents'], 1)
            trial = get_injector(LuthierConfig()).inject(ClearanceTrial)
            self.assertEqual(result, trial.compare(a.read_bytes()))
            with self.assertRaisesRegex(ValueError, 'Incompatible'):
                trial.compare(b'{}')

    def test_passive_tongue_disconnected(self):
        class Isolated(ClearanceSolver):
            def mode(self, slot, pressure, load):
                return super().mode(slot, pressure, 0.)
        class Control(LuthierConfig):
            def get_clearance_solver_class(self): return Isolated
        trial = get_injector(Control()).inject(ClearanceTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        self.assertTrue(all(row['passed'] for row in result['static']))
