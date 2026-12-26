"""Exercise compact boundary, observer and bore controls with substituted providers."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.luthier_acoustic_models import AcousticModelConfig, PipeBoundary
from submediant.wind_acoustics import BoreSolver, Cylinder, ReedSolver
from submediant.wind_radiation import WindRadiation


class RadiationTests(unittest.TestCase):
    def test_invalid_observations(self):
        providers = get_injector(AcousticModelConfig())
        radiation = providers.inject(WindRadiation)
        for distance, reflection in [(0., -1.), (1., 1.), (1., -1.1)]:
            with self.assertRaises(ValueError):
                radiation.observe(Cylinder(.2, .01), 200., reflection, distance)
        with self.assertRaises(ValueError):
            radiation.mutual(np.array([0.]), 4)
        with self.assertRaises(ValueError):
            radiation.reciprocal_passive(np.ones((2, 1)), 1e-12)
        with self.assertRaises(ValueError):
            providers.inject(ReedSolver).diffuser(.001, .001, 1.2, 0.)

    def test_missing_interaction_and_reactive_offset(self):
        class Offset(PipeBoundary):
            def reflection(self, mode, hz, *, radius_m):
                if mode == "UNFLANGED":
                    mode = "PIPE"
                return super().reflection(mode, hz, radius_m=radius_m)

        class Diagonal(WindRadiation):
            def reciprocal_passive(self, impedance, tolerance):
                return bool((impedance.diagonal().real >= 0).all())

        class Feedback(WindRadiation):
            def observe(self, tube, hz, reflection, distance_m, **kwargs):
                field = super().observe(tube, hz, reflection, distance_m, **kwargs)
                return replace(field, inlet_pa_s_m3=field.inlet_pa_s_m3/distance_m)

        class Static(ReedSolver):
            def diffuser(self, *args):
                rise, _ = super().diffuser(*args)
                return rise, -rise

        class ShortHoles(BoreSolver):
            def impedance(self, sections, hz, load):
                def shorten(port):
                    return replace(port, chimney=replace(port.chimney, length_m=.015))
                return super().impedance([replace(s, port=shorten(s.port)) if s.port else s
                                          for s in sections], hz, load)

        stories = {s.id: s for s in read_stories()}
        for name, hook, provider, metric in (
                ("air_release", "pipe_boundary", Offset, "reactance_error"),
                ("coupled_openings", "wind_radiation", Diagonal, "decisions"),
                ("bell_response", "wind_radiation", Feedback, "fixed_inlet"),
                ("diffuser_pressure", "reed_solver", Static, "pressure_error_pa"),
                ("reed_spacing", "bore_solver", ShortHoles, "relative_error")):
            config = type("Control", (AcceptanceConfig,), {f"get_{hook}_class": lambda self: provider})
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, metric):
                new_runner(config).run(stories["taloneth_"+name])
