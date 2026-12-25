"""XA23. Pre-onset windows, seed permutation, injection and frozen evidence."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_turbulence_study import TurbulenceMeasurement
from submediant.luthier_turbulence_trial import TurbulenceMeter, TurbulenceTrial


class TurbulenceTests(unittest.TestCase):
    def test_prefixes(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'base', Path(root)/'trial'
            self.assertEqual(main(['turbulence-study','--output',str(a)]),0)
            self.assertEqual(main(['turbulence-study','--baseline',str(a),'--output',str(b)]),0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdict'],'verified')
            self.assertEqual(len(report['groups']),12)
            self.assertEqual(sum(g['count'] for g in report['groups']),714)
            self.assertEqual(min(g['min_margin_frames'] for g in report['groups']),76)
            for condition in report['conditions']:
                rows = condition['cases']
                self.assertCountEqual([r['shuffled_seed'] for r in rows],[r['seed'] for r in rows])
                for row in rows:
                    self.assertNotEqual(row['seed'],row['shuffled_seed'])
                    self.assertLess(row['after_error_m_s'],1e-10)
                    self.assertGreater(row['shuffled_error_m_s'],1e-6)
            changed = json.loads(a.read_bytes())
            changed['conditions'][0]['cases'][0]['seed'] += 1
            with self.assertRaisesRegex(ValueError,'XA23 baseline mismatch'):
                get_injector(LuthierConfig()).inject(TurbulenceTrial).compare(json.dumps(changed).encode())

    def test_controls(self):
        class Unsigned(TurbulenceMeter):
            def signature(self, moments):
                return list(map(abs,super().signature(moments)))

        class Overlap(TurbulenceMeasurement):
            def baseline(self):
                result = super().baseline()
                result['conditions'][0]['cases'][0]['left_frames']['pressure'] = 288
                return result

        class Control(LuthierConfig):
            def get_turbulence_meter_class(self):
                return meter

            def get_turbulence_measurement_class(self):
                return measurement

        for meter,measurement in ((Unsigned,TurbulenceMeasurement),(TurbulenceMeter,Overlap)):
            trial = get_injector(Control()).inject(TurbulenceTrial)
            report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
            self.assertEqual(report['verdict'],'refuted')
            if measurement is Overlap:
                self.assertEqual(report['groups'][0]['min_margin_frames'],0)
                self.assertEqual(sum(not g['passed'] for g in report['groups']),1)
