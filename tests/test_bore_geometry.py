"""Independent limits, joint power guards and substitutions through the story runner."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bore_geometry import ApertureLoad, ExponentialBore, NormalizedImpedance
from submediant.wind_acoustics import BoreSection, BoreSolver, Cylinder


class BoreGeometryTests(unittest.TestCase):
    def setUp(self):
        self.injector = get_injector(AcceptanceConfig())

    def test_cylinder_cutoff_and_evanescent_region(self):
        tube = Cylinder(.5, .007)
        bore = self.injector.inject(BoreSolver)
        horn = self.injector.inject(ExponentialBore)
        hz = bore.air.speed_m_s/(2*np.pi)
        expected = bore.impedance([BoreSection(tube)], hz, 0.)
        self.assertAlmostEqual(horn.impedance(tube, 0., 1.)/expected, 1.)
        zc = bore.characteristic(tube)
        self.assertAlmostEqual(horn.impedance(tube, 2., 1.)/zc, 1j/3)
        self.assertAlmostEqual(horn.impedance(tube, 4., 1.)/zc,
                               1j/(2+np.sqrt(3)/np.tanh(np.sqrt(3)/2)))
        self.assertAlmostEqual(horn.resonance(tube, 0., 0), np.pi)
        with self.assertRaises(ValueError):
            horn.resonance(tube, 1., -1)
        with self.assertRaises(ValueError):
            horn.impedance(tube, 1., np.nan)

    def test_active_combination_even_when_the_given_drive_consumes_power(self):
        load = self.injector.inject(ApertureLoad)
        with self.assertRaisesRegex(ValueError, 'Active'):
            load.apply([[1, 2], [2, 1]], [1, 1], 1., 0.)
        with self.assertRaisesRegex(ValueError, 'Nonreciprocal'):
            load.apply([[1, .5], [0, 1]], [1, 1], 1., .1)
        result = load.apply([[2j, 0], [0, 2]], [1j, 1j], .25, 0.)
        np.testing.assert_array_equal(result.pressure_pa, [-2, 2j])
        self.assertEqual(result.power_w, .25)

    def test_entrance_scale_is_explicit(self):
        reader = self.injector.inject(NormalizedImpedance)
        self.assertEqual(reader.read('130 3 -4', 'real-imag', 2.), ((130., 6-8j),))
        with self.assertRaises(ValueError):
            reader.read('130 3 -4', 'real-imag', 0.)

    def test_wrong_geometry_load_or_normalization_fails_the_stories(self):
        class Straight(ExponentialBore):
            def impedance(self, tube, slope, k):
                return super().impedance(tube, 0., k)

        class Uncoupled(ApertureLoad):
            def apply(self, impedance, *args):
                return super().apply(np.diag(impedance.diagonal()), *args)

        class UnitScale(NormalizedImpedance):
            def read(self, text, columns, scale):
                return super().read(text, columns, 1.)

        class Broken(AcceptanceConfig):
            def get_exponential_bore_class(self): return Straight
            def get_aperture_load_class(self): return Uncoupled
            def get_normalized_impedance_class(self): return UnitScale

        stories = {s.id: s for s in read_stories()}
        for name, metric in [('flare_response', 'reactance_error'), ('aperture_pressure', 'pressure_pa'),
                             ('resolve_steps', 'relative_error')]:
            story = stories['taloneth_'+name]
            new_runner(AcceptanceConfig).run(story)
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, 'expected '+metric):
                new_runner(Broken).run(story)
