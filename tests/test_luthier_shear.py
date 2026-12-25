"""STR06. Common limit, sign reversal and suppressed gradient control."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_shear_trial import ShearTrial, BandContact


class ShearTests(unittest.TestCase):
    def test_shear(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['shear-study','--output',str(a)]),0)
            self.assertEqual(main(['shear-study','--baseline',str(a),'--output',str(b)]),0)
            data = json.loads(b.read_bytes())
            self.assertEqual(data['verdict'],'verified')
            rows = data['cases']
            for i in (0,3):
                for a,b,c in zip(*(r['resolutions'] for r in rows[i:i+3]),strict=True):
                    self.assertEqual(a['release_frames'],c['release_frames'][::-1])
                    self.assertEqual(b['edge_lag_frames'],[0,0])
                    self.assertAlmostEqual(a['rms_n'],c['rms_n'])
            trial = get_injector(LuthierConfig()).inject(ShearTrial)
            with self.assertRaisesRegex(ValueError,'mismatch'):
                trial.compare(b'{}')

    def test_uniform_only_refuted(self):
        class Uniform(BandContact):
            def speeds(self, n, gradient): return super().speeds(n,0.)

        class Control(LuthierConfig):
            def get_shear_solver_class(self): return Uniform

        trial = get_injector(Control()).inject(ShearTrial)
        data = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(data['verdict'],'refuted')
        self.assertEqual(sum(r['passed'] for r in data['cases']),2)
