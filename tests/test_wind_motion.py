"""Check that timing and signed wave errors remain observable through injection."""
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_acoustics import AirProperties, BoreSolver, Cylinder
from submediant.wind_motion import Ramp, SlidePackets, WindControls
from submediant.wind_valve import ValveScattering


class StaticPackets(SlidePackets):
    def scatter(self, left, right, a, b):
        return b, a

    def release(self, *args):
        return super().release(*args)._replace(returned_j=0.)

    def arrival(self, hand, launch_s, length_m, rate):
        return launch_s+length_m/self.valve.bore.air.speed_m_s


class InstantControls(WindControls):
    def openings(self, pads, time_s):
        return tuple(pad.final for pad in pads)

    def attack(self, state, gesture, *args):
        return super().attack(state, gesture._replace(lip_s=0.), *args)

    def pressure(self, state, supply_pa, gate, *args):
        return super().pressure(state, 1., 1., *args)


class IgnoreGain(WindControls):
    def pressure(self, state, supply_pa, gate, mouth_s, pipe_s, rate, gain):
        return super().pressure(state, supply_pa, gate, mouth_s, pipe_s, rate, 1.)


class Broken(AcceptanceConfig):
    def get_slide_packets_class(self): return StaticPackets
    def get_wind_controls_class(self): return InstantControls


class WindMotionTests(unittest.TestCase):
    def test_substitute_stationary_waves_and_instant_gestures(self):
        stories = {story.path.stem: story for story in read_stories() if story.path.parent.name == "slide"}
        runner = new_runner(Broken)
        for name, failure in (("branch_return", "energy_error_j"),
                              ("step_power", "pressure_error_pa"),
                              ("elbow_work", "travel_error_s"),
                              ("pad_transition", "area_error_mm2"),
                              ("tongue_gap", "pressure_error_pa"),
                              ("wind_gap", "pressure_error_pa")):
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, "expected "+failure):
                runner.run(stories[name])

        class EarlyLip(AcceptanceConfig):
            def get_wind_controls_class(self): return InstantControls

        with self.assertRaisesRegex(AssertionError, "expected frame_errors"):
            new_runner(EarlyLip).run(stories["slide_attack"])

    def test_unmuted_output_is_observable_with_correct_internal_state(self):
        class Unmuted(AcceptanceConfig):
            def get_wind_controls_class(self): return IgnoreGain

        story = next(s for s in read_stories() if s.id == "taloneth_wind_gap")
        with self.assertRaisesRegex(AssertionError, "expected pressure_error_pa"):
            new_runner(Unmuted).run(story)

    def test_silent_recovery_with_correct_internal_state(self):
        class StuckMute(WindControls):
            def pressure(self, state, supply_pa, gate, mouth_s, pipe_s, rate, gain):
                state, output = super().pressure(state, supply_pa, gate, mouth_s, pipe_s, rate, gain)
                return state, 0. if supply_pa == gate == gain == 1. else output

        class Muted(AcceptanceConfig):
            def get_wind_controls_class(self): return StuckMute

        story = next(s for s in read_stories() if s.id == "taloneth_wind_gap")
        with self.assertRaisesRegex(AssertionError, "expected pressure_error_pa"):
            new_runner(Muted).run(story)

    def test_boundaries_and_rejection(self):
        packets = SlidePackets(ValveScattering(BoreSolver(AirProperties())))
        tube = Cylinder(.4, .006)
        release = packets.release(tube, 2., 40, 0., 34400)
        self.assertEqual((release.frame, release.toward_tail), (40, True))
        self.assertAlmostEqual(release.returned_j, 2./34400)
        with self.assertRaisesRegex(ValueError, "integral leg"):
            packets.release(tube, 1., 40, 0., 24000)
        with self.assertRaisesRegex(ValueError, "slide path"):
            packets.arrival((Ramp(0., .01, 0., .01), Ramp(.01, .01, 0., 0.)), 0., 1., 24000)
        with self.assertRaisesRegex(ValueError, "pad area"):
            WindControls().openings((Ramp(0., .01, 1., -.1),), 0.)
        with self.assertRaisesRegex(ValueError, "envelope"):
            WindControls().pressure((1., 1.), 1., 1., .001, .02, 24000, float("nan"))
