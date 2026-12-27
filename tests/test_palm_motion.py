import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.palm_motion import (ContactPatch, GestureResponse, Palm, PalmDamping,
                                     PalmMotionConfig, VibratingGrid)


class PalmTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(PalmMotionConfig())

    def test_missing_support_and_free_lattice(self):
        point = self.services.inject(ContactPatch)
        with self.assertRaises(ValueError):
            point.weights(0., 0., (False,)*4)
        for mask in range(1, 16):
            available = tuple(bool(mask & 1 << i) for i in range(4))
            weights = point.weights(.17, .61, available)
            self.assertAlmostEqual(sum(weights), 1.)
            self.assertTrue(np.all(weights >= 0))
            self.assertEqual(sum(weights[np.logical_not(available)]), 0.)
        grid = self.services.inject(VibratingGrid)
        with self.assertRaises(ValueError):
            grid.strike((3, 3), (.5, .5), .1, .9, [1.], [[1.]])
        trace = grid.strike((3, 3), (.5, .5), 8., 1., [1., 0., 0.], [[1.]])
        np.testing.assert_allclose(trace.sum(axis=(1, 2)), np.arange(1, 4)/8)

    def test_outside_head_and_nyquist(self):
        with self.assertRaises(ValueError):
            self.services.inject(PalmDamping).evolve(
                np.zeros(4), 200., 2., .1, .03, Palm(.12, .05, 0., 50.))
        with self.assertRaises(ValueError):
            self.services.inject(GestureResponse).render((500.,), 1., 1000, [1.], [1.])

    def test_adverse_injections(self):
        class LostLoad(ContactPatch):
            def distribute(self, weights, force):
                return .5*super().distribute(weights, force)

        class Narrow(VibratingGrid):
            def strike(self, shape, xy, mass, retention, force, footprint):
                return super().strike(shape, xy, mass, retention, force, [[1.]])

        class NoHand(PalmDamping):
            def evolve(self, state, hz, loss_per_s, radius_m, duration_s, palm):
                return super().evolve(state, hz, loss_per_s, radius_m, duration_s, None)

        class Dry(GestureResponse):
            def render(self, frequencies_hz, loss_per_s, rate, impulses, taps):
                return super().render(frequencies_hz, loss_per_s, rate, impulses, (1.,))

        class Broken(AcceptanceConfig):
            def get_contact_patch_class(self): return LostLoad
            def get_vibrating_grid_class(self): return Narrow
            def get_palm_damping_class(self): return NoHand
            def get_gesture_response_class(self): return Dry

        stories = {s.id: s for s in read_stories()}
        for event in ('contact_power', 'grid_strike', 'palm_angle', 'gesture_filter'):
            with self.subTest(event=event):
                story = stories['taloneth_'+event]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
