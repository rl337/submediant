from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bow_motion import BowContact
from submediant.bow_return import BowReturnConfig, PressureBow, Reflection, SurfaceBow, Twist
from submediant.luthier_acoustic_models import BowProbe


class BowReturnTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(BowReturnConfig())

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            Reflection(1, 10, -1.01)
        with self.assertRaises(ValueError):
            Twist(-.1)
        with self.assertRaises(ValueError):
            self.services.inject(PressureBow).trace(BowProbe(80, position=.12), 40)
        with self.assertRaises(ValueError):
            self.services.inject(SurfaceBow).trace(
                BowContact(.4, .8, .3), Reflection(20, 60), Twist(0.), [.1], [1., 1.])

    def test_surface_launch_and_reset(self):
        bow = self.services.inject(SurfaceBow)
        args = BowContact(.4, .8, .3), Reflection(20, 60), Twist(.4, Reflection(5, 15))
        for _ in range(2):
            trace = bow.trace(*args, [.1, -1.]*50, [.1]*100)
            self.assertAlmostEqual(trace.force_n[0], .1/1.65)
            self.assertAlmostEqual(trace.force_n[1], -.03)
            np.testing.assert_allclose(trace.transverse_m_s+trace.torsional_m_s+trace.slip_m_s,
                                       [.1, -1.]*50)

    def test_stories_and_adverse_providers(self):
        class MissingNut(SurfaceBow):
            def trace(self, contact, transverse, *args):
                return super().trace(contact, replace(transverse, nut_gain=0.), *args)

        class LocalTwist(SurfaceBow):
            def trace(self, contact, transverse, twist, *args):
                return super().trace(contact, transverse, replace(twist, path=None), *args)

        class Constant(PressureBow):
            def trace(self, event, frames):
                return super().trace(replace(event, pressure_cc=64), frames)

        class Broken(AcceptanceConfig):
            def get_surface_bow_class(self): return MissingNut
            def get_pressure_bow_class(self): return Constant

        class Instant(AcceptanceConfig):
            def get_surface_bow_class(self): return LocalTwist

        stories = {s.id: s for s in read_stories()}
        for name in ('bow_ends', 'bow_twist', 'pressure_bridge', 'pressure_stick'):
            with self.subTest(name=name):
                story = stories['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Instant if name == 'bow_twist' else Broken).run(story)
