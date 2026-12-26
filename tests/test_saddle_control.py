"""Check the reachable positions of the normalized guitar model."""
import unittest

from pyiv import get_injector
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner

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

    def test_stale_hand_position_breaks_both_claims(self):
        class OpenLength(SaddleControl):
            def fraction(self, open_length_m, fret, distance_m):
                return super().fraction(open_length_m, 0, distance_m)

        class Broken(AcceptanceConfig):
            def get_saddle_control_class(self): return OpenLength

        stories = {story.id: story for story in read_stories()}
        for stage, message in [('coordinate', 'unreachable hand position'),
                               ('transfer', 'Incorrect pluck control|Changed native PCM')]:
            with self.subTest(stage=stage), self.assertRaisesRegex(AssertionError, message):
                new_runner(Broken).run(stories['taloneth_saddle_'+stage])
