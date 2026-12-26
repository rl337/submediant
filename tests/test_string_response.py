"""Adverse substitutions for string motion, shared-bridge and hammer resolution."""
from dataclasses import replace
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.luthier_strings import SaddlePickup
from submediant.piano_hammer import PianoHammer
from submediant.string_response import Aperture, MidpointBridge, TransverseString


class Absolute(TransverseString):
    def pickup(self, velocity_m_s, aperture, harmonic, translation_m_s=0., mount_m_s=0.):
        return super().pickup(velocity_m_s, aperture, harmonic, translation_m_s)


class Silent(TransverseString):
    def pickup(self, *args):
        return super().pickup(*args)*0


class DisplacementMissing(TransverseString):
    def launch(self, *args):
        trace = super().launch(*args)
        return replace(trace, displacement_m=trace.displacement_m*0)


class NoEndpoint(TransverseString):
    def harmonic(self, *args):
        x, force, velocity = super().harmonic(*args)
        return x, force*0, velocity


class StringResponseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stories = {s.id: s for s in read_stories() if s.path.parent.name == "response"}

    def test_isolate_polarization_failures(self):
        for service, story, metric in (
                (Absolute, "moving_mount", "motion_error"),
                (Silent, "beat_revival", "pickup_error"),
                (DisplacementMissing, "beat_revival", "axis_error"),
                (NoEndpoint, "endpoint_force", "force_error")):
            class Broken(AcceptanceConfig):
                def get_transverse_string_class(self): return service

            with self.subTest(story=story), self.assertRaisesRegex(AssertionError, "expected "+metric):
                new_runner(Broken).run(self.stories["taloneth_"+story])

    def test_scaled_force_cannot_hide_in_relative_impact_metrics(self):
        class Scaled(PianoHammer):
            def sample_contact(self, *args, **kwargs):
                force, released = super().sample_contact(*args, **kwargs)
                return force*2, released

        class Broken(AcceptanceConfig):
            def get_response_hammer(self): return Scaled()

        with self.assertRaisesRegex(AssertionError, "expected impulse_nns"):
            new_runner(Broken).run(self.stories["taloneth_hammer_resolution"])

    def test_missing_work_cannot_look_passive(self):
        class Disconnected(MidpointBridge):
            def compile(self, system):
                step = super().compile(system)
                return replace(step, drive=step.drive*0)

        class Broken(AcceptanceConfig):
            def get_midpoint_bridge_class(self): return Disconnected

        with self.assertRaisesRegex(AssertionError, "expected dissipated_j"):
            new_runner(Broken).run(self.stories["taloneth_bridge_clock"])

    def test_no_wear_is_visible(self):
        class Mint(SaddlePickup):
            def modes(self, model, note, condition):
                return super().modes(model, note, replace(condition, loss=0.))

        class Broken(AcceptanceConfig):
            def get_saddle_pickup_class(self): return Mint

        with self.assertRaisesRegex(AssertionError, "expected distinct"):
            new_runner(Broken).run(self.stories["taloneth_course_wear"])

    def test_invalid_geometry_and_rate(self):
        with self.assertRaises(ValueError):
            Aperture(.1, .4)
        with self.assertRaises(ValueError):
            PianoHammer().sample_contact(440., .7, False, substeps=0)
