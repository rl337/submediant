"""MOVE09. One imposed footboard trajectory per heel and hold condition."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_kick_study import Kick
from submediant.luthier_kick_trial import KickSolver, KickTrial


class KickTests(unittest.TestCase):
    def test_contact_time_and_residual_motion(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['kick-study','--output',str(a)]),0)
            self.assertEqual(main(['kick-study','--baseline',str(a),'--output',str(b)]),0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdict'], 'verified')
            self.assertEqual([g['rate_hz'] for g in report['groups']], [24000,48000])
            for group in report['groups']:
                for row in group['cases']:
                    inputs, result = row['before']['inputs'], row['after']
                    self.assertAlmostEqual(result['speed_m_s'], 2.)
                    self.assertLess(result['contact_s'], result['return_s'])
                    self.assertGreater(result['second_s'], result['return_s'])
                    self.assertLess(abs(row['error']['energy_j']), 1e-6)
                    expected_ms = (28 if inputs['heel_up'] else 42)+(16 if inputs['buried'] else 0)
                    self.assertAlmostEqual(1000*result['return_s'], expected_ms)
                    self.assertEqual(result['contact_s']>.016, inputs['buried'])
            invalid = json.loads(a.read_bytes())
            invalid['cases'][0]['target']['speed_m_s'] = 3.
            with self.assertRaisesRegex(ValueError, 'Kick evidence mismatch'):
                get_injector(LuthierConfig()).inject(KickTrial).compare(json.dumps(invalid).encode())

    def test_injected_release_refutes_burial_only(self):
        class Released(KickSolver):
            def solve(self, kick, rate):
                return super().solve(Kick(kick.heel_up, False), rate)

        class Control(LuthierConfig):
            def get_kick_solver_class(self): return Released

        trial = get_injector(Control()).inject(KickTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        for group in result['groups']:
            self.assertTrue(group['heel'])
            self.assertFalse(group['burial'])
