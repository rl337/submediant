"""Confirm oscillator phase, partial resolution and adverse provider substitution."""
import unittest
from dataclasses import replace

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.partial_motion import (BridgePickup, PartialBank, PartialMotionConfig,
                                      PartialTracker, ResidualFit, StretchedPartials)


class PartialMotionTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(PartialMotionConfig())

    def test_phase_nyquist_and_fresh_state(self):
        bank = self.services.inject(PartialBank)
        amplitudes = np.ones((12, 4))
        original = amplitudes.copy()
        a = bank.render(2000., 0., 0., amplitudes, 8000)
        b = bank.render(2000., 0., 0., amplitudes, 8000)
        np.testing.assert_allclose(a, np.cos(np.arange(1, 13)*np.pi/2), atol=1e-13)
        np.testing.assert_array_equal(a, b)
        np.testing.assert_array_equal(original, amplitudes)

    def test_unresolved_input(self):
        with self.assertRaises(ValueError):
            self.services.inject(ResidualFit).project(np.ones(4), np.zeros(4), np.ones((2, 4)))
        with self.assertRaises(ValueError):
            self.services.inject(PartialTracker).measure(np.zeros(4000), 4000, 120, 1,
                                                         [.1, .2, .3], .1)
        with self.assertRaises(ValueError):
            self.services.inject(StretchedPartials).estimate([130., 240.])
        with self.assertRaises(ValueError):
            self.services.inject(BridgePickup).force([1.], [0.], [0.], 1.1)

    def test_phase_and_envelope_known_tone(self):
        t = np.arange(8000)/8000
        wave = np.cos(2*np.pi*440*t+.35)*np.exp(-2*t)
        track, = self.services.inject(PartialTracker).measure(
            wave, 8000, 442, 1, np.linspace(.1, .9, 51), .1)
        self.assertAlmostEqual(track.initial_hz, 440., places=4)
        self.assertAlmostEqual(track.cents_per_second, 0., places=4)
        self.assertAlmostEqual(track.decay_per_second, 2., places=4)

    def test_reject_substitutes(self):
        class IdealWire(StretchedPartials):
            def frequencies(self, first_hz, stiffness, count):
                return super().frequencies(first_hz, 0., count)

        class Stationary(PartialTracker):
            def measure(self, *args):
                return tuple(replace(t, cents_per_second=0.) for t in super().measure(*args))

        class Vertical(BridgePickup):
            def force(self, vertical_n, sideways_n, axial_n, sideways_gain):
                return super().force(vertical_n, sideways_n, axial_n, 0.)

        class Broken(AcceptanceConfig):
            def get_stretched_partials_class(self): return IdealWire
            def get_partial_tracker_class(self): return Stationary
            def get_bridge_pickup_class(self): return Vertical

        class DriftOnly(AcceptanceConfig):
            def get_partial_tracker_class(self): return Stationary

        class NoFit(ResidualFit):
            def project(self, target, candidate, components):
                return np.zeros(len(components)), candidate

        class SkipNoise(AcceptanceConfig):
            def get_residual_fit_class(self): return NoFit

        stories = {s.id: s for s in read_stories()}
        for key, config in [('partial_anchor', Broken), ('piano_bank', Broken),
                            ('decay_mask', DriftOnly), ('decay_mask', SkipNoise),
                            ('piezo_force', Broken)]:
            with self.subTest(key=key, config=config.__name__):
                story = stories['taloneth_'+key]
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(config).run(story)
