import unittest

import numpy as np
from pyiv import get_injector
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bar_bending import BarBendingConfig, BarSection, GridModes, PlateScale, ThickBar
from submediant.bar_geometry import UndercutShape


class BendingTests(unittest.TestCase):
    def test_domains(self):
        services = get_injector(BarBendingConfig())
        with self.assertRaises(ValueError):
            services.inject(PlateScale).fit([1., 2.], [1.], 1e9)
        with self.assertRaises(ValueError):
            services.inject(GridModes).align(np.zeros((1, 5, 2)), np.zeros((3, 3, 2)))
        with self.assertRaises(ValueError):
            section = BarSection(UndercutShape(.2, .5), .01, 12e9, 750., .3)
            services.inject(ThickBar).frequencies(section, .3, 3)

    def test_substitution(self):
        class Shifted(ThickBar):
            def tune(self, section, fundamental_hz, bounds_m, elements, **options):
                length, spectrum = super().tune(section, fundamental_hz, bounds_m, elements, **options)
                spectrum[1:] *= 1.1
                return length, spectrum

        class WrongMaterial(PlateScale):
            def fit(self, nominal_hz, observed_hz, nominal_pa):
                return nominal_pa

        class Inverted(GridModes):
            def align(self, reference, measured):
                order, aligned, mapped = super().align(reference, measured)
                return order, -aligned, mapped

        class Broken(AcceptanceConfig):
            def get_thick_bar_class(self): return Shifted
            def get_plate_scale_class(self): return WrongMaterial
            def get_grid_modes_class(self): return Inverted

        stories = {s.id: s for s in read_stories()}
        for key in ('thick_bar', 'plate_modulus', 'plate_edges', 'plate_grid'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
