"""Test gain, phase wrapping and sensitivity to an injected null correction."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_feedback import FeedbackCorrection, FeedbackMeterConfig, FeedbackReading, ModeBand


def reading(gain, angle):
    band = ModeBand(1+0j, 1., gain)
    return FeedbackReading(band, band, angle)


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.provider = get_injector(FeedbackMeterConfig()).inject(FeedbackCorrection)

    def test_recover_gain_and_circular_phase(self):
        ramps = np.repeat([10., 20.], 4)
        angles = np.tile(np.arange(4)*np.pi/2, 2)
        rows = [reading(np.exp(a), a) for a in angles]
        shifted = [reading(np.exp(a), a+2*np.pi) for a in angles]
        for phase, target in [(True, np.sin(angles)), (False, angles-angles.mean())]:
            fit = self.provider.fit(ramps, rows, (target+ramps)[:, None], phase=phase, penalty=0.)
            np.testing.assert_allclose(self.provider.predict(fit, ramps, shifted)[:, 0], target, atol=1e-12)

    def test_unresolved_inputs(self):
        for phase, row in [(True, reading(1., None)), (False, reading(0., 1.))]:
            with self.assertRaisesRegex(ValueError, 'Unresolved'):
                self.provider.fit([1, 1, 2], [row]*3, np.ones((3, 1)), phase=phase, penalty=1.)

    def test_ignoring_bore_changes_results(self):
        class Ignored(FeedbackCorrection):
            def predict(self, *args):
                return np.zeros_like(super().predict(*args))

        class Broken(AcceptanceConfig):
            def get_feedback_correction_class(self): return Ignored

        for story in read_stories():
            if story.id in ('taloneth_bore_forecast_phase', 'taloneth_bore_forecast_growth',
                            'taloneth_incoming_phase', 'taloneth_incoming_growth'):
                with self.subTest(story=story.id), self.assertRaisesRegex(AssertionError, 'expected (fresh|net)_'):
                    new_runner(Broken).run(story)
