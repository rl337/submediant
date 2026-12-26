"""Resolution, units, fresh loop state and substitution at the acceptance boundary."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.pluck_transfer import (ContactPatch, MovingString, PickEquilibrium,
                                        PluckResponse, PluckTransferConfig, PoleFlux)


class PluckTransferTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(PluckTransferConfig())

    def test_mask_does_not_hide_zero_gain(self):
        y = np.array([[0., 2., 1.]])
        estimated = self.services.inject(PluckResponse).recover([ContactPatch(.5, 0.)], y, .1)
        np.testing.assert_allclose(estimated, [0., np.nan, -1.], atol=1e-14)
        np.testing.assert_array_equal(y, [[0., 2., 1.]])
        with self.assertRaises(ValueError):
            ContactPatch(.01, .1).weights(3)

    def test_clearance_and_fixed_ends(self):
        with self.assertRaises(ValueError):
            self.services.inject(PoleFlux).change(.001, .002, .003, .003)
        pick = self.services.inject(PickEquilibrium)
        fixed = pick.solve(.001, (1., 0.), 1000., .4, 100., 0., -.5)
        self.assertAlmostEqual(fixed.force_n, .5)
        self.assertAlmostEqual(fixed.string_m[0], .0005)
        self.assertEqual(fixed.support_m, (0., 0.))
        with self.assertRaises(ValueError):
            pick.solve(.001, (1., 1.), 1000., .4, 100., 0., -.5)

    def test_causal_delay_and_reset(self):
        loop = self.services.inject(MovingString)
        drive = [1., 0., 0., 0., 0., 0.]
        for _ in range(2):
            y = loop.render(drive, [2.]*6, 1., 0., 1., .5)
            np.testing.assert_array_equal(y, [0., 0., 1., 0., .5, 0.])
        with self.assertRaises(ValueError):
            loop.render(drive, [1.]*6, 1., 0., 1., 1.)

    def test_stories_reject_adverse_substitutions(self):
        class FirstHand(PluckResponse):
            def recover(self, contacts, spectra, floor):
                return super().recover(contacts[:1], spectra[:1], floor)

        class Unsigned(PickEquilibrium):
            def solve(self, *args):
                return super().solve(*args[:-1], abs(args[-1]))

        class Stationary(PoleFlux):
            def change(self, *args):
                return 0.

        class Immediate(MovingString):
            def render(self, excitation, delay_samples, slew, *args):
                return super().render(excitation, delay_samples, 1., *args)

        class Broken(AcceptanceConfig):
            def get_pluck_response_class(self): return FirstHand
            def get_pick_equilibrium_class(self): return Unsigned
            def get_moving_string_class(self): return Immediate

        class SilentPickup(AcceptanceConfig):
            def get_pole_flux_class(self): return Stationary

        stories = {s.id: s for s in read_stories()}
        for slug, config in [('contact_nodes', Broken), ('pick_load', Broken),
                             ('pick_load', SilentPickup), ('anjok_move', Broken)]:
            with self.subTest(slug=slug, config=config.__name__):
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(config).run(stories['taloneth_'+slug])
