from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.jetgrowth import observe
from submediant.flute_loop import FluteLoopConfig, ReflectedJet, Reflection


class JetGrowthTests(unittest.TestCase):
    def test_clock_and_scale(self):
        trace = np.ones(1024)
        trace[768:] *= 2
        growth, crossing, failure = observe(trace, 1100)
        self.assertAlmostEqual(growth, 20*np.log10(2))
        self.assertEqual((crossing, failure), (768, 1024))
        for invalid in (np.zeros(1024), trace[:-1], trace*np.inf, trace[:, None]):
            with self.subTest(shape=invalid.shape), self.assertRaises(ValueError):
                observe(invalid, 1100)

    def test_prefix_does_not_make_strict_render_permissive(self):
        jet = get_injector(FluteLoopConfig()).inject(ReflectedJet)
        loop = Reflection(80, 20, 1.)
        drive = (np.random.RandomState(26).uniform(size=4410)-.5)*2*.1
        with np.errstate(over='raise', invalid='raise'):
            prefix = jet.finite_prefix(loop, drive)
            self.assertEqual(len(prefix), 2497)
            np.testing.assert_array_equal(prefix, jet.render(loop, drive[:2497]))
            with self.assertRaisesRegex(ValueError, 'Unstable'):
                jet.render(loop, drive[:2498])
            np.testing.assert_array_equal(jet.finite_prefix(loop, np.zeros(4410)), 0.)
        for invalid in ([], [1., np.nan], [[1.]]):
            with self.assertRaises(ValueError):
                jet.finite_prefix(loop, invalid)

    def test_fixed_gain_misses_failures(self):
        class HalfGain(ReflectedJet):
            def finite_prefix(self, loop, drive):
                return super().finite_prefix(replace(loop, voice=.5), drive)

        class Adverse(AcceptanceConfig):
            def get_reflected_jet_class(self): return HalfGain

        story = next(s for s in read_stories() if s.id == 'taloneth_jet_growth')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)
