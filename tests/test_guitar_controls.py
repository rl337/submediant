"""Exercise guitar measurement gates through configured compiler and pickup replacements."""
from dataclasses import replace
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.guitar_candidate import GuitarPhysicsCompiler
from submediant.luthier_strings import SaddlePickup


class GuitarControlTests(unittest.TestCase):
    def test_signed_gain_load_and_pluck_substitutions(self):
        class Reversed(GuitarPhysicsCompiler):
            def string_modes(self, *args):
                return tuple(replace(m, velocity_coefficient=-m.velocity_coefficient)
                             for m in super().string_modes(*args))

        class Unloaded(GuitarPhysicsCompiler):
            def string_modes(self, model, pitch, voice):
                return super().string_modes(replace(model, bridge_load=None), pitch, voice)

        class Fractional(GuitarPhysicsCompiler):
            def string_modes(self, model, pitch, voice):
                return super().string_modes(replace(model, pluck_anchor=None), pitch, voice)

        class Shifted(GuitarPhysicsCompiler):
            def string_modes(self, *args):
                return tuple(replace(m, frequency_hz=m.frequency_hz+.1) if m.harmonic == 2 else m
                             for m in super().string_modes(*args))

        class Ignored(SaddlePickup):
            def modes(self, model, note, condition):
                return self.compiler.modes(model, note.pitch)

        stories = {s.id: s for s in read_stories()}
        for compiler, pickup, key, metric in (
                (Reversed, SaddlePickup, "stiff_courses", "gain_error"),
                (Shifted, SaddlePickup, "damper_work", "reference_hz_error"),
                (Unloaded, SaddlePickup, "damper_work", "loss_ratio"),
                (Fractional, SaddlePickup, "pick_distance", "signed_error"),
                (GuitarPhysicsCompiler, Ignored, "aged_decay", "shorter"),
                (GuitarPhysicsCompiler, Ignored, "hardware_aperture", "improved")):
            class Broken(AcceptanceConfig):
                def get_guitar_physics_compiler_class(self): return compiler
                def get_saddle_pickup_class(self): return pickup

            with self.subTest(stage=key), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Broken).run(stories["taloneth_"+key])
