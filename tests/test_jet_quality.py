from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.jetquality import controls
from submediant.jet_quality import JetQuality, JetQualityConfig, Resolution


class JetQualityTests(unittest.TestCase):
    def test_calibration_and_freshness(self):
        first, second = (get_injector(JetQualityConfig()).inject(JetQuality) for _ in range(2))
        self.assertIsNot(first.timing, second.timing)
        limits = Resolution(.7, 4, .05, 200., .2)
        for role, x, y, *_ in controls((3, 11)):
            with self.subTest(role=role):
                args = (x, y, 48000, 1310., np.arange(910, 1711, 10), 32, limits)
                outcome = first.assess(*args)
                self.assertEqual(outcome.accepted, role == 'clear')
                self.assertEqual(outcome, second.assess(*args))

    def test_inadequate_scope(self):
        for limits in ((1.01, 4, .05, 200., .2), (.7, 0, .05, 200., .2),
                       (.7, 4, -.05, 200., .2), (.7, 4, .05, 0., .2),
                       (.7, 4, .05, 200., float('nan'))):
            with self.assertRaises(ValueError):
                Resolution(*limits)
        meter = get_injector(JetQualityConfig()).inject(JetQuality)
        _, x, y, *_ = next(controls((3,)))
        for lag, hz in ((32, 900.), (33, 200.)):
            with self.assertRaises(ValueError):
                meter.assess(x, y, 48000, 1310., np.arange(910, 1711, 10),
                             32, Resolution(.7, lag, .05, hz, .2))

    def test_unconditional_report_fails(self):
        class Permissive(JetQuality):
            def assess(self, *args):
                return replace(super().assess(*args), weak=False, repeated=False,
                               mixed=False, lag_edge=False, pitch_edge=False)

        class Unfiltered(AcceptanceConfig):
            def get_jet_quality_class(self): return Permissive

        story = next(s for s in read_stories() if s.id == 'taloneth_jet_quality')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Unfiltered).run(story)
