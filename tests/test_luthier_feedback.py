"""Operator history, independent cadence and phase controls."""
import json
import unittest

from pyiv import get_injector
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_feedback_trial import FeedbackTrial, OperatorPair


class FeedbackTests(unittest.TestCase):
    def test_shared_history(self):
        trial = get_injector(LuthierConfig()).inject(FeedbackTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result, trial.compare(raw))
        self.assertEqual(result['verdict'], 'verified')
        self.assertEqual(len({row['path_sha256'] for row in result['cases']}), 1)
        self.assertGreater(abs(result['held_gain_db'] - result['cases'][0]['ratio_db']), .1)
        self.assertEqual([r['phase'] for r in result['sync']], [.409912109375, .943115234375, 0., 0.])
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            trial.compare(b'{}')

    def test_injected_partition_restart(self):
        class Reset(OperatorPair):
            def block_start(self, state):
                state.old = state.recent = 0.

        class Config(LuthierConfig):
            def get_operator_pair_class(self): return Reset

        trial = get_injector(Config()).inject(FeedbackTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        for row in result['cases']:
            self.assertAlmostEqual(row['delta_db'], 0., places=10)
