from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.flute_loop import (FluteLoopConfig, LoopClock, ReflectedJet, Reflection,
                                   SplitJet, SplitReturn)


class FluteLoopTests(unittest.TestCase):
    def test_domains_and_fresh_delay_lines(self):
        services = get_injector(FluteLoopConfig())
        with self.assertRaises(ValueError):
            services.inject(LoopClock).period(100., True, 1., 12)
        with self.assertRaises(ValueError):
            Reflection(1, 0, .5)
        voice = SplitReturn(.2, .3, 1500., .75, .99)
        split = services.inject(SplitJet)
        with self.assertRaises(ValueError):
            split.render(voice, [.2], [1.5], [1.], 24000)
        amplitude = np.ones(60)
        lengths = amplitude*12
        first = split.render(voice, amplitude*.2, lengths, amplitude, 24000)
        self.assertEqual(np.flatnonzero(first)[0], 6)
        np.testing.assert_array_equal(
            split.render(voice, np.zeros_like(amplitude), lengths, amplitude, 24000), 0.)

    def test_clock_and_held_controls(self):
        class ExtraTap(LoopClock):
            def period(self, nominal, compensate, pole, jet):
                return super().period(nominal, False, pole, jet)

        class FixedDelay(ReflectedJet):
            def render(self, loop, drive):
                return super().render(replace(loop, jet_frames=20), drive)

        class FixedBypass(SplitJet):
            def render(self, loop, *controls):
                return super().render(replace(loop, bypass=.4), *controls)

        class Adverse(AcceptanceConfig):
            def get_loop_clock_class(self): return ExtraTap
            def get_reflected_jet_class(self): return FixedDelay
            def get_split_jet_class(self): return FixedBypass

        stories = {s.id: s for s in read_stories()}
        for case in ('period', 'distance', 'bypass'):
            with self.subTest(case=case):
                story = stories['taloneth_flute_'+case]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Adverse).run(story)
