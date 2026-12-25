"""MOVE03. Exhaustive comparison and a short-sighted injected control."""
import json
import unittest
from pyiv import get_injector
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_sticking_study import greedy
from submediant.luthier_sticking_trial import AccentPlanner, StickingTrial


class StickingTests(unittest.TestCase):
    def test_accent_lookahead(self):
        class Greedy(AccentPlanner):
            plan = staticmethod(greedy)

        class Control(LuthierConfig):
            def get_sticking_solver_class(self): return Greedy

        trial = get_injector(LuthierConfig()).inject(StickingTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result['verdict'],'verified')
        self.assertEqual(len(result['cases']),18)
        self.assertEqual(sum(c['fewer'] for c in result['cases']),3)
        self.assertEqual(sum(c['gain_mm'] for c in result['cases']),500)
        self.assertEqual(get_injector(Control()).inject(StickingTrial).compare(raw)['verdict'],'refuted')
        with self.assertRaisesRegex(ValueError,'mismatch'):
            trial.compare(b'{}')
