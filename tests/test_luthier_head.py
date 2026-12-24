"""HIT03 projection, solver replacement and invalid evidence."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_head_study import HeadStrike
from submediant.luthier_head_trial import HeadProjection, HeadTrial


class ReversedOrientation(HeadProjection):
    implementation_id = 'wrong-sine-sign'

    def project(self, hit):
        values = super().project(hit)
        values[:, 1] *= -1
        return values


class ReversedConfig(LuthierConfig):
    def get_head_projection_class(self):
        return ReversedOrientation


class HeadTests(unittest.TestCase):
    def test_disk_average_and_signed_control(self):
        with TemporaryDirectory() as tmp:
            baseline = Path(tmp)/'before.json'
            result = Path(tmp)/'after.json'
            main(['head-study', '--output', str(baseline)])
            main(['head-study', '--baseline', str(baseline), '--output', str(result)])
            report = json.loads(result.read_bytes())
            self.assertEqual(report['verdict'], 'verified')
            self.assertEqual(len(report['cases']), 18)
            self.assertEqual(report['cases'][0]['center_ratio'], 0)
            control = get_injector(ReversedConfig()).inject(HeadTrial)
            wrong = control.compare(baseline.read_bytes())
            self.assertEqual(wrong['verdict'], 'refuted')
            self.assertTrue(all(max(abs(x) for x in row['pair_delta']) < 1e-12
                                for row in wrong['cases']))
            with self.assertRaisesRegex(ValueError, 'reference mismatch'):
                control.compare(b'{}')

    def test_disk_must_fit(self):
        with self.assertRaises(ValueError):
            HeadStrike(.9, 0., .15)
