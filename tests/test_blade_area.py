from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.reed_motion import BladeFlow, ReedMotionConfig


class BladeAreaTests(unittest.TestCase):
    def test_degenerate_and_closed(self):
        observer = get_injector(ReedMotionConfig()).inject(BladeFlow)
        for speed in ([0.]*3, [1.]*3, [1., 2., np.nan], [1., 2.]):
            with self.assertRaises(ValueError):
                observer.estimate(np.zeros(3), speed, np.ones(3), np.ones(3), width_m=1., density=2.)
        with self.assertRaises(ValueError):
            observer.estimate(np.zeros(3), [1., 2., 3.], np.ones(3), [-2., -3., -4.],
                              width_m=1., density=2.)

    def test_piston_substitution(self):
        class Piston(BladeFlow):
            def estimate(self, *args, **kwargs):
                fit = super().estimate(*args, **kwargs)
                return replace(fit, swept_m2=fit.swept_m2*8/3)

        class Override(AcceptanceConfig):
            def get_blade_flow_class(self): return Piston

        story = next(s for s in read_stories() if s.id == 'taloneth_blade_area')
        with self.assertRaisesRegex(AssertionError, 'expected area_error'):
            new_runner(Override).run(story)
