"""CORE08 and CORE09. Test clock and model substitutions without CI timing gates."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_playback_budget_study import PlaybackClock


class TickClock(PlaybackClock):
    def __init__(self):
        self.ticks = 0

    def now(self):
        self.ticks += 100_000_000
        return self.ticks


class PlaybackBudgetTests(unittest.TestCase):
    def test_studio_and_evidence(self):
        from submediant.luthier_playback_budget_trial import PlaybackBudgetTrialConfig, PlaybackBudgetTrial

        class Timed(PlaybackBudgetTrialConfig):
            def get_playback_clock_class(self):
                return TickClock

        with TemporaryDirectory() as folder:
            a, b = Path(folder)/'base', Path(folder)/'trial'
            name = 'playback-budget-study'
            self.assertEqual(main([name,'--output',str(a)],config=Timed()),0)
            self.assertEqual(main([name,'--baseline',str(a),'--output',str(b)],config=Timed()),0)
            report = json.loads(b.read_bytes())
            self.assertEqual(len(report['paired']),2)
            for row in report['paired']:
                self.assertEqual(row['preview_max_ns'],200_000_000)
                self.assertEqual(row['under_one_second'],6)
                self.assertEqual(len(row['signal_error']),2)
                self.assertLess(row['retained'],row['full'])
            altered = json.loads(a.read_bytes())
            altered['timings'][0][0][0]['total_ns'] += 1
            with self.assertRaisesRegex(ValueError,'timing mismatch'):
                get_injector(Timed()).inject(PlaybackBudgetTrial).compare(json.dumps(altered).encode())

    def test_unchanged_budget_refutes_reduction(self):
        from submediant.luthier_playback_budget_study import EDITS
        from submediant.luthier_playback_budget_trial import (BudgetReduction, PlaybackBudgetTrial,
                                                               PlaybackBudgetTrialConfig)

        class Unchanged(BudgetReduction):
            def count(self, edit): return edit.full_count

        class NoReduction(PlaybackBudgetTrialConfig):
            def get_playback_clock_class(self): return TickClock
            def get_budget_reduction_class(self): return Unchanged

        trial = get_injector(NoReduction()).inject(PlaybackBudgetTrial)
        edit = EDITS[0]
        group, timings, signals = trial.measurement.measure(edit,edit.full_count,3)
        row = trial.pair(edit,group,timings,signals)
        self.assertEqual(row['edit_error'],0.)
        self.assertFalse(row['passed'])
