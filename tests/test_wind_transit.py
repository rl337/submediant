"""Flight-time units, physical bounds and calibration controls."""
import unittest

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_acoustics import JetTransit, JetClock, WindAcousticsConfig


class TransitTests(unittest.TestCase):
    def test_midpoint_delay_and_bounds(self):
        clock = get_injector(WindAcousticsConfig()).inject(JetClock)
        self.assertAlmostEqual(clock.onset_ms(20., 2., 7., 10.), 16.)
        self.assertEqual(clock.onset_ms(20., 2., 0., 10.), 12.)
        for fraction in (0., -1., 1.01, float("nan")):
            with self.assertRaises(ValueError):
                JetTransit(fraction)
        for distance, speed in ((-1., 5.), (2., 0.), (1., float("inf"))):
            with self.assertRaises(ValueError):
                clock.onset_ms(20., 2., distance, speed)

    def test_wrong_convection_fraction_changes_the_held_predictions(self):
        class Faster(AcceptanceConfig):
            def get_jet_transit(self): return JetTransit(.35)

        story = next(s for s in read_stories() if s.id == "taloneth_flute_travel")
        with self.assertRaisesRegex(AssertionError, "travel_us"):
            new_runner(Faster).run(story)
