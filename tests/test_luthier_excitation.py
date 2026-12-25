"""P68. Separate externally forced pitch from passive and seeded onset checks."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_excitation_trial import ExcitationDesign, ExcitationTrial


class ExcitationTests(unittest.TestCase):
    def test_passive_modes_and_matched_noise(self):
        with TemporaryDirectory() as tmp:
            before, after = Path(tmp)/'before', Path(tmp)/'after'
            self.assertEqual(main(['excitation-study','--output',str(before)]),0)
            self.assertEqual(main(['excitation-study','--baseline',str(before),'--output',str(after)]),0)
            result = json.loads(after.read_bytes())
            self.assertEqual(result['verdicts'], {'P68a':'verified', 'P68b':'verified'})
            self.assertEqual([p['delta_hz'] for p in result['pipes']], [-15., -12.5])
            for pipe in result['pipes']:
                self.assertEqual(pipe['ratios'], [1.,3.,5.])
            self.assertEqual(len(result['cases']), 12)
            for row in result['cases']:
                self.assertTrue(row['partition_invariant'])
                low, high = row['matched']
                self.assertEqual(low, row['before']['independent'][0])
                self.assertEqual(low['input_sha256'], high['input_sha256'])
                self.assertGreater(low['onset_ms'], high['onset_ms'])
            changed = json.loads(before.read_bytes())
            changed['cases'][0]['attack']['seed'] += 1
            with self.assertRaisesRegex(ValueError, 'P68 baseline mismatch'):
                get_injector(LuthierConfig()).inject(ExcitationTrial).compare(json.dumps(changed).encode())

    def test_changing_input_at_high_gain_refutes_only_noise_control(self):
        class Resampled(ExcitationDesign):
            def noise(self, attack, gain, block):
                samples = super().noise(attack, gain, block)
                return samples if gain==1.10 else (-x for x in samples)

        class Control(LuthierConfig):
            def get_excitation_design_class(self): return Resampled

        trial = get_injector(Control()).inject(ExcitationTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdicts'], {'P68a':'verified', 'P68b':'refuted'})
        for row in result['cases']:
            self.assertTrue(row['partition_invariant'])
            self.assertGreater(row['advance_ms'], 0)
