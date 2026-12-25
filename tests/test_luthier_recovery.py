"""MOVE12 / MOVE26. Boundary controls, effort memory and source replay."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_recovery_trial import RecoverySolver, RecoveryTrial


class RecoveryTests(unittest.TestCase):
    def test_boundary_and_rest_matrix(self):
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp) / 'before', Path(tmp) / 'after'
            self.assertEqual(main(['recovery-study', '--output', str(a)]), 0)
            self.assertEqual(main(['recovery-study', '--baseline', str(a), '--output', str(b)]), 0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['baseline_sha256'], sha256(a.read_bytes()).hexdigest())
            self.assertEqual(report['verdicts'], dict(MOVE12='verified', MOVE26='verified'))
            self.assertEqual(report['hat_errors'], dict(before=24, observed=0))
            self.assertEqual(report['movement_errors'], dict(before=264, observed=0))
            self.assertTrue(report['partitions_equal'])
            self.assertTrue(report['rest_increases_impulse'])
            for row in report['hats']:
                self.assertTrue(row['observed']['twin']['opened'])
                self.assertIsNone(row['observed']['twin']['choke'])
            trial = get_injector(LuthierConfig()).inject(RecoveryTrial)
            self.assertEqual(report, trial.compare(a.read_bytes()))
            altered = json.loads(a.read_bytes())
            altered['hats'][0]['target']['ring']['frames'] += 1
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                trial.compare(json.dumps(altered).encode())

    def test_instant_pedal_and_reset_hand_refuted(self):
        class Reset(RecoverySolver):
            def travel(self, speed, hold): return 0
            def deposit(self, distance): return 0.

        class Control(LuthierConfig):
            def get_recovery_solver_class(self): return Reset

        trial = get_injector(Control()).inject(RecoveryTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(report['verdicts'], dict(MOVE12='refuted', MOVE26='refuted'))
        self.assertFalse(report['rest_increases_impulse'])
        self.assertEqual(report['hat_errors']['observed'], 24)
        self.assertEqual(report['movement_errors']['observed'], 264)
