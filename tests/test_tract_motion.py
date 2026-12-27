import unittest

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.tract_motion import (ClosurePressure, MouthMotion, MouthState, TractMotionConfig,
                                     TractPath, VocalBranch)


class TractMotionTests(unittest.TestCase):
    def test_boundaries(self):
        services = get_injector(TractMotionConfig())
        with self.assertRaises(ValueError):
            services.inject(TractPath).render([1], [0.], 24000, 0., [], .5)
        with self.assertRaises(ValueError):
            services.inject(ClosurePressure).release([(True, -1., .1)], 1., 2.)
        with self.assertRaises(ValueError):
            MouthState(44, .5, 0.)
        voice = services.inject(VocalBranch)
        self.assertFalse(voice.response(36, .01, 1, 48000).any())
        self.assertTrue(voice.response(36, .01, 7, 48000).any())
        self.assertFalse(voice.response(36, .30, 14, 48000).any())

    def test_substitutions(self):
        class Rounded(TractPath):
            def render(self, *args, **kwargs):
                return super().render(*args, interpolate=False)

        class NoObstruction(MouthMotion):
            def step(self, state, goal, seconds):
                state = MouthState(state.position, state.diameter, state.velum)
                return super().step(state, goal, seconds)

        class NoLeak(ClosurePressure):
            def release(self, controls, feed_rate, leak_rate):
                return super().release(controls, feed_rate, 0.)

        class Adverse(AcceptanceConfig):
            def get_tract_path_class(self): return Rounded
            def get_mouth_motion_class(self): return NoObstruction
            def get_closure_pressure_class(self): return NoLeak

        stages = {s.id: s for s in read_stories()}
        for name in ('length_sweep', 'mouth_history', 'vent_burst', 'branch_release'):
            with self.subTest(name=name):
                stage = stages['taloneth_'+name]
                new_runner().run(stage)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Adverse).run(stage)
