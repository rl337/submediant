"""Check independent centering, known slopes and failures hidden by aggregate errors."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_acoustics import JetQuadrature, WindAcousticsConfig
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

    def test_fractional_windows_share_the_same_origin_as_the_raw_fit(self):
        meter = get_injector(WindAcousticsConfig()).inject(JetQuadrature)
        omega = 2*np.pi*1310/48000
        velocity = np.random.default_rng(23).normal(size=(6, 48))
        phase = omega*np.arange(48)
        sums = velocity @ np.column_stack((np.cos(phase), np.sin(phase)))
        full = meter.measure(velocity, 48000, 1310)
        np.testing.assert_allclose(meter.resolve(sums, 48, 48000, 1310),
                                   (full.cosine_m_s, full.sine_m_s), atol=1e-14, rtol=0.)
        with self.assertRaises(ValueError):
            meter.resolve([[1., 0.]], 1, 48000, 1310)
        with self.assertRaises(ValueError):
            meter.resolve([[1., np.nan]], 48, 48000, 1310)

    def test_modal_amplitude_ignores_phase_but_signed_fit_retains_it(self):
        amplitude = self.ramps*np.exp([-1., 1., -1., 1.])
        modes = np.column_stack((amplitude, np.zeros(4), amplitude))
        energy = self.model.fit(self.ramps, modes, self.errors, signed=False, penalty=0., modal=True)
        np.testing.assert_allclose(self.model.predict(energy, [2.], [[0., -2*np.exp(.5), 7.]]),
                                   [[1.]], atol=1e-12)
        with self.assertRaisesRegex(ValueError, "Missing modal amplitude"):
            self.model.predict(energy, [2.], [[0., 0., 7.]])
        modes = np.array([[-1., 0., 1.], [1., 0., 1.], [0., -1., 1.], [0., 1., 1.]])
        phase = self.model.fit(self.ramps, modes, self.errors, signed=True, penalty=1., modal=True)
        np.testing.assert_allclose(self.model.predict(phase, self.ramps, modes*2),
                                   np.array([[-4/3], [4/3]]*2), atol=1e-12)
        with self.assertRaisesRegex(ValueError, "positive prefix RMS"):
            self.model.predict(phase, [2.], [[1., 0., 0.]])

    def test_one_modal_error_cannot_hide_in_a_refuted_study(self):
        class Disturbed(JetCorrection):
            def predict(self, model, ramps_ms, velocities):
                result = super().predict(model, ramps_ms, velocities)
                if model.modal:
                    result[0, 0] += .1
                return result

        class Broken(AcceptanceConfig):
            def get_jet_correction_class(self): return Disturbed

        cases = {s.id: s for s in read_stories()}
        for name in ("taloneth_modal_strength", "taloneth_modal_direction"):
            with self.subTest(story=name), self.assertRaisesRegex(AssertionError, "residual_digest"):
                new_runner(Broken).run(cases[name])
