"""MOVE13 and MOVE14. Separate the hand trajectory from pick recovery."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_strum_trial import StrumSolver, StrumTrial


class StrumTests(unittest.TestCase):
    def test_native_controls_and_score_order(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['strum-study', '--output', str(a)]), 0)
            self.assertEqual(main(['strum-study', '--baseline', str(a), '--output', str(b)]), 0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdicts'], {'MOVE13':'verified', 'MOVE14':'verified'})
            for row, n in zip(report['hands'], (8, 6, 5, 4), strict=True):
                self.assertLess(abs(row['result']['displacement_m'][n-1]), 1e-10)
                self.assertAlmostEqual(row['result']['work_j'], .0001, delta=1e-12)
            self.assertEqual(len(report['cases']), 8)
            for row in report['cases']:
                settings = row['sweep']
                low, high = row['pair']
                voices = [1, 3, 4, 6] if settings['skip'] else list(range(1, 7))
                if settings['direction']=='up':
                    voices.reverse()
                self.assertEqual([a['voice'] for a in low['attacks']], [f'string-{v}' for v in voices])
                self.assertEqual(low['attacks'][1:], high['attacks'][1:])
                self.assertEqual(low['reset_ns'][1], high['reset_ns'][1])
                self.assertLess(row['next_change_ns'], -9e-6)
            modified = json.loads(a.read_bytes())
            modified['cases'][0]['pair'][0]['attacks'][1]['frame'] += 1
            with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
                get_injector(LuthierConfig()).inject(StrumTrial).compare(json.dumps(modified).encode())

    def test_independent_negative_controls(self):
        class Reset(StrumSolver):
            def recover(self, bend_m, gap_s): return 0.

        class Follow(StrumSolver):
            def position(self, distance_m, length_m): return .125

        class Control(LuthierConfig):
            def get_strum_solver_class(self): return replacement

        trial = get_injector(LuthierConfig()).inject(StrumTrial)
        evidence = json.dumps(trial.measurement.baseline()).encode()
        for replacement, failed in ((Reset, 'MOVE14'), (Follow, 'MOVE13')):
            result = get_injector(Control()).inject(StrumTrial).compare(evidence)
            self.assertEqual(result['verdict'], 'refuted')
            self.assertEqual([k for k,v in result['verdicts'].items() if v=='refuted'], [failed])
