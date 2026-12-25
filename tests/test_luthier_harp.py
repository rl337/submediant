"""STR07. Paired oscillator nulls, disc selection, phase and work."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_harp_trial import HarpAction, HarpTrial


class HarpTests(unittest.TestCase):
    def test_cli_beat_and_pedal_controls(self):
        with TemporaryDirectory() as root:
            before, after = [Path(root)/name for name in ('before.json', 'after.json')]
            self.assertEqual(main(['harp-study', '--output', str(before)]), 0)
            self.assertEqual(main(['harp-study', '--baseline', str(before),
                                   '--output', str(after)]), 0)
            result = json.loads(after.read_bytes())
            trial = get_injector(LuthierConfig()).inject(HarpTrial)
            self.assertEqual(trial.compare(before.read_bytes()), result)
            self.assertEqual(result['verdict'], 'verified')
            unison, pair = result['pairs']
            self.assertLess(unison['observed']['max_unison_error'], 1e-9)
            self.assertEqual(pair['before']['control']['minima_s'], [])
            self.assertEqual(pair['observed']['minima_s'], [.25, .75, 1.25, 1.75])
            for row in result['pedal']:
                index = row['before']['string']['index']
                self.assertEqual(row['unchanged'], index not in (7, 14))
                self.assertLess(row['work_residual'], 1e-9)
                if not row['unchanged']:
                    self.assertAlmostEqual(row['before']['free']['error_cents'], -100, places=3)
                    self.assertLess(abs(row['observed']['error_cents']), .001)
                    self.assertGreater(row['observed']['work_j'], 0)
            changed = json.loads(before.read_bytes())
            changed['pedal'][0]['eligible'] = True
            with self.assertRaisesRegex(ValueError, 'replay mismatch'):
                trial.compare(json.dumps(changed).encode())

    def test_injected_phase_inversion_and_locked_pair_refute(self):
        class BrokenAction(HarpAction):
            def pair(self, detuning_hz):
                return super().pair(0.)

            def pedal(self, string):
                trace, work = super().pedal(string)
                if self.selects(string):
                    trace[1:] *= -1
                return trace, work

        class Control(LuthierConfig):
            def get_harp_action_class(self): return BrokenAction

        trial = get_injector(Control()).inject(HarpTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        self.assertEqual([r['passed'] for r in result['pairs']], [True, False])
        self.assertEqual([r['passed'] for r in result['pedal']], [True, True, False, True, False, True])
        for row in result['pedal']:
            self.assertLess(abs(row['observed']['error_cents']), .001)
            self.assertLess(row['work_residual'], 1e-9)
