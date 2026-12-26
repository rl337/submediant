"""Controls for paired dry, separate-power and combined onset timing."""
from dataclasses import replace
import unittest

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_acoustics import WindAcousticsConfig
from submediant.wind_hiss import WindHiss


class WindHissTests(unittest.TestCase):
    def test_signed_shifts_preserve_take_pairing_and_units(self):
        model = get_injector(WindAcousticsConfig()).inject(WindHiss)
        # At both ramps, separate power leads by one millisecond in two
        # takes and trails by nine in the third. Median outputs alone tie.
        dry = ((2., 3., 4.), (8., 9., 10.))
        separate = ((11., 2., 3.), (17., 8., 9.))
        wet = ((13., 4., 5.), (19., 10., 11.))
        result = model.predict_ms((3., 9.), dry, dry, separate, wet, 6.)
        self.assertEqual(result.separate_ms, 5.)
        self.assertEqual(result.combined_ms, 7.)
        for invalid in (wet[:1], (wet[0], (5.,)), (wet[0], (0., float("nan"), 1.))):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                model.predict_ms((3., 9.), dry, dry, separate, invalid, 6.)

    def test_missing_interference_stops_before_forecasting(self):
        class Independent(WindHiss):
            def energy(self, dry, noise, cross):
                return super().energy(dry, noise, 0.)

        class Control(AcceptanceConfig):
            def get_wind_hiss_class(self): return Independent

        for name in ("taloneth_breath_interference", "taloneth_hiss_transfer"):
            story = next(s for s in read_stories() if s.id == name)
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, "interference_grid.*misses"):
                new_runner(Control).run(story)

    def test_one_bad_forecast_does_not_hide_behind_medians(self):
        class Outlier(WindHiss):
            def predict_ms(self, ramps_ms, pressure, dry, separate, combined, ramp_ms):
                result = super().predict_ms(ramps_ms, pressure, dry, separate, combined, ramp_ms)
                if ramp_ms == 12:
                    return replace(result, combined_ms=result.combined_ms+1.)
                return result

        class Control(AcceptanceConfig):
            def get_wind_hiss_class(self): return Outlier

        story = next(s for s in read_stories() if s.id == "taloneth_hiss_transfer")
        with self.assertRaisesRegex(AssertionError, "near_signed_us"):
            new_runner(Control).run(story)
