from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.staple_motion import BellPipe, BellTransfer, Blade, StapleMotion, StapleMotionConfig
from submediant.wind_acoustics import Cylinder


class StapleTests(unittest.TestCase):
    def test_limits_and_silence(self):
        services = get_injector(StapleMotionConfig())
        pipe = BellPipe((Cylinder(.4, .01),), 343., 1., 220.)
        blade = Blade(2600., 1.5, .6, .01, .03, .8)
        signal = services.inject(StapleMotion)
        with self.assertRaises(ValueError):
            replace(blade, loss=-.1)
        with self.assertRaises(ValueError):
            replace(blade, closure_start=1.)
        with self.assertRaises(ValueError):
            signal.radiated(pipe, blade, 48000, [0.], [1., 1.], 1.)
        with self.assertRaises(ValueError):
            short = replace(pipe, segments=(Cylinder(.0001, .001),))
            services.inject(BellTransfer).impulses(short, 48000, 1024)
        drive = np.ones(256)*.3
        start = signal.radiated(pipe, blade, 48000, drive, drive, 1.)
        self.assertGreater(np.linalg.norm(start), 0.)
        np.testing.assert_array_equal(signal.radiated(pipe, blade, 48000, drive, drive*0, 1.), 0.)
        np.testing.assert_array_equal(signal.radiated(pipe, blade, 48000, drive, drive, 1.), start)

    def test_loss_substitution(self):
        class Free(StapleMotion):
            def radiated(self, pipe, blade, *args):
                return super().radiated(pipe, replace(blade, loss=0.), *args)

        class Adverse(AcceptanceConfig):
            def get_staple_motion_class(self): return Free

        story = next(s for s in read_stories() if s.id == 'taloneth_staple_attack')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)
