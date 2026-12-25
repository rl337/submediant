"""MOVE10. Foot-only dynamics and switch chatter."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_pedal_trial import PedalMotion, PedalTrial


class PedalTests(unittest.TestCase):
    def test_silent_release_grip_and_chatter(self):
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'before', Path(tmp)/'after'
            self.assertEqual(main(['pedal-study', '--output', str(a)]), 0)
            self.assertEqual(main(['pedal-study', '--baseline', str(a), '--output', str(b)]), 0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdict'], 'verified')
            self.assertEqual(len(result['cases']), 34)
            self.assertEqual([r['switches'] for r in result['ramps']], [20, 20])
            for case in result['cases']:
                if case['motion']['silent']:
                    self.assertEqual(case['observed']['residual_j'], 0)
                    self.assertIsNone(case['observed']['e90_ms'])
            service = get_injector(LuthierConfig()).inject(PedalTrial)
            self.assertEqual(service.compare(a.read_bytes()), result)
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                service.compare(b'{}')

    def test_wrong_switch_count(self):
        class Chatter(PedalMotion):
            def switches(self, rate): return [100., 105., 110., 300.]

        class Control(LuthierConfig):
            def get_pedal_motion_class(self): return Chatter

        trial = get_injector(Control()).inject(PedalTrial)
        self.assertEqual(trial.compare(json.dumps(trial.measurement.baseline()).encode())['verdict'],
                         'refuted')
