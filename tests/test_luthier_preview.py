"""CORE01. Test the full mechanical comparison and local-basis fallback."""
import json
import unittest
from pyiv import get_injector
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_preview_trial import SharedBasis, PreviewTrial, CENTERS, COUNT


class PreviewTests(unittest.TestCase):
    def test_projection(self):
        class Local(SharedBasis):
            def select(self,solver,system,first):
                return [solver.basis(system,[CENTERS[i]],COUNT) for i in (first,1-first)]

        class Control(LuthierConfig):
            def get_preview_solver_class(self): return Local

        trial = get_injector(LuthierConfig()).inject(PreviewTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result['verdict'],'verified')
        self.assertEqual(len(result['cases']),6)
        self.assertLess(max(r['quiet_error'] for r in result['cases']),.01)
        self.assertEqual(get_injector(Control()).inject(PreviewTrial).compare(raw)['verdict'],'refuted')
        with self.assertRaisesRegex(ValueError,'mismatch'):
            trial.compare(b'{}')
