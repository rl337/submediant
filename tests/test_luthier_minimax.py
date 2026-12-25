"""RE06. Compare the bound with independently solvable switching windows."""
import json
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_minimax_trial import BoundedSwitch, MinimaxTrial, capacity


class MinimaxTests(unittest.TestCase):
    def test_zero_cost_and_saturation(self):
        solver = BoundedSwitch()
        for costs, expected in [([0,0,1],[.5,.5,0]), ([0,1,2],[.5,1/3,1/6]),
                                ([1,1,1],[1/3]*3), ([1,10,10],[.5,.25,.25])]:
            weights = solver.weights(np.array(costs,dtype=float), .5)
            np.testing.assert_allclose(np.diff(weights, prepend=0.), expected, atol=1e-14)
            self.assertEqual(weights[-1], 1.)
        self.assertLess(capacity([1,1,1],.3,.5), 1.)
        with self.assertRaises(ValueError):
            solver.weights(np.ones(3), .25)

    def test_phase_sweep_and_uniform_control(self):
        trial = get_injector(LuthierConfig()).inject(MinimaxTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result['verdict'], 'verified')
        rows = [p for c in result['cases'] for p in c['positions']]
        self.assertEqual(len(rows), 320)
        self.assertEqual(sum(p['before']['ratio_gate'] for p in rows if p['before']['start']==601), 6)
        self.assertTrue(all(p['feasible'] and p['ratio_pass'] and p['consistent'] for p in rows))
        self.assertTrue(all(p['delta_fs']<=1e-14 for p in rows))

        class Uniform(BoundedSwitch):
            def weights(self, distance, cap):
                return np.linspace(0.,1.,len(distance)+1)[1:]

        class Control(LuthierConfig):
            def get_minimax_switch_class(self): return Uniform

        other = get_injector(Control()).inject(MinimaxTrial)
        self.assertEqual(other.compare(raw)['verdict'], 'refuted')
        with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
            trial.compare(b'{}')
