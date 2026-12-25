"""BODY01 numerical identity and injected frequency-order control."""
import json
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_tracking_trial import ShapeMatcher, TrackingTrial


class TrackingTests(unittest.TestCase):
    def test_continuation(self):
        class Ordered(ShapeMatcher):
            def match(self, previous, current, mass):
                return np.arange(current.shape[1]), current

        class Control(LuthierConfig):
            def get_tracking_solver_class(self): return Ordered

        trial = get_injector(LuthierConfig()).inject(TrackingTrial)
        data = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(data)
        self.assertEqual(result['verdict'], 'verified')
        self.assertTrue(all(r['before'] > 0 and r['after'] == 0 for r in result['cases']))
        self.assertEqual(get_injector(Control()).inject(TrackingTrial).compare(data)['verdict'], 'refuted')
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            trial.compare(b'{}')

    def test_distinct_subspaces(self):
        basis = np.eye(3)
        self.assertAlmostEqual(ShapeMatcher().angle(basis[:,:2],basis[:,1:],basis),np.pi/2)
