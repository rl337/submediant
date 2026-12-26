"""Prove the observations depend on the injected field and timing providers."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.duct_response import DuctField, FilterDelay, Frustum, MembraneLink, MembraneMotion
from submediant.pressure_analysis import CarrierPressure
from submediant.wind_acoustics import AirProperties


class DuctTests(unittest.TestCase):
    def test_domains(self):
        injector = get_injector(AcceptanceConfig())
        with self.assertRaises(ValueError):
            Frustum(.1, .01, .01).missing_volume()
        with self.assertRaises(ValueError):
            injector.inject(DuctField).field(Frustum(.5, .01, .02), AirProperties(), 500, .7, 0.)
        with self.assertRaises(ValueError):
            injector.inject(FilterDelay).seconds(24000, 3000, 48000)
        with self.assertRaises(ValueError):
            injector.inject(CarrierPressure).align(np.ones((3, 2)), 23000, 48000, .9)
        with self.assertRaises(ValueError):
            injector.inject(MembraneMotion).displacement(MembraneLink(.4, True), .7, 1., [0., 0.])

    def test_provider_substitutes(self):
        class Stale(DuctField):
            def field(self, *args):
                p, q = super().field(*args)
                return 1.05*p, q

            def chimney_mass(self, tube, air):
                return 0.

            def inlet_flow(self, path, air, hz, *, volume_m3=0., extra_m=0.):
                return super().inlet_flow(path, air, hz, extra_m=extra_m)

        class Fixed(FilterDelay):
            def seconds(self, *args):
                return 35e-6

        class Silent(MembraneMotion):
            def displacement(self, link, drive, seed, times):
                return np.array([np.sin(times), np.zeros_like(times)])

        class Late(CarrierPressure):
            def align(self, pairs, *args):
                return pairs[1:].mean(axis=1)

        class Broken(AcceptanceConfig):
            def get_duct_field_class(self): return Stale
            def get_filter_delay_class(self): return Fixed
            def get_membrane_motion_class(self): return Silent
            def get_carrier_pressure_class(self): return Late

        stories = {s.id: s for s in read_stories()}
        for key in ('cone_field', 'trill_chimney', 'apex_volume', 'loop_delay',
                    'dimo_reaction', 'carrier_window', 'intact_window'):
            with self.subTest(key=key), self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(Broken).run(stories['taloneth_'+key])
