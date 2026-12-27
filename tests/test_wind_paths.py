import unittest

import numpy as np
from pyiv import get_injector

from acceptance.airpaths import bellows
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_paths import PressureReturn, ReedBank, SustainedMode, WindPathConfig


class WindPathTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(WindPathConfig())

    def test_continuation(self):
        mode = self.services.inject(SustainedMode)
        f = np.full(60, 375.)
        target = np.linspace(0., 1., 60)
        whole = mode.follow(.4j, f, target, .006, 24000)
        first = mode.follow(.4j, f[:12], target[:12], .006, 24000)
        rest = mode.follow(first[-1], f[12:], target[12:], .006, 24000)
        np.testing.assert_allclose(whole, np.r_[first, rest], atol=1e-12)
        for rate, levels in ((750, target), (24000, target[:-1]), (24000, -target)):
            with self.assertRaises(ValueError):
                mode.follow(1., f, levels, .005, rate)

    def test_boundaries(self):
        paths = self.services.inject(PressureReturn)
        for invalid in (((0, .1),), ((1, .5), (2, -.5)), ((1, np.nan),)):
            with self.assertRaises(ValueError):
                paths.propagate(invalid, [1.], [1.])
        source = np.ones(10)
        pressure, _ = paths.propagate(((2, .5),), source, source)
        self.assertEqual(pressure[2], 1.5)
        np.testing.assert_array_equal(source, 1.)
        ranks, chest = bellows()
        bank = self.services.inject(ReedBank)
        np.testing.assert_array_equal(bank.sweep(ranks, [0.]), np.zeros((1, 2, 2)))
        with self.assertRaises(ValueError):
            bank.loaded(ranks, chest, 0, [0.], .001, shared=True)

    def test_injected_resets_rectification_and_feedback_leak(self):
        class Reset(SustainedMode):
            def follow(self, *args, **kwargs):
                return super().follow(*args, reset=True)

        class Rectified(ReedBank):
            def sweep(self, ranks, pressure_pa):
                return super().sweep(ranks, np.abs(pressure_pa))

        class Leaky(PressureReturn):
            def propagate(self, paths, drive, expression):
                return super().propagate(paths, drive*expression, np.ones_like(expression))

        class Adverse(AcceptanceConfig):
            def get_sustained_mode_class(self): return Reset
            def get_reed_bank_class(self): return Rectified
            def get_pressure_return_class(self): return Leaky

        stories = {s.id: s for s in read_stories()}
        for key in ('chanter_cut', 'bellows_turn', 'pressure_expression'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Adverse).run(story)
