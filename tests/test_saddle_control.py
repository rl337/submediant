"""Check the reachable positions of the normalized guitar model."""
import unittest

from pyiv import get_injector

from submediant.saddle_control import SaddleConfig, SaddleControl


class SaddleTests(unittest.TestCase):
    def test_open_and_octave(self):
        control = get_injector(SaddleConfig()).inject(SaddleControl)
        self.assertAlmostEqual(control.fraction(.65, 0, .13), .2)
        self.assertAlmostEqual(control.fraction(.65, 12, .13), .4)

    def test_reject_unreachable_placements(self):
        control = get_injector(SaddleConfig()).inject(SaddleControl)
        for length, fret, distance in [(.65, 18, .13), (.65, -1, .13), (.65, 0, .001),
                                       (float('inf'), 0, .13), (.65, 0, float('nan'))]:
            with self.assertRaises(ValueError):
                control.fraction(length, fret, distance)
