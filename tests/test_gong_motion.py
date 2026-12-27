import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.gong_motion import GongMotionConfig, HarmonicExchange, StressModes


class GongTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(GongMotionConfig())

    def test_stress_domain(self):
        modes = self.services.inject(StressModes)
        drive = np.zeros((32, 2))
        with self.assertRaises(ValueError):
            modes.advance([100., 200.], [[[1., 2.], [0., 1.]]], drive, 24000)
        with self.assertRaises(ValueError):
            modes.strike(1e-7, 24000, 1.)
        empty = modes.advance([100., 200.], np.zeros((2, 2, 2)), drive, 24000)
        np.testing.assert_array_equal(empty.displacement, drive)
        np.testing.assert_array_equal(empty.velocity, drive)

    def test_initial_frame(self):
        pair = self.services.inject(HarmonicExchange)
        np.testing.assert_array_equal(pair.trace(.6, 1., True, .002, 1), [[.6, 0.]])
        with self.assertRaises(ValueError):
            pair.trace(.6, 1., True, 0., 5)

    def test_adverse_controls(self):
        class WeakField(StressModes):
            def advance(self, frequencies_hz, fields, force, rate_hz):
                return super().advance(frequencies_hz, fields*.5, force, rate_hz)

        class FeedForward(HarmonicExchange):
            def trace(self, initial, gain_per_s, reciprocal, step_s, count):
                return super().trace(initial, gain_per_s, False, step_s, count)

        class Broken(AcceptanceConfig):
            def get_stress_modes_class(self): return WeakField
            def get_harmonic_exchange_class(self): return FeedForward

        stories = {s.id: s for s in read_stories()}
        for name in ('gong_launch', 'gong_duration', 'pan_budget'):
            with self.subTest(name=name):
                story = stories['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
