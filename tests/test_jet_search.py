import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.jetsearch import limits, pairs
from submediant.jet_quality import JetQuality, JetQualityConfig


class JetSearchTests(unittest.TestCase):
    def test_supported_windows(self):
        meter = get_injector(JetQualityConfig()).inject(JetQuality)
        _, x, y, lag, _ = next(pairs())
        args = x, y, 48000, 1310., np.arange(910, 1711, 10), 32, limits()
        initial = meter.assess(*args)
        for width, emphasis in ((191, 0.), (258, 0.), (128, 1.), (128, -.1)):
            with self.assertRaises(ValueError):
                meter.assess(*args, width=width, emphasis=emphasis)
        self.assertEqual(meter.assess(*args, width=192).reading.frames, lag)
        self.assertEqual(meter.assess(*args, width=128), initial)
        self.assertNotEqual(meter.assess(*args, emphasis=.6), initial)

    def test_ignored_search(self):
        class Original(JetQuality):
            def assess(self, jet, pressure, rate, fixed, grid, lag, limits, **options):
                return super().assess(jet, pressure, rate, fixed, np.arange(910, 1711, 10), lag, limits)

        class Override(AcceptanceConfig):
            def get_jet_quality_class(self): return Original

        story = next(s for s in read_stories() if s.id == 'taloneth_timing_search')
        with self.assertRaisesRegex(AssertionError, 'expected different'):
            new_runner(Override).run(story)
