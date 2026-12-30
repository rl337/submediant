"""Exercise escape, rate, impulse limits and independent width substitutions."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.felt_contact import FeltContactConfig, FixedStringPoint, FeltLaw, MovingPort, PatchImpact, WirePatch


class FeltTests(unittest.TestCase):
    def test_invalid_contact(self):
        with self.assertRaises(ValueError):
            FeltLaw(.01, 200., 1., -.01)
        with self.assertRaises(ValueError):
            WirePatch((220.,), .01, .02, .1)
        inj = get_injector(FeltContactConfig())
        with self.assertRaises(ValueError):
            inj.inject(MovingPort).trace(FeltLaw(.01, 80000., 1.), 1., [0., np.nan], 48000,
                                         mobility=0.)

    def test_linear_departure_and_repeat(self):
        port = get_injector(FeltContactConfig()).inject(MovingPort)
        law = FeltLaw(.01, 40000., 1.)
        speed, rate = 1.2, 384000
        args = law, speed, np.zeros(1501), rate
        first = port.trace(*args, mobility=0., impact_limit=1)
        first.force_n[0] = 10.
        fresh = port.trace(*args, mobility=0., impact_limit=1)
        self.assertEqual(fresh.force_n[0], 0.)
        self.assertEqual(fresh.departures, 1)
        self.assertAlmostEqual(fresh.force_n.sum()/rate, 2*law.mass_kg*speed, delta=1e-6)

    def test_adverse_bindings(self):
        class Unconstrained(MovingPort):
            def trace(self, law, *args, **kwargs):
                kwargs.update(escape_s=None, impact_limit=None)
                return super().trace(replace(law, rate_s=0.), *args, **kwargs)

        class Point(PatchImpact):
            def release(self, law, wire, *args, **kwargs):
                return super().release(law, replace(wire, width=0.), *args, **kwargs)

        class Broken(AcceptanceConfig):
            def get_moving_port_class(self): return Unconstrained
            def get_patch_impact_class(self): return Point

        stages = {s.id: s for s in read_stories()}
        for name in ('hammer_escape', 'felt_rate', 'impact_limit', 'felt_patch'):
            with self.subTest(stage=name):
                stage = stages['taloneth_'+name]
                new_runner().run(stage)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(stage)

    def test_causal_fractional_reflections_and_substituted_polarity(self):
        point = FixedStringPoint(1., .125, 100., .01)
        port = get_injector(FeltContactConfig()).inject(MovingPort)
        np.testing.assert_allclose(port.returns(point, [2., 0., 0.], 1000),
                                   [0., 0., -.5, -.5])
        for samples, rate in (([], 1000), ([np.nan], 1000), ([1.], 50), ([1.], 0)):
            with self.assertRaises(ValueError):
                port.returns(point, samples, rate)
        with self.assertRaises(ValueError):
            FixedStringPoint(1., 1., 100., .01)

        class FreeEnd(MovingPort):
            def returns(self, point, force_n, rate_hz):
                return abs(super().returns(point, force_n, rate_hz))

        class Adverse(AcceptanceConfig):
            def get_moving_port_class(self): return FreeEnd

        story = next(s for s in read_stories() if s.id == 'taloneth_string_reflections')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)
