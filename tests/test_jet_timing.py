from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.jettiming import chirps
from submediant.jet_timing import JetTiming, JetTimingConfig


class JetTimingTests(unittest.TestCase):
    def test_time_and_frequency_grid(self):
        timing = get_injector(JetTimingConfig()).inject(JetTiming)
        x, y, lag, _ = next(chirps())
        grid = [910., 1310., 1710.]
        for signal, candidates, delay in ((y, grid, 33), (y, grid, -1), (y, grid[::-1], 32),
                                          (y, [24000.], 32), (y[:-1], grid, 32),
                                          (np.zeros_like(y), grid, 32)):
            with self.assertRaises(ValueError):
                timing.observe(x, signal, 48000, 1310., candidates, delay)
        for bins in (0, 3, 10):
            with self.assertRaises(ValueError):
                timing.lead(x, y, 48000, 1310., bins=bins)
        self.assertEqual(timing.observe(x, y, 48000, 1310., grid, 32).frames, lag)

    def test_adverse_clock_and_shift(self):
        class Fixed(JetTiming):
            def dominant(self, section, rate, grid):
                return 1310.

        class Shifted(JetTiming):
            def observe(self, *args):
                reading = super().observe(*args)
                return replace(reading, frames=reading.frames+1)

        class FixedConfig(AcceptanceConfig):
            def get_jet_timing_class(self): return Fixed

        class ShiftedConfig(AcceptanceConfig):
            def get_jet_timing_class(self): return Shifted

        story = next(s for s in read_stories() if s.id == 'taloneth_jet_clock')
        new_runner().run(story)
        for config in (FixedConfig, ShiftedConfig):
            with self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(config).run(story)
