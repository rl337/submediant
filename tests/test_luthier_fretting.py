"""MOVE15 occupancy, pressure, substitution and travel controls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_fretting_trial import FrettingTrial, HandSchedule


class FrettingTests(unittest.TestCase):
    def test_hand(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['fretting-study','--output',str(a)]),0)
            self.assertEqual(main(['fretting-study','--baseline',str(a),'--output',str(b)]),0)
            data = json.loads(b.read_bytes())
            self.assertEqual(data['verdict'],'verified')
            cases = {r['before']['name']:r['observed'] for r in data['cases']}
            self.assertEqual(sum(bool(c['conflicts']) for c in cases.values()),5)
            self.assertEqual(cases['substitute--120']['overlap_frames'],120)
            self.assertEqual(cases['barre-1.2']['minimum_pa'],15000)
            self.assertAlmostEqual(cases['shift-3.0']['max_shift_m'],.12210592)
            trial = get_injector(LuthierConfig()).inject(FrettingTrial)
            with self.assertRaisesRegex(ValueError,'mismatch'):
                trial.compare(b'{}')

    def test_collapsed_frets(self):
        class Collapsed(HandSchedule):
            def position(self,c): return 0., super().position(c)[1]

        class Control(LuthierConfig):
            def get_fretting_solver_class(self): return Collapsed

        trial = get_injector(Control()).inject(FrettingTrial)
        data = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(data['verdict'],'refuted')
