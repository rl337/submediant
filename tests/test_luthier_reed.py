"""AIR03. Calibrated spectral and contact checks with complete pressure sweeps."""
import json
from math import tau
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_reed_study import DistributedLay, STEPS, WINDOW, observe
from submediant.luthier_reed_trial import ProgressiveContact, ReedTrial


class ReedTests(unittest.TestCase):
    def test_meter_and_engagement(self):
        t = np.arange(STEPS*WINDOW)*tau/STEPS
        self.assertEqual(observe(t*0)['state'], 'silent')
        self.assertEqual(observe(np.sin(2*t))['state'], 'squeal')
        mixed = np.sin(t) + .1*np.sin(6*t) + .1*np.sin(10*t) + .1*np.sin(4*t)
        self.assertAlmostEqual(observe(mixed)['upper_db'], 10*np.log10(.02), places=3)
        contact = ProgressiveContact()
        reference = DistributedLay(256)
        for drop in (-.1, .7, .8, .96, 1.15, 1.3):
            self.assertAlmostEqual(contact.closure(drop), reference.closure(drop), places=6)
        self.assertAlmostEqual(contact.closure(1.15), 1.)

    def test_comparison_retains_the_original_gate(self):
        trial = get_injector(LuthierConfig()).inject(ReedTrial)
        before = trial.measurement.baseline()
        report = trial.compare(json.dumps(before).encode())
        self.assertEqual(report['verdict'], 'refuted')
        self.assertEqual(len(report['pairs']), 19)
        self.assertEqual(report['trial']['scored'], 8)
        self.assertTrue(0 < report['reduction_db'] < .25)
        self.assertEqual([k for k, passed in report['gates'].items() if not passed], ['spectrum'])
        self.assertEqual(report['trial']['onset_pa'], 1350)
        self.assertEqual(report['trial']['extinction_pa'], 1050)
        before['gate_db'] = .05
        with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
            trial.compare(json.dumps(before).encode())

    def test_injected_closed_slit_keeps_all_failures(self):
        class Shut(ProgressiveContact):
            implementation_id = 'shut'

            def closure(self, drop):
                return 1.

        class ShutConfig(LuthierConfig):
            def get_progressive_reed_class(self): return Shut

        trial = get_injector(ShutConfig()).inject(ReedTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(report['trial']['failed'], 13)
        self.assertIsNone(report['reduction_db'])
        self.assertFalse(any(report['gates'][k] for k in ('spectrum', 'onset_pa_error',
                                                           'extinction_pa_error', 'failed')))
