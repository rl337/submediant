from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.partial_drift import PartialDriftConfig, PartialEnvelope
from submediant.partial_motion import PartialTracker


class PartialDriftTests(unittest.TestCase):
    def test_level_and_boundaries(self):
        service = get_injector(PartialDriftConfig()).inject(PartialEnvelope)
        t = np.arange(8000)/8000
        tone = np.cos(2*np.pi*(704*t-4*t*t))
        points = np.array([.1, .13, .16, .23, .26])
        original = tone.copy()
        for level in (.25, .6):
            measured = service.amplitudes(level*tone, 8000, 700., points, .08)
            np.testing.assert_allclose(measured, level, rtol=1e-5)
        service.amplitudes(tone, 8000, 700., points, .08)
        np.testing.assert_array_equal(tone, original)
        for signal, centers in ((np.zeros_like(tone), points), (tone, points[::-1]),
                                (tone, points-.1), (tone, points+.8)):
            with self.assertRaises(ValueError):
                service.amplitudes(signal, 8000, 700., centers, .08)

    def test_zero_motion_substitution(self):
        class Stationary(PartialTracker):
            def measure(self, *args):
                return tuple(replace(track, cents_per_second=0.)
                             for track in super().measure(*args))

        class Adverse(AcceptanceConfig):
            def get_partial_tracker_class(self): return Stationary

        story = next(s for s in read_stories() if s.id == 'taloneth_partial_drift')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)

    def test_multiple_carriers_reject_stationary_projection(self):
        class Fixed(PartialEnvelope):
            def harmonics(self, signal, rate_hz, nominal_hz, count, centers_s, width_s):
                tracks = self.tracker.measure(signal, rate_hz, nominal_hz, count, centers_s, width_s)
                return tuple(np.exp(-track.decay_per_second*centers_s) for track in tracks)

        class Adverse(AcceptanceConfig):
            def get_partial_envelope_class(self): return Fixed

        story = next(s for s in read_stories() if s.id == 'taloneth_moving_decay')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)
