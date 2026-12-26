"""Boundary behavior and substitution checks for the isolated string components."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.string_release import (BridgeAttack, BridgeMode, BridgeResponse, CourseTransfer,
                                       CrownRelease, ForcePulse, PluckObservation, StringJunction,
                                       StringReleaseConfig)


class StringReleaseTests(unittest.TestCase):
    def test_boundaries(self):
        inj = get_injector(StringReleaseConfig())
        mode = BridgeMode(.01, 440., 5.)
        with self.assertRaises(ValueError):
            inj.inject(BridgeAttack).trace(mode, 44100, [0.], (ForcePulse(0, 2, .02),))
        with self.assertRaises(ValueError):
            inj.inject(CourseTransfer).recover((PluckObservation(.5, (1., .1)),), .05)
        with self.assertRaises(ValueError):
            inj.inject(StringJunction).reaction([0.], [0., 1.], 2, 1, 0)
        with self.assertRaises(ValueError):
            inj.inject(CrownRelease).commands(48000, 42, [np.nan], .5)

    def test_power_centroid(self):
        v = np.sin(2*np.pi*np.arange(240)*1000/48000)
        self.assertAlmostEqual(BridgeResponse(np.ones_like(v), v, 48000).centroid_hz, 1000)
        self.assertAlmostEqual(BridgeResponse(np.ones_like(v), v, 48000).impulse_ns, .005)

    def test_restart_at_next_fret(self):
        crown = get_injector(StringReleaseConfig()).inject(CrownRelease)
        commands = crown.commands(48000, 42., np.repeat([42., 41., 40.], 70), .5)
        np.testing.assert_array_equal(np.flatnonzero(np.diff(commands.high_loss[:, 0])),
                                      [69, 136, 139, 206])

    def test_adverse_bindings(self):
        class NoContacts(BridgeAttack):
            def trace(self, mode, rate_hz, pull_n, pulses):
                return super().trace(mode, rate_hz, pull_n, ())

        class NoTouch(CourseTransfer):
            def transfer(self, weights, position, open_hz, semitones, touch, damping_s_inv, duration_s):
                return super().transfer(weights, position, open_hz, semitones, touch, 0, duration_s)

        class Centered(StringJunction):
            def return_delays(self, transit_samples, position):
                return super().return_delays(transit_samples, .5)

        class Slow(CrownRelease):
            def commands(self, rate_hz, initial_pitch, pitches, speed):
                return super().commands(rate_hz, initial_pitch, pitches, .2)

        class Broken(AcceptanceConfig):
            def get_bridge_attack_class(self): return NoContacts
            def get_course_transfer_class(self): return NoTouch
            def get_string_junction_class(self): return Centered
            def get_crown_release_class(self): return Slow

        stages = {s.id: s for s in read_stories()}
        for name in ('bridge_contacts', 'course_landing', 'pick_tipping', 'crown_commands'):
            with self.subTest(name=name):
                story = stages['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
