"""MOVE01. Diagnostic only, no kit rendering."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_limb_study import LimbMeasurement, fixtures, greedy
from submediant.luthier_limb_trial import LimbPlanner, LimbTrial


class LimbTests(unittest.TestCase):
    def test_native_command_and_injected_failure(self):
        class FirstFit(LimbPlanner):
            implementation_id = 'test.first-fit'

            def assign(self, tasks, block_frames):
                return greedy(tasks)

        class Control(LuthierConfig):
            def get_limb_planner_class(self): return FirstFit

        with TemporaryDirectory() as tmp:
            baseline = Path(tmp)/'before.json'
            self.assertEqual(main(['limb-study','--output',str(baseline)]), 0)
            for config, verdict in ((None, 'verified'), (Control(), 'refuted')):
                dest = Path(tmp)/(verdict+'.json')
                self.assertEqual(main(['limb-study','--baseline',str(baseline),
                                       '--output',str(dest)], config=config), 0)
                report = json.loads(dest.read_bytes())
                self.assertEqual(report['verdict'], verdict)
                if config is None:
                    self.assertEqual(report['greedy_misses_recovered'], ['restricted-snare-free'])
                    self.assertEqual(len(report['conflicts']), 5)
                    self.assertEqual(len(report['cases']), 12)
                    for row in report['cases']:
                        self.assertTrue(row['event_valid'])
                        self.assertEqual(row['native_limb_verdict'], 'unavailable')
                        self.assertEqual(len(row['runs']), 4)
                        for run in row['runs']:
                            self.assertEqual(run['plan'], row['reference'])
                            self.assertTrue(run['preserved'])

    def test_hold_boundaries_pins_and_unknown(self):
        cases = dict(fixtures())
        planner = LimbPlanner()
        def plan(name):
            return planner.assign(cases[name], 2400)
        self.assertEqual(plan('choke-2399')['first_conflict'], 's')
        self.assertEqual(plan('choke-2400')['assignments'], [['RH','LH','RH','LH']])
        self.assertEqual(plan('restricted-snare-free')['assignments'], [['LH','RH']])
        self.assertEqual(plan('restricted-snare-RH')['first_conflict'], 'r')
        self.assertEqual(plan('pedal-held')['status'], 'infeasible')
        self.assertEqual(plan('pedal-clutch')['status'], 'feasible')
        self.assertEqual(plan('unknown-layout')['status'], 'unknown')
        self.assertEqual(plan('unreachable')['status'], 'infeasible')
        with self.assertRaises(ValueError):
            planner.assign(cases['pedal-held'], 0)

    def test_tampered_baseline_inconclusive(self):
        measurement = LimbMeasurement()
        before = measurement.baseline()
        before['cases'][0]['ordered'][0]['free_frame'] += 1
        with self.assertRaisesRegex(ValueError, 'Inconclusive'):
            LimbTrial(measurement, LimbPlanner()).compare(json.dumps(before).encode())
