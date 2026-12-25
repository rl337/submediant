"""MOVE17–19. Test interval boundaries and deliberate state resets."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from pyiv import get_injector

from submediant.luthier_bow_travel_trial import BowMotion, BowTravelTrial
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig


class BowTravelTests(unittest.TestCase):
    def test_native_phrases_and_paired_controls(self):
        with TemporaryDirectory() as folder:
            a, b = Path(folder)/'before', Path(folder)/'after'
            self.assertEqual(main(['bow-travel-study', '--output', str(a)]), 0)
            self.assertEqual(main(['bow-travel-study', '--baseline', str(a), '--output', str(b)]), 0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdicts'], dict.fromkeys(('MOVE17','MOVE18','MOVE19'),'verified'))
            rows = result['cases']
            self.assertEqual(len(rows), 31)
            self.assertEqual(rows[3]['observed'],rows[4]['observed'])
            self.assertEqual(rows[5]['observed']['end_mm'],300)
            self.assertEqual(rows[8]['observed'],dict(end_mm=540, turns=1, first_overrun=2401))
            self.assertEqual(rows[10]['observed']['conflicts'],['angle'])
            self.assertEqual(rows[12]['observed']['travel_mm'],120)
            self.assertAlmostEqual(sum(rows[12]['observed']['loads_n']),.6)
            self.assertEqual(rows[13]['observed']['conflicts'],['finger'])
            self.assertEqual(rows[14]['observed']['lead_frames'],119)
            for lift in rows[15:]:
                self.assertGreater(lift['reduction'],.77)
                self.assertLess(lift['state_error'],1e-9)
            altered = json.loads(a.read_bytes())
            altered['hands'][0]['second_landing'] += 1
            with self.assertRaisesRegex(ValueError,'baseline mismatch'):
                get_injector(LuthierConfig()).inject(BowTravelTrial).compare(json.dumps(altered).encode())

    def test_restarting_the_string_refutes_lift_only(self):
        class Reset(BowMotion):
            def advance(self, phase, frames, block):
                return [0.,0.]

        class Control(LuthierConfig):
            def get_bow_travel_solver_class(self): return Reset

        trial = get_injector(Control()).inject(BowTravelTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdicts'], {'MOVE17':'verified','MOVE18':'verified','MOVE19':'refuted'})
        self.assertEqual(result['verdict'],'refuted')
