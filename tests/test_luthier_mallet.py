"""HIT02 paired evidence and injected negative control."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_mallet_study import MalletImpact, ratio_db
from submediant.luthier_mallet_trial import MovingMallet, MalletTrial


class SlowClock(MovingMallet):
    implementation_id = 'clock-10-percent-slow'

    def strike(self, hit):
        db, duration = super().strike(hit)
        return db, duration*1.1


class ClockConfig(LuthierConfig):
    def get_moving_mallet_class(self):
        return SlowClock


class MalletTests(unittest.TestCase):
    def test_held_out_contacts_and_bad_clock(self):
        with TemporaryDirectory() as tmp:
            first, second = Path(tmp)/'before.json', Path(tmp)/'after.json'
            main(['mallet-study', '--output', str(first)])
            main(['mallet-study', '--baseline', str(first), '--output', str(second)])
            result = json.loads(second.read_bytes())
            self.assertEqual(result['verdict'], 'verified')
            self.assertEqual(len(result['cases']), 12)
            for row in result['cases']:
                self.assertLessEqual(row['error_db'], .75*row['before']['error_db'])
                self.assertLessEqual(row['duration_error_fraction'], .05)
            trial = get_injector(ClockConfig()).inject(MalletTrial)
            wrong = trial.compare(first.read_bytes())
            self.assertEqual(wrong['verdict'], 'refuted')
            self.assertTrue(all(not row['passed'] for row in wrong['cases']))
            self.assertEqual(wrong['implementation'], SlowClock.implementation_id)
            self.assertIs(type(get_injector(LuthierConfig()).inject(MovingMallet)), MovingMallet)
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                trial.compare(b'{}')

    def test_energy_units_and_fundamental_node(self):
        self.assertAlmostEqual(ratio_db([10., .2, .8]), -10.)
        with self.assertRaisesRegex(ValueError, 'Fundamental node'):
            MalletImpact(5e5, 1., .224)
