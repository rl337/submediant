"""BODY02 fixed-neck control and independent poles."""
from dataclasses import replace
import json
import math
import unittest

from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_aperture_trial import ApertureSolver, ApertureTrial


class ApertureTests(unittest.TestCase):
    def test_neck_and_plate(self):
        class Fixed(ApertureSolver):
            def solve(self, board, **kwargs):
                return super().solve(replace(board, neck_m=.05), **kwargs)

        class Control(LuthierConfig):
            def get_aperture_solver_class(self): return Fixed

        trial = get_injector(LuthierConfig()).inject(ApertureTrial)
        data = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(data)
        self.assertEqual(result['verdict'], 'verified')
        for row in result['cases'][1::2]:
            self.assertAlmostEqual(row['rigid_ratio'], math.sqrt(.5))
            self.assertLess(row['poles_hz'][0], row['rigid_hz'])
            self.assertGreater(row['poles_hz'][1], row['solid_hz'])
        self.assertEqual(get_injector(Control()).inject(ApertureTrial).compare(data)['verdict'], 'refuted')
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            trial.compare(b'{}')
