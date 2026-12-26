"""Verify each flute comparison rejects the corresponding implementation fault."""
from dataclasses import replace
import unittest
from unittest.mock import patch

import numpy as np
from pyiv import get_injector

from acceptance.captures import capture
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.flute_boundary import BoundaryConfig, FluteMouth, FluteResponse
from submediant.luthier_acoustic_models import PipeBoundary
from submediant.wind_acoustics import BoreSolver, Cylinder, JetAperture, JetQuadrature


class ApertureTests(unittest.TestCase):
    def setUp(self):
        self.stories = {s.path.stem: s for s in read_stories() if s.path.parent.name == 'aperture'}

    def test_phase_fails_on_wrong_direction(self):
        class Backward(JetQuadrature):
            def resolve(self, *args):
                x, y = super().resolve(*args)
                return x, -y

        class Broken(AcceptanceConfig):
            def get_jet_quadrature_class(self): return Backward

        with self.assertRaisesRegex(AssertionError, 'expected known_error'):
            new_runner(Broken).run(self.stories['prefix_phase'])

    def test_different_capture_cannot_replace_paired_target(self):
        rows = capture('xa24')
        rows[0][-1] = rows[5][-1]
        with patch('acceptance.aperture.capture', side_effect=lambda n: rows if n == 'xa24' else capture(n)):
            with self.assertRaisesRegex(AssertionError, 'expected error_m_s'):
                new_runner().run(self.stories['prefix_phase'])

    def test_blind_port_and_end_load_must_be_active(self):
        class NoPort(BoreSolver):
            def impedance(self, sections, *args):
                return super().impedance([replace(s, port=None) for s in sections], *args)

        class Release(PipeBoundary):
            def reflection(self, mode, hz, **kwargs):
                return super().reflection('NONE', hz, **kwargs)

        class Broken(AcceptanceConfig):
            def get_bore_solver_class(self): return NoPort
            def get_pipe_boundary_class(self): return Release

        runner = new_runner(Broken)
        for name, metric in [('cork_depth', 'relative_error'), ('foot_extension', 'radii_error')]:
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, 'expected '+metric):
                runner.run(self.stories[name])

    def test_fixed_area_or_centered_stream_is_insufficient(self):
        class Fixed(FluteResponse):
            def source_flow(self, mouth, hz):
                return super().source_flow(replace(mouth, area_m2=90e-6), hz)

        class Centered(FluteResponse):
            def foot_harmonics(self, mouth, jet, *args):
                return super().foot_harmonics(mouth, replace(jet, offset=0.), *args)

        for solver, metric in [(Fixed, 'tuning_error_hz'), (Centered, 'ratio_error')]:
            class Broken(AcceptanceConfig):
                def get_flute_response_class(self): return solver

            with self.subTest(solver=solver), self.assertRaisesRegex(AssertionError, 'expected '+metric):
                new_runner(Broken).run(self.stories['mouth_opening'])

    def test_reject_missing_reflection_aliased_harmonics_and_invalid_area(self):
        flute = get_injector(BoundaryConfig()).inject(FluteResponse)
        tube = Cylinder(.54, .009)
        with self.assertRaisesRegex(ValueError, 'Missing reflection'):
            flute.correction_radii(tube, np.array([40., 50.]), np.full(2, flute.bore.characteristic(tube)))
        with self.assertRaisesRegex(ValueError, 'Invalid harmonics'):
            flute.foot_harmonics(FluteMouth(tube, 55e-6, .006), JetAperture(1.), 270., .8, 8, (1, 4))
        with self.assertRaisesRegex(ValueError, 'Invalid mouth'):
            FluteMouth(tube, float('nan'), .006)
