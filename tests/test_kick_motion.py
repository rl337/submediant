"""Guard against losing either foot recovery or the moving drumhead."""
from dataclasses import replace
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.kick_motion import KickHead, KickMotion, PedalStroke


class KickMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story = next(s for s in read_stories() if s.id == "taloneth_repeat_kick")

    def test_missing_velocity_is_not_zero_error(self):
        class Invalid(KickMotion):
            def solve(self, *args):
                return replace(super().solve(*args), head_speed_m_s=float("nan"))

        class Broken(AcceptanceConfig):
            def get_kick_motion_class(self): return Invalid

        with self.assertRaisesRegex(AssertionError, "Nonfinite kick response"):
            new_runner(Broken).run(self.story)

    def test_immediate_release_loses_the_hold_effect(self):
        class Released(KickMotion):
            def solve(self, pedal, *args):
                return super().solve(replace(pedal, hold_s=0.), *args)

        class Immediate(AcceptanceConfig):
            def get_kick_motion_class(self): return Released

        with self.assertRaisesRegex(AssertionError, "expected buried_longer"):
            new_runner(Immediate).run(self.story)

    def test_fixed_plane_retains_order_but_misses_actual_contact(self):
        class Plane(KickMotion):
            def solve(self, pedal, head, rate, *args):
                result = super().solve(pedal, head, rate, *args)
                return replace(result, second_frame=result.return_frame+round(pedal.drive_s*rate))

        class Static(AcceptanceConfig):
            def get_kick_motion_class(self): return Plane

        with self.assertRaisesRegex(AssertionError, "expected timing_frames"):
            new_runner(Static).run(self.story)

    def test_missing_second_hit_is_inconclusive(self):
        pedal = PedalStroke(3., 2/3, .002/3, -.008, .016, .026, .024)
        head = KickHead(.06, 65., 6., 2000.)
        with self.assertRaisesRegex(ValueError, "No second contact"):
            KickMotion().solve(pedal, head, 24000, 576, 1000)
