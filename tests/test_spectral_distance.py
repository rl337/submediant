"""Check spectral alignment, endpoint padding and provider replacement."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.hammer import HammerSessions
from submediant.struck_bar_response import StruckBarRenderer
from submediant.spectral_distance import SpectralDistance, SpectralDistanceConfig


class SpectralDistanceTests(unittest.TestCase):
    def setUp(self):
        self.meter = get_injector(SpectralDistanceConfig()).inject(SpectralDistance)

    def test_short_last_window_and_silence(self):
        # A unit impulse at frame 2 has Hann weight one in the first
        # frame, one half in the second and zero in the last.
        row = self.meter.compare(np.array([0., 0., 1.]), np.zeros(3), 4)
        self.assertEqual(row.frames, 3)
        self.assertAlmostEqual(row.linear, .5)
        self.assertAlmostEqual(row.logarithmic, (np.log(1e5)+np.log(.5e5))/3)

    def test_positive_subfloor_values_are_distinct(self):
        x = np.array([0., 1e-9])
        self.assertAlmostEqual(self.meter.compare(x, x*2, 4).logarithmic, np.log(2)/2)

    def test_invalid_observations(self):
        for x, y, n in [([], [], 8), ([0.], [0., 0.], 8), ([np.nan], [1.], 8),
                        ([0.], [1.], 7), ([0.], [1.], 0), ([[1.]], [[1.]], 8)]:
            with self.subTest(n=n), self.assertRaises(ValueError):
                self.meter.compare(np.array(x), np.array(y), n)

    def test_broken_bindings_change_the_stories(self):
        class MissingLog(SpectralDistance):
            def compare(self, *args):
                return replace(super().compare(*args), logarithmic=0.)

        class WrongFilter(HammerSessions):
            def resolve(self, factor, lowpass, equiripple):
                return super().resolve(factor, lowpass, False)

        class HalfGain(StruckBarRenderer):
            def kernels(self, response):
                contact, kernels = super().kernels(response)
                return contact, tuple(.5*k for k in kernels)

        class Broken(AcceptanceConfig):
            def get_candidate_renderer_class(self): return HalfGain
            def get_spectral_distance_class(self): return MissingLog
            def get_hammer_sessions_class(self): return WrongFilter

        stories = {s.id: s for s in read_stories()}
        for slug, metric in [('spectral_windows', 'reference_error'), ('quiet_tail', 'tail_log'),
                             ('bar_octaves', 'omit_ppm'), ('hammer_budget', 'rejection_gain_db')]:
            with self.subTest(slug=slug), self.assertRaisesRegex(AssertionError, 'expected '+metric):
                new_runner(Broken).run(stories['taloneth_'+slug])
