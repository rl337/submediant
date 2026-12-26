"""Check stage units, active injection and invalid tine calibrations."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.tine_response import (Coil, FeedbackDelay, MagneticPickup, StrikeCurve,
                                      TineBank, TineResponseConfig)


class TineResponseTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(TineResponseConfig())

    def test_units_and_free_motion(self):
        bank = self.services.inject(TineBank)
        x, side, bar = bank.ring(8000, 4, [2000, 1000, 400], [0]*3, 0., 0.)
        np.testing.assert_allclose(x, [0., -1., 0., 1.], atol=1e-14)
        np.testing.assert_array_equal(side, np.zeros(4))
        np.testing.assert_array_equal(bar, np.zeros(4))
        pickup = self.services.inject(MagneticPickup)
        coil = Coil(1., .2)
        level = pickup.levels(coil, [.5], 3)
        faster = pickup.levels(coil, [.5], 3, 2.)
        np.testing.assert_allclose(faster-level, 20*np.log10(2.))
        loop = self.services.inject(FeedbackDelay)
        self.assertAlmostEqual(loop.tune(24000, 3000., 0.), 8.)

    def test_input_limits(self):
        with self.assertRaises(ValueError):
            self.services.inject(TineBank).ring(8000, 4, [4000, 1000, 400], [0]*3, 1., 0.)
        with self.assertRaises(ValueError):
            self.services.inject(MagneticPickup).estimate([1., 1.], np.ones((2, 2)), Coil(1., .2))
        with self.assertRaises(ValueError):
            self.services.inject(StrikeCurve).excursions([1.01], 1., 1.)
        with self.assertRaises(ValueError):
            self.services.inject(FeedbackDelay).tune(24000, 1000., 1.)

    def test_substitutes(self):
        class NoDrive(TineBank):
            def ring(self, rate, frames, frequencies, losses, side_share, drive):
                return super().ring(rate, frames, frequencies, losses, side_share, 0.)

        class Unfitted(MagneticPickup):
            def estimate(self, excursions_mm, levels_db, initial, angular_speed=1.):
                return initial

        class Linear(StrikeCurve):
            def excursions(self, strengths, full_mm, exponent):
                return super().excursions(strengths, full_mm, 1.)

        class PlainDelay(FeedbackDelay):
            def tune(self, rate, hz, pole):
                return rate/hz

        class Broken(AcceptanceConfig):
            def get_tine_bank_class(self): return NoDrive
            def get_magnetic_pickup_class(self): return Unfitted
            def get_strike_curve_class(self): return Linear
            def get_feedback_delay_class(self): return PlainDelay

        stories = {s.id: s for s in read_stories()}
        for key in ['bar', 'pickup', 'strikes', 'delay']:
            with self.subTest(key=key):
                story = stories['taloneth_tine_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
