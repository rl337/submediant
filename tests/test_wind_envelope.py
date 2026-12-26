"""Calibration boundaries and adverse controls for pressure-based onset."""
import unittest

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_acoustics import WindAcousticsConfig
from submediant.wind_envelope import PressureRise, WindEnvelope


class WindEnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.envelope = get_injector(WindAcousticsConfig()).inject(WindEnvelope)

    def test_integral_across_ramp_boundary(self):
        # 4 ms into an 8 ms ramp gives unit area. The 1 ms ramp
        # accumulates half that before reaching its plateau.
        integral = self.envelope.integrated
        self.assertEqual(integral(1., 6., 8., 6., 4.), 1.5)
        self.assertEqual(integral(8., 6., 1., 6., 1.5), 4.)
        self.assertEqual(integral(8., 12., 8., 6., 8.), 32**.5)
        with self.assertRaises(ValueError):
            integral(8., 0., 8., 6., 8.)

    def test_only_paired_finite_interior_calibration(self):
        rises = (PressureRise(10., 4., 2.), PressureRise(20., 6., 6.))
        self.assertEqual(self.envelope.linear(*rises, 15.), 9.)
        self.assertEqual(self.envelope.curved(rises, (3., 11.), 15.), 7.)
        for t in (9., 10., 20., 21.):
            with self.subTest(t=t), self.assertRaises(ValueError):
                self.envelope.curved(rises, (3., 11.), t)
            with self.subTest(t=t), self.assertRaises(ValueError):
                self.envelope.linear(*rises, t)
        for outputs in ((0.,), (0., -1.), (0., float("nan"))):
            with self.subTest(outputs=outputs), self.assertRaises(ValueError):
                self.envelope.curved(rises, outputs, 15.)
        with self.assertRaises(ValueError):
            self.envelope.curve((10., 10., 20.), (2., 3., 4.), 15.)

    def test_same_order_cannot_mask_a_delayed_prediction(self):
        class Late(WindEnvelope):
            def linear(self, *args):
                return super().linear(*args)+20.

            def curved(self, *args):
                return super().curved(*args)+20.

        class Control(AcceptanceConfig):
            def get_wind_envelope_class(self): return Late

        stories = {s.id: s for s in read_stories()}
        for name, metric in (("taloneth_pressure_growth", "pooled_us"), ("taloneth_breath_curve", "near_us")):
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Control).run(stories[name])

    def test_one_bad_ramp_cannot_hide_behind_the_median(self):
        class FarOutlier(WindEnvelope):
            def curved(self, points, outputs_ms, ramp_ms):
                onset = super().curved(points, outputs_ms, ramp_ms)
                if ramp_ms == 14 and points[0].early_ms == 7:
                    return onset+1000.
                return onset

        class Control(AcceptanceConfig):
            def get_wind_envelope_class(self): return FarOutlier

        story = next(s for s in read_stories() if s.id == "taloneth_breath_curve")
        with self.assertRaisesRegex(AssertionError, "far_residuals_us"):
            new_runner(Control).run(story)
