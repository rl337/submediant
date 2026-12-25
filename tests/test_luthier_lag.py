"""XA20. Distinguish phase sensitivity from local interpolation precision."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_lag_trial import LagMeter, LagTrial


class LagTests(unittest.TestCase):
    def test_phase_scan_and_replay(self):
        with TemporaryDirectory() as folder:
            a, b = Path(folder)/'before', Path(folder)/'after'
            self.assertEqual(main(['lag-study','--output',str(a)]),0)
            self.assertEqual(main(['lag-study','--baseline',str(a),'--output',str(b)]),0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdict'],'verified')
            self.assertEqual(len(report['cases']),40)
            self.assertEqual(report['previous_error_frames'],17446)
            self.assertEqual(report['error_frames'],0.)
            self.assertGreater(report['max_shift_frames'],180)
            for c in report['cases']:
                self.assertEqual(c['pressure_delta_pa'],0.)
                self.assertGreater(c['residual_rms'],0.)
                self.assertEqual(len(c['comparisons']),9)
                for pair in c['comparisons']:
                    self.assertLessEqual(abs(pair['frame']-pair['before']['first']),1)
            altered = json.loads(a.read_bytes())
            altered['cases'][0]['signals']['dry'][0]['first'] += 1
            with self.assertRaisesRegex(ValueError,'XA20 baseline mismatch'):
                get_injector(LuthierConfig()).inject(LagTrial).compare(json.dumps(altered).encode())

    def test_inside_bracket_is_insufficient(self):
        class Nearest(LagMeter):
            def crossing(self, first, left, right): return first

        class Control(LuthierConfig):
            def get_lag_meter_class(self): return Nearest

        trial = get_injector(Control()).inject(LagTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(report['error_frames'],0.)
        self.assertEqual(report['verdict'],'refuted')
