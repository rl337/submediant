"""Subsample and paired-delay controls independent of captured flute attacks."""
import unittest

from pyiv import get_injector
from submediant.wind_acoustics import WindAcousticsConfig
from submediant.wind_lag import EnergyCrossing, RampCurve


class WindLagTests(unittest.TestCase):
    def test_bracket_and_signed_residuals(self):
        meter = get_injector(WindAcousticsConfig()).inject(EnergyCrossing)
        self.assertEqual(meter.frame(73, 0., .1), 72.)
        self.assertEqual(meter.frame(73, -1e308, 1e308), 72.5)
        for args in ((0, -.1, .1), (1, .1, .2), (1, -.1, 0.), (1, -.1, float('inf'))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                meter.frame(*args)

    def test_median_preserves_the_pairing(self):
        # Both output medians equal the pressure medians. The paired delays are
        # -1, -1 and +9 ms, so the predicted sound leads pressure by 1 ms.
        model = get_injector(WindAcousticsConfig()).inject(RampCurve)
        pressure = ((2., 3., 4.), (8., 9., 10.))
        output = ((11., 2., 3.), (17., 8., 9.))
        self.assertAlmostEqual(model.predict_ms((3., 9.), pressure, output, 6.), 5.)
        with self.assertRaisesRegex(ValueError, "interior"):
            model.predict_ms((3., 9.), pressure, output, 10.)
        for invalid in (output[:1], (output[0], (1.,)), (output[0], (0., 1., -1.))):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                model.predict_ms((3., 9.), pressure, invalid, 6.)

    def test_variable_delay_alone_checks_meter_before_forecasting(self):
        from acceptance.catalog import read_stories
        from acceptance.config import AcceptanceConfig, new_runner

        class Rounded(EnergyCrossing):
            def frame(self, first_above, left, right):
                return round(super().frame(first_above, left, right))

        class Control(AcceptanceConfig):
            def get_energy_crossing_class(self): return Rounded

        story = next(s for s in read_stories() if s.id == "taloneth_variable_lag")
        with self.assertRaisesRegex(AssertionError, "step 1 fractional_crossing"):
            new_runner(Control).run(story)
