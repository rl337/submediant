from dataclasses import replace
import unittest

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bow_return import BowIsolation, BowReturnConfig


class BowIsolationTests(unittest.TestCase):
    def test_axes_and_domains(self):
        meter = get_injector(BowReturnConfig()).inject(BowIsolation)
        result = meter.measure([1, 2], [[1, 2], [1.25, 2]], [[4, 3], [5, 5]])
        self.assertAlmostEqual(result.command_error, .25)
        self.assertAlmostEqual(result.ratio_error, .2)
        self.assertAlmostEqual(result.pressure_leak, .25)
        self.assertAlmostEqual(result.load_change[0], -.25)
        self.assertAlmostEqual(result.load_change[1], 0)
        for values in ([[1, 0], [1, 2]], [[1, 2]], [[1, 2], [1, float('nan')]]):
            with self.assertRaises(ValueError):
                meter.measure([1, 2], values, [[4, 3], [5, 5]])

    def test_fixed_command_is_not_actual_load(self):
        class Knob(BowIsolation):
            def measure(self, commands, velocity, load):
                return replace(super().measure(commands, velocity, load), load_change=(0., 0.))

        class Adverse(AcceptanceConfig):
            def get_bow_isolation_class(self): return Knob

        story = next(s for s in read_stories() if s.id == 'taloneth_bow_load')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)
