"""P69 calibration and independent parameter replay through the real injector."""
from dataclasses import replace
import json
from math import tanh
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_offset_trial import JetSettings, OffsetSolver, OffsetTrial


class OffsetTests(unittest.TestCase):
    def test_signed_pairs_and_independent_feedback(self):
        with TemporaryDirectory() as folder:
            a, b = Path(folder)/'before', Path(folder)/'after'
            self.assertEqual(main(['offset-study', '--output', str(a)]), 0)
            self.assertEqual(main(['offset-study', '--baseline', str(a), '--output', str(b)]), 0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdicts'], {'P69a':'verified', 'P69b':'verified'})
            self.assertEqual(len(result['cases']), 24)
            for row in result['cases']:
                self.assertAlmostEqual(row['estimated_offset'], row['settings']['offset'])
                self.assertEqual(row['echoes'][0]['echo'], row['echoes'][1]['echo'])
                self.assertEqual(row['echoes'][0]['echo'][1]!=0, row['settings']['allpass'] is not None)
            trial = get_injector(LuthierConfig()).inject(OffsetTrial)
            self.assertEqual(result, trial.compare(a.read_bytes()))
            changed = json.loads(a.read_bytes())
            changed['cases'][0]['settings']['offset'] = .4
            with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
                trial.compare(json.dumps(changed).encode())

    def test_replacement_can_fail_each_question_separately(self):
        class Biased(OffsetSolver):
            def estimate_tanh(self, x, positive, negative): return 0.

        class LostFilter(OffsetSolver):
            def restore(self, snapshot):
                return replace(super().restore(snapshot), allpass=None)

        for solver, a, b in ((Biased, 'refuted', 'verified'), (LostFilter, 'verified', 'refuted')):
            class Control(LuthierConfig):
                def get_offset_solver_class(self): return solver

            trial = get_injector(Control()).inject(OffsetTrial)
            report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
            self.assertEqual(report['verdicts'], {'P69a':a, 'P69b':b})

    def test_calibration_and_rejection(self):
        solver = get_injector(LuthierConfig()).inject(OffsetSolver)
        for offset in (-.41, .03):
            pair = [3*(tanh(x+offset)-tanh(offset)) for x in (.35, -.35)]
            self.assertAlmostEqual(solver.estimate_tanh(.35, *pair), offset)
        for pair in ((0., 0.), (1., 1.), (1., -.001)):
            with self.assertRaisesRegex(ValueError, 'Unresolved'):
                solver.estimate_tanh(.1, *pair)
        for spec in (('cubic', 0., 0., None), ('tanh', 1., 0., 1.), ('sine', 1., 0., .2)):
            with self.assertRaises(ValueError):
                JetSettings(*spec)
