"""Check unresolved runs and sensitivity to ignoring cancellation."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.dispersion_meter import DispersionConfig, DispersionMeter


class DispersionTests(unittest.TestCase):
    def test_silence_singleton_and_two_bin_runs(self):
        meter = get_injector(DispersionConfig()).inject(DispersionMeter)
        for spectrum in (np.zeros(5), np.array([1, 0, 1, 1, 0])):
            data = meter.measure(np.fft.irfft(spectrum), 24000, 5, 1e-7)
            np.testing.assert_array_equal(np.isnan(data.phase_rad), spectrum == 0)
            self.assertTrue(np.isnan(data.delay_s).all())
        with self.assertRaises(ValueError):
            meter.measure(np.ones(8), 24000, 6, 1e-7)

    def test_keeping_near_nulls_breaks_the_story(self):
        class Unmasked(DispersionMeter):
            def measure(self, response, rate_hz, bins, relative_floor):
                return super().measure(response, rate_hz, bins, 0.)

        class Broken(AcceptanceConfig):
            def get_dispersion_meter_class(self): return Unmasked

        story = next(s for s in read_stories() if s.id == 'taloneth_impulse_dispersion')
        with self.assertRaisesRegex(AssertionError, 'Changed phase or delay mask'):
            new_runner(Broken).run(story)
