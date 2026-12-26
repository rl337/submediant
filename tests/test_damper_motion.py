"""Challenge the hand, pedal and integration comparisons independently."""
from dataclasses import replace
import unittest
from math import exp

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.damper_motion import DamperEnergy, KeyMotion, PedalStroke, PedalTravel


class NoReset(KeyMotion):
    def check(self, *args, **kwargs):
        return replace(super().check(*args, **kwargs), repeat=True)


class Immediate(PedalTravel):
    def crossings(self, stroke):
        return stroke.start, stroke.release


class EarlySoftReturn(PedalTravel):
    def crossings(self, stroke):
        window = super().crossings(stroke)
        return (window[0], stroke.release) if stroke.start < 600 else window


class Coarse(DamperEnergy):
    def advance(self, *args, substeps, **kwargs):
        return super().advance(*args, substeps=1, **kwargs)


class OverRefined(DamperEnergy):
    def advance(self, *args, substeps, **kwargs):
        return super().advance(*args, substeps=substeps if substeps == 1 else 8, **kwargs)


class NoBoard(DamperEnergy):
    def advance(self, *args, **kwargs):
        return replace(super().advance(*args, **kwargs), board_j=0.)


class DamperTests(unittest.TestCase):
    def test_missing_mechanisms(self):
        stories = {s.id: s for s in read_stories()}
        for hand, travel, energy, failure in (
                (NoReset, PedalTravel, DamperEnergy, 'hand_errors'),
                (KeyMotion, EarlySoftReturn, DamperEnergy, 'timing_errors'),
                (KeyMotion, Immediate, DamperEnergy, 'timing_errors'),
                (KeyMotion, PedalTravel, Coarse, 'key_error_j'),
                (KeyMotion, PedalTravel, OverRefined, 'fine_key_pj'),
                (KeyMotion, PedalTravel, NoBoard, 'coarse_board_pj')):
            class Broken(AcceptanceConfig):
                def get_key_motion_class(self): return hand
                def get_pedal_travel_class(self): return travel
                def get_damper_energy_class(self): return energy

            with self.subTest(failure=failure), self.assertRaisesRegex(AssertionError, 'expected '+failure):
                new_runner(Broken).run(stories['taloneth_damper_refinement'])

    def test_equal_decay_rates_and_silent_pad(self):
        balance = DamperEnergy().advance((((0, 1200),),), 0, 1200, substeps=4, keys_j=(.001,),
                                         board_j=.0001, transfer_per_s=4., pad_per_s=80., board_per_s=4.)
        self.assertAlmostEqual(balance.board_j, (.0001+.001*.2)*exp(-.2), delta=1e-12)
        self.assertEqual(balance.pad_work_j, (0.,))

    def test_decimal_depth_rounds_only_after_measuring_travel(self):
        travel = PedalTravel()
        for depth, frames in ((.8, 80), (.55, 55), (.56, 56), (.551, 56)):
            stroke = PedalStroke(0, frames, 100, depth)
            with self.subTest(depth=depth):
                self.assertEqual(stroke.available, 2*frames)
                self.assertEqual(travel.crossings(stroke), (50, 2*frames-50))
                with self.assertRaises(ValueError):
                    PedalStroke(0, frames-1, 100, depth)

    def test_half_depth_and_exact_foot_handoff(self):
        travel = PedalTravel()
        first = PedalStroke(10, 40, 20, .5)
        self.assertEqual(travel.crossings(first), (20, 40))
        self.assertFalse(travel.conflict(first, PedalStroke(50, 70, 20, 1.)))
        self.assertTrue(travel.conflict(first, PedalStroke(49, 70, 20, 1.)))
        with self.assertRaises(ValueError):
            PedalStroke(10, 15, 20, .5)
