import unittest
from dataclasses import replace

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.reed_ports import ReedPortsConfig, CapacitivePickup, ReedPorts, AirCell


class ReedPortsTests(unittest.TestCase):
    def test_gap_and_load(self):
        services = get_injector(ReedPortsConfig())
        pick = services.inject(CapacitivePickup)
        for displacement in ([], [[np.nan]], [[1.]], [[.5], [.5]]):
            with self.assertRaises(ValueError):
                pick.charge(displacement, shared=True)
        np.testing.assert_array_equal(pick.charge([[.5], [.5]], shared=False), [2.])
        for c, l, r in ((0., 1., 0.), (1., 0., 0.), (1., 1., -1.), (1., np.inf, 0.)):
            with self.assertRaises(ValueError):
                AirCell(c, l, r)

    def test_substitutions(self):
        class Mixed(CapacitivePickup):
            def charge(self, displacement, *, shared):
                return super().charge(displacement, shared=True)

        class Fixed(ReedPorts):
            def slot(self, pair, pressure_pa, load, hz):
                return super().slot(pair, pressure_pa, replace(load, resistance=2e6), hz)

            def supply(self, pair, pressure_pa, load):
                return super().supply(pair, pressure_pa, replace(load, compliance=7e-12))

        class Broken(AcceptanceConfig):
            def get_capacitive_pickup_class(self): return Mixed
            def get_reed_ports_class(self): return Fixed

        stories = {s.id: s for s in read_stories()}
        for name in ('reed_pickups', 'slot_transfer', 'cell_attack'):
            with self.subTest(name=name):
                story = stories['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
