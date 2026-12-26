"""Check independent centering, known slopes and failures hidden by aggregate errors."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_acoustics import WindAcousticsConfig
from submediant.wind_forecast import JetCorrection


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.model = get_injector(WindAcousticsConfig()).inject(JetCorrection)
        self.ramps = np.array([1., 1., 4., 4.])
        self.errors = np.array([[98.], [102.], [-12.], [-8.]])

    def test_log_energy_trend_ignores_between_ramp_offsets(self):
        # log RMS is log duration plus a within-ramp disturbance of ±1.
        signals = np.zeros((4, 1, 2))
        signals[:, 0, 1] = self.ramps*np.exp([-1., 1., -1., 1.])
        fit = self.model.fit(self.ramps, signals, self.errors, signed=False, penalty=0.)
        actual = self.model.predict(fit, np.array([2.]), np.array([[[0., 2*np.exp(.5)]]]))
        np.testing.assert_allclose(actual, [[1.]], atol=1e-12)
        with self.assertRaisesRegex(ValueError, "Missing jet energy"):
            self.model.predict(fit, self.ramps, signals*0.)

    def test_signed_correction_penalizes_unscaled_sum(self):
        # The column of normalized means has norm squared four and dot product eight.
        jet = np.array([[[-1., 1.]], [[1., 1.]]]*2)
        fit = self.model.fit(self.ramps, jet, self.errors, signed=True, penalty=1.)
        np.testing.assert_allclose(self.model.predict(fit, self.ramps, jet*2),
                                   np.array([[-1.6], [1.6]]*2), atol=1e-12)
        with self.assertRaisesRegex(ValueError, "prefix width"):
            self.model.predict(fit, self.ramps, np.tile(jet, (1, 2, 1)))

    def test_isolated_bad_forecast_cannot_hide_behind_a_median(self):
        class BadTiming(JetCorrection):
            def predict(self, *args):
                correction = super().predict(*args)
                correction[0, 0] += 1.
                return correction

        class Control(AcceptanceConfig):
            def get_jet_correction_class(self): return BadTiming

        cases = {s.id: s for s in read_stories()}
        for name in ("taloneth_jet_strength", "taloneth_jet_direction"):
            with self.subTest(story=name), self.assertRaisesRegex(AssertionError, "fresh_residual_digest"):
                new_runner(Control).run(cases[name])
