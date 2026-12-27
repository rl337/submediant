"""Check boundary cases and adverse substitutions for spatial observations."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bow_spatial import BowLoop, ModalGrid, MovingStop, PinnedPair, StickCrossing


class BowSpatialTests(unittest.TestCase):
    def test_unilateral_contact_and_clock(self):
        services = get_injector(AcceptanceConfig())
        stop = services.inject(MovingStop)
        self.assertEqual(stop._contact(-.001, .0005, .001, 1000), 0.)
        self.assertAlmostEqual(stop._contact(.001, .001, .001, 1000), 1.)
        pair = PinnedPair(.65, 70., .002, .001, .75, 500.)
        for position, clock in ((1., 24000.), (.5, 1.), (np.nan, 24000.)):
            with self.assertRaises(ValueError):
                stop.pair(pair, .005, 2e4, clock, [position], [1.])

    def test_stationary_stick(self):
        crossing = get_injector(AcceptanceConfig()).inject(StickCrossing)
        loads = crossing.sweep(1., 4e3, .005, .8, 24000, np.zeros(50), 2)
        np.testing.assert_allclose(loads, .5, rtol=1e-12)

    def test_reject_adverse_substitutions(self):
        class FixedStop(MovingStop):
            def pair(self, pair, mass_kg, stiffness_n_m, rate_hz, positions, forces_n):
                return super().pair(pair, mass_kg, stiffness_n_m, rate_hz,
                                    np.full_like(positions, positions[0]), forces_n)

        class NoFloor(BowLoop):
            def pitch(self, rate, requested_hz, position, correction, minimum, pole):
                return super().pitch(rate, requested_hz, position, correction, 0., pole)

        class Vented(ModalGrid):
            def plate(self, *args):
                return super().plate(*args[:-1], 0.)

        class Static(StickCrossing):
            def sweep(self, load_n, support_n_m, mass_kg, drag_ns_m, rate, tilt_m, substeps):
                return np.array([self.ribbon.distribute(load_n, [g, -g], [support_n_m]*2)
                                 for g in tilt_m])

        class Wrong(AcceptanceConfig):
            def get_moving_stop_class(self): return FixedStop
            def get_bow_loop_class(self): return NoFloor
            def get_modal_grid_class(self): return Vented
            def get_stick_crossing_class(self): return Static

        stories = {s.id: s for s in read_stories()}
        for name in ('sliding_network', 'clamped_return', 'stick_crossing', 'spatial_modes'):
            with self.subTest(story=name):
                story = stories['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Wrong).run(story)
