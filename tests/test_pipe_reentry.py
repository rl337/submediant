from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.pipe_reentry import PipeReentryConfig, Rearticulation, ReedRail, ReedVoice


class ReentryTests(unittest.TestCase):
    def test_input_and_independent_state(self):
        voice = ReedVoice(48000, 251., .62, 48, 240, .7, .9, .8)
        rail = get_injector(PipeReentryConfig()).inject(ReedRail)
        with self.assertRaises(ValueError):
            replace(voice, frequency_hz=0.)
        for gates in ([], [1], [[True, False]]):
            with self.assertRaises(ValueError):
                rail.render(voice, gates)
        played = rail.render(voice, [True]*500)
        self.assertGreater(np.linalg.norm(played.sound), 0.)
        np.testing.assert_array_equal(rail.render(voice, [False]*500).sound, 0.)
        np.testing.assert_array_equal(played.sound, rail.render(voice, [True]*500).sound)

    def test_gate_and_motion(self):
        edge = get_injector(PipeReentryConfig()).inject(Rearticulation)
        for breath, motion, expected in ((.5, 0., .8), (0., .05, .8), (.4, .049, 0.)):
            self.assertEqual(edge.startup(breath, motion, .8), expected)

    def test_always_fade_or_ignore_idle(self):
        class AlwaysFade(Rearticulation):
            def startup(self, breath, motion, gain):
                return 0.

        class IgnoreIdle(Rearticulation):
            def startup(self, breath, motion, gain):
                return 0. if gain == 1. else gain

        class Adverse(AcceptanceConfig):
            def get_rearticulation_class(self): return policy

        story = next(s for s in read_stories() if s.id == 'taloneth_reed_reentry')
        new_runner().run(story)
        for policy in (AlwaysFade, IgnoreIdle):
            with self.subTest(policy=policy), self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(Adverse).run(story)
