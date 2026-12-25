"""HIT08. Impulse controls for two moving rims."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_hats_trial import HatsTrial, MovingRims


class HatsTests(unittest.TestCase):
    def test_elastic_impact_and_clearance(self):
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'before', Path(tmp)/'after'
            self.assertEqual(main(['hats-study', '--output', str(a)]), 0)
            self.assertEqual(main(['hats-study', '--baseline', str(a), '--output', str(b)]), 0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdict'], 'verified')
            self.assertEqual(len(result['cases']), 7)
            for row in result['cases'][-2:]:
                self.assertEqual(row['observed']['impulse_ns'], 0)
                self.assertIsNone(row['observed']['first_s'])
            service = get_injector(LuthierConfig()).inject(HatsTrial)
            self.assertEqual(result, service.compare(a.read_bytes()))
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                service.compare(b'{}')

    def test_bottom_motion_matters(self):
        class StationaryStart(MovingRims):
            def impact(self, pair): return super().impact(replace(pair, bottom_speed=0.))

        class Control(LuthierConfig):
            def get_moving_rims_class(self): return StationaryStart

        trial = get_injector(Control()).inject(HatsTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        self.assertFalse(result['cases'][-1]['passed'])
