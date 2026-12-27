from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.arrayports import sector, strike
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.array_ports import AngularField, ArrayPortsConfig, StrikePower


class ArrayPortsTests(unittest.TestCase):
    def test_singular_geometry_and_permutation(self):
        service = get_injector(ArrayPortsConfig()).inject(AngularField)
        points, p, mask = sector(2)
        outside = points[mask]
        with self.assertRaises(ValueError):
            service.predict(np.ones((20, 3)), p[:20], outside)
        with self.assertRaises(ValueError):
            service.predict(points*2, p, outside)
        np.testing.assert_allclose(service.predict(points[~mask][::-1], p[~mask][::-1], outside),
                                   p[mask], rtol=0, atol=1e-10)

    def test_missing_support_or_landmark(self):
        service = get_injector(ArrayPortsConfig()).inject(StrikePower)
        signals, _ = strike(100)
        with self.assertRaises(ValueError):
            service.measure(*signals[:, :1599], 50000, 500, 1000)
        signals[0, 70] = 5
        with self.assertRaises(ValueError):
            service.measure(*signals, 50000, 500, 1000)

    def test_injected_proxies(self):
        class Magnitude(AngularField):
            def predict(self, directions, pressure, targets):
                return abs(super().predict(directions, pressure, targets))

        class Motion(StrikePower):
            def measure(self, *args):
                reading = super().measure(*args)
                return replace(reading, left_db=reading.velocity_db)

        class Adverse(AcceptanceConfig):
            def get_angular_field_class(self): return Magnitude
            def get_strike_power_class(self): return Motion

        for name in ('taloneth_angular_field', 'taloneth_strike_power'):
            story = next(s for s in read_stories() if s.id == name)
            new_runner().run(story)
            with self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(Adverse).run(story)
