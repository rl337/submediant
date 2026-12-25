"""P63a/P64a. A correctly pitched signal need not respond to a bell perturbation."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_locking_trial import LockingTrial, PressureLine, PressurePlayer


class LockingTests(unittest.TestCase):
    def test_sine_and_independent_swaps(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['locking-study', '--output', str(a)]), 0)
            self.assertEqual(main(['locking-study', '--baseline', str(a), '--output', str(b)]), 0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdicts'], {'P63a':'verified', 'P64a':'verified'})
            self.assertEqual(len(report['controls']), 4)
            for row in report['controls']:
                self.assertEqual(row['label'], 'intended')
                self.assertIsNone(row['response'])
            rows = report['cases']
            self.assertEqual(len(rows), 16)
            self.assertEqual([row['response'] for row in rows], [60]*8+[80]*8)
            for start in (0, 4, 8, 12):
                soft, stiff, low, high = rows[start:start+4]
                self.assertAlmostEqual(stiff['outgoing'][0]/soft['outgoing'][0], .55/.25)
                self.assertGreater(low['outgoing'][-1]-high['outgoing'][-1], .05)
                self.assertAlmostEqual(soft['incoming'][0], high['incoming'][0])
            self.assertLess(rows[4]['incoming'][0], rows[0]['incoming'][0])
            trial = get_injector(LuthierConfig()).inject(LockingTrial)
            self.assertEqual(report, trial.compare(a.read_bytes()))
            changed = json.loads(a.read_bytes())
            changed['cases'][0]['target']['frame'] += 1
            with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
                trial.compare(json.dumps(changed).encode())

    def test_serial_and_disconnected_substitutions(self):
        class Serial(PressurePlayer):
            def response(self, player): return lambda pressure: 0.

        class FixedBell(PressureLine):
            def trace(self, line, bell, drive, response):
                return super().trace(line, -.8, drive, response)

        class SerialConfig(LuthierConfig):
            def get_locking_player_class(self): return Serial

        class FixedConfig(LuthierConfig):
            def get_locking_bore_class(self): return FixedBell

        for config in (SerialConfig(), FixedConfig()):
            trial = get_injector(config).inject(LockingTrial)
            report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
            self.assertEqual(report['verdicts'], {'P63a':'refuted', 'P64a':'refuted'})
            for row in report['cases']:
                self.assertIsNone(row['response'])
                self.assertEqual(row['arrival'] is None, isinstance(config, FixedConfig))
