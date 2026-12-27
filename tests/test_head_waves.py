import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.head_waves import (HeadResponse, HeadWaveConfig, RingingModes, SurfaceSheet,
                                   SurfaceSpectrum)


class HeadWaveTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(HeadWaveConfig())

    def test_strict_cutoff_and_symmetry(self):
        sheet = SurfaceSheet(.2, .2, 1., 500., .1)
        solver = self.services.inject(SurfaceSpectrum)
        limit = solver.frequency(sheet, 1, 2)
        self.assertEqual(set(solver.retained(sheet, limit)), {(1, 1)})
        above = np.nextafter(limit, np.inf)
        self.assertEqual(set(solver.retained(sheet, above)), {(1, 1), (1, 2), (2, 1)})
        with self.assertRaises(ValueError):
            SurfaceSheet(1., 1., 1., 0., 0.)

    def test_state_and_clock(self):
        modes = self.services.inject(RingingModes)
        initial = np.array([1j])
        trace, end = modes.advance(initial, [[1], [1], [1]], 4)
        np.testing.assert_allclose(trace[:, 0], [1j, -1.], atol=1e-15)
        np.testing.assert_allclose(end, [-1j], atol=1e-15)
        np.testing.assert_array_equal(initial, [1j])
        with self.assertRaises(ValueError):
            modes.advance(initial, [[1], [2]], 4)

    def test_adverse_substitutions(self):
        class Linear(HeadResponse):
            def ring(self, mass, k, cubic, loss, energy, rate, frames):
                return super().ring(mass, k, 0., loss, energy, rate, frames)

        class Restart(RingingModes):
            def advance(self, initial, frequencies_hz, rate_hz):
                return super().advance(np.ones_like(initial), frequencies_hz, rate_hz)

        class DryTruncated(SurfaceSpectrum):
            def frequency(self, sheet, m, n, fluid_kg_m3=0.):
                return super().frequency(sheet, m, n)

            def retained(self, sheet, limit_hz):
                values = super().retained(sheet, limit_hz)
                return {k: v for k, v in values.items() if max(k) <= 256}

        class Adverse(AcceptanceConfig):
            def get_head_response_class(self): return Linear
            def get_ringing_modes_class(self): return Restart
            def get_surface_spectrum_class(self): return DryTruncated

        stories = {s.id: s for s in read_stories()}
        for key in ('tom_split', 'kettle_pedal', 'air_mesh', 'sheet_cutoff'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Adverse).run(story)
