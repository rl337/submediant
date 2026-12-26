"""Exercise circuit and free-reed boundaries with deliberately defective providers."""
from dataclasses import replace
from math import hypot
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.air_supply import FreeReed, SupplyConfig, TonguePair, WindChest, WindSupply


class SupplyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stories = {s.id: s for s in read_stories() if s.path.parent.name == "supply"}

    def test_pressure_bounds_and_initial_state(self):
        solver = get_injector(SupplyConfig()).inject(WindSupply)
        chest = WindChest(700., 7e-8, 2e-8, 3e-6, 4e-6, .0002)
        with self.assertRaises(ValueError):
            replace(chest, chest_m3_pa=0.)
        for demands, subdivisions in (([np.nan], 2), ([-.1], 2), ([1.], 1), ([0.], 0)):
            with self.assertRaises(ValueError):
                solver.trace(chest, demands, .001, subdivisions, shared=True)
        idle, loaded = solver.trace(chest, [0., .0001, 0.], .001, 3, shared=False)
        np.testing.assert_array_equal(idle, np.zeros(4))
        np.testing.assert_array_equal(loaded[:2], [0., 0.])
        self.assertLess(loaded[2], loaded[3])
        self.assertLess(loaded[3], 0.)

    def test_slot_symmetry_slope_and_domain(self):
        solver = get_injector(SupplyConfig()).inject(FreeReed)
        pair = TonguePair(60e-6, .012, .002, -170e-6, 270., 330., 1e-5, 90., 36., 2500.)
        z, delta = 90e-6, 1e-9
        area, slope = solver.opening(pair, z)
        self.assertEqual(solver.opening(pair, -z), (area, -slope))
        diff = solver.opening(pair, z+delta)[0]-solver.opening(pair, z-delta)[0]
        self.assertAlmostEqual(diff/(2*delta), slope, places=10)
        self.assertEqual(solver.flow(pair, z, 0.), 0.)
        with self.assertRaises(ValueError):
            replace(pair, gap_m=0.)
        for pressure, load in ((0., 1.), (500., np.nan), (500., 1.1)):
            with self.assertRaises(ValueError):
                solver.mode(pair, pressure, load)

    def test_crossed_and_constant_regulators_fail(self):
        class Crossed(WindSupply):
            def trace(self, *args, shared):
                return super().trace(*args, shared=True)

        class Frozen(WindSupply):
            def trace(self, *args, shared):
                pressure, _ = super().trace(*args, shared=False)
                return pressure, pressure

        class Shared(AcceptanceConfig):
            def get_wind_supply_class(self): return Crossed

        class Constant(AcceptanceConfig):
            def get_wind_supply_class(self): return Frozen

        with self.assertRaisesRegex(AssertionError, "idle_pa"):
            new_runner(Shared).run(self.stories["taloneth_chest_isolation"])
        with self.assertRaisesRegex(AssertionError, "pressure_error_pa"):
            new_runner(Constant).run(self.stories["taloneth_chest_recovery"])

    def test_tip_only_reed_fails_flow_and_threshold(self):
        class TipReed(FreeReed):
            def opening(self, pair, offset_m):
                radius = hypot(pair.gap_m, offset_m)
                return pair.width_m*radius, pair.width_m*offset_m/radius

        class Tip(AcceptanceConfig):
            def get_free_reed_class(self): return TipReed

        runner = new_runner(Tip)
        with self.assertRaisesRegex(AssertionError, "relative_error"):
            runner.run(self.stories["taloneth_tongue_flow"])
        with self.assertRaisesRegex(AssertionError, "error_pa"):
            runner.run(self.stories["taloneth_tongue_onset"])

    def test_pitch_shift_fails_even_when_span_is_preserved(self):
        class OctaveReed(FreeReed):
            def mode(self, *args, **kwargs):
                growth, hz = super().mode(*args, **kwargs)
                return growth, 2*hz

        class Octave(AcceptanceConfig):
            def get_free_reed_class(self): return OctaveReed

        with self.assertRaisesRegex(AssertionError, "isolated_error_cents"):
            new_runner(Octave).run(self.stories["taloneth_tongue_span"])

    def test_disconnected_and_nonfinite_modes_fail(self):
        class DetachedReed(FreeReed):
            def mode(self, pair, pressure_pa, participation=None):
                return super().mode(pair, pressure_pa)

        class InvalidReed(FreeReed):
            def mode(self, pair, pressure_pa, participation=None):
                if participation == .5:
                    return np.nan, 270.
                return super().mode(pair, pressure_pa, participation)

        class Disconnected(AcceptanceConfig):
            def get_free_reed_class(self): return DetachedReed

        class Invalid(AcceptanceConfig):
            def get_free_reed_class(self): return InvalidReed

        story = self.stories["taloneth_tongue_span"]
        with self.assertRaisesRegex(AssertionError, "error_cents"):
            new_runner(Disconnected).run(story)
        with self.assertRaisesRegex(AssertionError, "Invalid mode evidence"):
            new_runner(Invalid).run(story)
