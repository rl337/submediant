import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.cello_motion import (BowedLoop, BridgeEnvelope, CelloMotionConfig,
                                     FingerPad, MovingTap, SplitCourse)


class CelloMotionTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(CelloMotionConfig())

    def test_delay_wrap_and_reuse(self):
        tap = self.services.inject(MovingTap)
        start = [0., 1., 2.]
        for _ in range(2):
            np.testing.assert_equal(tap.sample(start, [3., 4., 5., 6.], [1., 1.5, 3., 2.5]),
                                    [2., 2.5, 2., 3.5])
        self.assertEqual(start, [0., 1., 2.])
        with self.assertRaises(ValueError):
            tap.sample(start, [1.], [3.1])

    def test_boundaries(self):
        with self.assertRaises(ValueError):
            self.services.inject(BowedLoop).drive([0.], 1.1, 1., .5, [1.], [0.])
        with self.assertRaises(ValueError):
            self.services.inject(BridgeEnvelope).trace([150.], 150., 0., 1., 1., (1., 0.), 1., 2)
        with self.assertRaises(ValueError):
            FingerPad(1., -1.)
        course = self.services.inject(SplitCourse)
        self.assertIs(course.tap, self.services.inject(MovingTap))
        with self.assertRaises(ValueError):
            course.scatter([0., 0.], [2.], 2, .9, 1., 48000, None)

    def test_adverse_substitution(self):
        class FrozenTap(MovingTap):
            def sample(self, history, source, ages):
                return super().sample(history, source, np.full_like(ages, ages[0]))

        class StillBowing(BowedLoop):
            def drive(self, seed_m_s, gain, impedance_ns_m, friction, speed_m_s, loads_n):
                return super().drive(seed_m_s, gain, impedance_ns_m, friction, speed_m_s,
                                     np.maximum(loads_n, .1))

        class Uncoupled(BridgeEnvelope):
            def trace(self, pitches_hz, bridge_hz, quality, coupling_s, gain_s, initial, rate_hz, frames):
                return super().trace(pitches_hz, bridge_hz, quality, 0., gain_s, initial, rate_hz, frames)

        class Rigid(SplitCourse):
            def scatter(self, initial_m_s, speaking_ticks, total_ticks, gain, impedance_ns_m, rate_hz, pad):
                return super().scatter(initial_m_s, speaking_ticks, total_ticks, gain, impedance_ns_m,
                                       rate_hz, None)

        class Broken(AcceptanceConfig):
            def get_moving_tap_class(self): return FrozenTap
            def get_bowed_loop_class(self): return StillBowing
            def get_bridge_envelope_class(self): return Uncoupled
            def get_split_course_class(self): return Rigid

        stories = {s.id: s for s in read_stories()}
        for name in ('tap', 'lift', 'bursts', 'stop'):
            with self.subTest(name=name):
                story = stories['taloneth_cello_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
