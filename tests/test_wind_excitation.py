"""Adverse replacements for pressure, excitation and register measurements."""
from dataclasses import replace
import unittest
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_acoustics import JetAperture
from submediant.wind_excitation import JetPath, PressureLine, WindExcitationConfig, WindMode, WindRegister


class ExcitationTests(unittest.TestCase):
    def test_zero_coefficient_is_a_delay(self):
        line = get_injector(WindExcitationConfig()).inject(PressureLine)
        path = JetPath(JetAperture(1.), 0.)
        echo = list(line.response([[1., 0.], [0., 0.]], 2, .5, path=path))
        self.assertEqual(echo[2], 0.)
        self.assertGreater(echo[3], 0.)
        with self.assertRaises(ValueError):
            replace(path, allpass=1.)
        with self.assertRaises(ValueError):
            JetAperture(1., law="unknown")
        with self.assertRaises(ValueError):
            list(line.noise(5, 1., 2, 0))

    def test_stories_detect_substitutions(self):
        class Restart(PressureLine):
            def noise(self, seed, amplitude, frames, width):
                for block in super().noise(seed, amplitude, frames, width):
                    yield next(super().noise(seed, amplitude, len(block), width))

        class Centered(PressureLine):
            def response(self, *args, path=None, **kwargs):
                if path:
                    path = replace(path, aperture=replace(path.aperture, offset=0.))
                return super().response(*args, path=path, **kwargs)

        class Bypass(PressureLine):
            def restore(self, **snapshot):
                return replace(super().restore(**snapshot), allpass=None)

        class NoTransit(PressureLine):
            def jet_response(self, drive, jet_frames, bore_frames, reflection, path, *, through):
                return super().jet_response(drive, jet_frames, bore_frames, reflection, path, through=False)

        class Muted(PressureLine):
            def membrane(self, *args):
                for pressure, _ in super().membrane(*args):
                    yield pressure, 0.

        class Unloaded(PressureLine):
            def membrane(self, drive, delay, reflection, stiffness, damping, radiation, coupling):
                return super().membrane(drive, delay, reflection, stiffness, damping, radiation, 0.)

        class SingleLag(WindRegister):
            def classify(self, *args):
                label = super().classify(*args)
                return "intended" if label in ("twelfth", "octave") else label

        class Loud(WindMode):
            def traces(self, *args, **kwargs):
                return 100*super().traces(*args, **kwargs)

        stories = {s.id: s for s in read_stories()}
        for name, provider, message in (
                ("matched_noise", Restart, "Changed noise"), ("pressure_growth", Restart, "Changed noise"),
                ("signed_aim", Centered, "Wrong even"), ("breath_curve", Centered, "Wrong even"),
                ("jet_return", Bypass, "Lost jet"), ("ramp_growth", Unloaded, "loading"),
                ("pressure_routes", Muted, "Invalid dry path"),
                ("pressure_routes", NoTransit, "Wrong return"),
                ("wind_register", SingleLag, "errors"), ("growing_attacks", Loud, "labels")):
            class Control(AcceptanceConfig):
                def get_pressure_line_class(self):
                    return provider if issubclass(provider, PressureLine) else PressureLine

                def get_wind_mode_class(self):
                    return provider if issubclass(provider, WindMode) else WindMode

                def get_wind_register_class(self):
                    return provider if issubclass(provider, WindRegister) else WindRegister

            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, message):
                new_runner(Control).run(stories["taloneth_"+name])
