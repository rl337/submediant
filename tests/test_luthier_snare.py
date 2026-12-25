"""HIT07. A neighboring tom needs a mechanical route to the wire."""
from dataclasses import replace
import json
import unittest

from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_snare_trial import SnareSolver, SnareTrial


class SnareTests(unittest.TestCase):
    def test_connected_and_isolated(self):
        trial = get_injector(LuthierConfig()).inject(SnareTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result['verdict'], 'verified')
        for i in (1,4):
            self.assertEqual(result['cases'][i]['actual']['absolute_work_j'], 0.)
            self.assertGreater(result['cases'][i+1]['duty_change'], .25)
            self.assertGreater(result['cases'][i+1]['actual']['onset_s'], .001)
        with self.assertRaisesRegex(ValueError,'mismatch'):
            trial.compare(b'{}')

    def test_injected_open_link(self):
        class Isolated(SnareSolver):
            def solve(self, c):
                return super().solve(replace(c,link_n_m=0.))

        class Control(LuthierConfig):
            def get_snare_solver_class(self): return Isolated

        trial = get_injector(Control()).inject(SnareTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual([r['passed'] for r in result['cases']], [True,True,False]*2)
