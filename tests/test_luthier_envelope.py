"""RE04. Replay the external scalar fixture with both prerequisites active."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_envelope_trial import EnvelopeTrial, PressureClock
from submediant.luthier_excitation_trial import ExcitationDesign


class EnvelopeTests(unittest.TestCase):
    def test_frozen_proxy_and_fresh_attacks(self):
        with TemporaryDirectory() as folder:
            a, b = Path(folder)/'before', Path(folder)/'after'
            self.assertEqual(main(['envelope-study', '--output', str(a)]), 0)
            self.assertEqual(main(['envelope-study', '--baseline', str(a), '--output', str(b)]), 0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdict'], 'verified')
            self.assertEqual([c['id'] for c in result['controls']], ['P68b', 'P69a'])
            self.assertEqual(len(result['groups']), 4)
            for group in result['groups']:
                self.assertEqual(len(group['validation']), 12)
                self.assertEqual({r['seed'] for r in group['calibration']}, {17})
                self.assertEqual({r['target']['ramp_ms'] for r in group['calibration']}, {8, 60})
                self.assertEqual({r['target']['ramp_ms'] for r in group['validation']}, {18, 32, 46})
                self.assertEqual(group['current_misses'], 0)
                self.assertTrue(all(l['correct'] for l in group['leads']))
                self.assertAlmostEqual(group['current_ms'], (33 if group['hiss'] else 46)/26)
            altered = json.loads(a.read_bytes())
            altered['groups'][0]['validation'][0]['early_ms'] += 1
            trial = get_injector(LuthierConfig()).inject(EnvelopeTrial)
            with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
                trial.compare(json.dumps(altered).encode())

    def test_biased_clock_and_missing_prerequisite(self):
        class Late(PressureClock):
            def predict(self, training, ramp_ms):
                early, growth = super().predict(training, ramp_ms)
                return early+20, growth

        class Biased(LuthierConfig):
            def get_envelope_clock_class(self): return Late

        trial = get_injector(Biased()).inject(EnvelopeTrial)
        evidence = json.dumps(trial.measurement.baseline()).encode()
        self.assertEqual(trial.compare(evidence)['verdict'], 'refuted')

        class ChangedNoise(ExcitationDesign):
            def noise(self, attack, gain, block):
                for x in super().noise(attack, gain, block):
                    yield x if gain==1.10 else -x

        class Unpaired(LuthierConfig):
            def get_excitation_design_class(self): return ChangedNoise

        with self.assertRaisesRegex(ValueError, 'Failed P68b'):
            get_injector(Unpaired()).inject(EnvelopeTrial).compare(evidence)
