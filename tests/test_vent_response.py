"""Validate vent reference state, boundaries and active replacement paths."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.vent_response import (RegisterPipe, RegisterResponse, SlideLoop,
                                       StaggeredProbe, VentConfig)


class VentTests(unittest.TestCase):
    def test_invalid_geometry_and_signals(self):
        inj = get_injector(VentConfig())
        with self.assertRaises(ValueError):
            RegisterPipe(.5, .01, .51, .002, .004)
        shape = RegisterPipe(.5, .01, .15, .002, .004)
        with self.assertRaises(ValueError):
            inj.inject(RegisterResponse).impedance(shape, [0., 450.])
        with self.assertRaises(ValueError):
            inj.inject(RegisterResponse).blow(shape, 2000, 75., 1.1, 100)
        with self.assertRaises(ValueError):
            inj.inject(SlideLoop).scatter([[0, np.nan]], [0], 4, 1., 0.)
        with self.assertRaises(ValueError):
            inj.inject(StaggeredProbe).sample([0., 1.], [0.], [.4])

    def test_ideal_loop_travel_and_reset(self):
        loop = get_injector(VentConfig()).inject(SlideLoop)
        drive = np.zeros((5, 2))
        drive[0, 0] = 1.
        args = np.ones(5), 3, 1., 0.
        expected = np.zeros_like(drive)
        expected[3, 1] = 1.
        np.testing.assert_array_equal(loop.scatter(drive, *args), expected)
        np.testing.assert_array_equal(loop.scatter(np.zeros_like(drive), *args), np.zeros_like(drive))

    def test_story_rejects_injected_substitutes(self):
        class Flushed(SlideLoop):
            def scatter(self, *args, **kwargs):
                return super().scatter(*args, clear=True)

        class Misaligned(StaggeredProbe):
            def sample(self, *args):
                p, v = super().sample(*args)
                return p, -v

        class Plugged(RegisterResponse):
            def impedance(self, shape, hz, opening=None):
                return super().impedance(shape, hz)

            def blow(self, shape, pressure_pa, lip_hz, opening, frames, rate=48000):
                return np.sin(np.arange(frames)*2*np.pi*120/rate)

        class Broken(AcceptanceConfig):
            def get_slide_loop_class(self): return Flushed
            def get_staggered_probe_class(self): return Misaligned
            def get_register_response_class(self): return Plugged

        stories = {story.id: story for story in read_stories()}
        for stage in ('sealed_slide', 'grid_tap', 'vent_track', 'pressure_break'):
            with self.subTest(stage=stage), self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(Broken).run(stories['taloneth_'+stage])
