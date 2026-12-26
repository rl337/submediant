import unittest
from dataclasses import replace

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.guitar_scale import CourseFit
from submediant.pickup_observation import ElectricPickup, CircularRadiation, PickupObservationConfig


class PickupTests(unittest.TestCase):
    def test_geometry_and_empty_bank(self):
        services = get_injector(PickupObservationConfig())
        sensor = services.inject(ElectricPickup)
        for gap in (0., .001, np.inf):
            with self.assertRaises(ValueError):
                sensor.clearance_voltage([.001], gap, 1.)
        with self.assertRaises(ValueError):
            sensor.bar_voltage([[]], 1., 1., 1.)
        with self.assertRaises(ValueError):
            sensor.slot_current([0.], [0.], 1., 0., 2., 1.)
        with self.assertRaises(ValueError):
            services.inject(CircularRadiation).propagate([1., 1.], 100, 0., 1., 1., 343.)

    def test_unresolved_course(self):
        fitter = get_injector(AcceptanceConfig()).inject(CourseFit)
        for series, decay in (((200.,), 1.), ((200., 390.), 1.), ((200., 401.), -1.)):
            with self.assertRaises(ValueError):
                fitter.identify(.65, .001, 2e11, series, 1, decay)

    def test_adverse_substitutions(self):
        class Linear(ElectricPickup):
            def clearance_voltage(self, displacement_m, gap_m, bias_v):
                return bias_v*displacement_m/gap_m

            def bar_voltage(self, currents_a, ohms, farads, rate_hz):
                return super().bar_voltage(currents_a[:1], ohms, farads, rate_hz)

        class Fixed(CircularRadiation):
            def propagate(self, channels, hz, turns, radius_m, distance_m, sound_m_s):
                return super().propagate(channels, hz, 0., radius_m, distance_m, sound_m_s)

        class Lossless(CourseFit):
            def identify(self, *args):
                return replace(super().identify(*args), loss_tangent=0.)

        class Broken(AcceptanceConfig):
            def get_electric_pickup_class(self): return Linear
            def get_circular_radiation_class(self): return Fixed
            def get_course_fit_class(self): return Lossless

        stories = {s.id: s for s in read_stories()}
        for name in ('reed_bar', 'grand_clearance', 'scanner_orbit', 'course_fit'):
            with self.subTest(name=name):
                story = stories['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
