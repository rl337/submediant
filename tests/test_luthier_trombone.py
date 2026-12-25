"""WIND03. A returning packet distinguishes sealed storage from loss."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_trombone_trial import TromboneSolver, TromboneTrial


class TromboneTests(unittest.TestCase):
    def test_cli_pair(self):
        with TemporaryDirectory() as folder:
            a, b = Path(folder)/'before', Path(folder)/'after'
            self.assertEqual(main(['trombone-study','--output',str(a)]), 0)
            self.assertEqual(main(['trombone-study','--baseline',str(a),'--output',str(b)]), 0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdict'], 'verified')
            trial = get_injector(LuthierConfig()).inject(TromboneTrial)
            self.assertEqual(report, trial.compare(a.read_bytes()))
            loops = report['loops']
            self.assertEqual([(r['after']['frame'],r['after']['exit']) for r in loops[::2]],
                             [(120,'tail'),(160,'lead'),(120,'lead'),(180,'tail')])
            for dry, damped in zip(loops[::2],loops[1::2],strict=True):
                self.assertAlmostEqual(dry['after']['returned_j'], 1/34400, places=14)
                self.assertLess(damped['after']['returned_j'], damped['after']['stored_j'])
                self.assertGreater(damped['after']['lost_j'], 0.)
            self.assertAlmostEqual(report['extra_path_m'],.020,places=12)
            self.assertEqual([r['after']['work_j']>0 for r in report['motion'][4:]],
                             [False,False,True,True])
            for row in report['ports']:
                if row['area_ratio']==1.:
                    self.assertAlmostEqual(row['reduction_w'],0.,places=15)
            changed = json.loads(a.read_bytes())
            changed['loops'][0]['gesture']['reopen_frame'] += 1
            with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
                trial.compare(json.dumps(changed).encode())

    def test_branch_and_power_replacements(self):
        class ClearLoop(TromboneSolver):
            def branch(self, bore, gesture, loss):
                return dict(super().branch(bore, gesture, loss), returned_j=0.)

        class SwapPressures(TromboneSolver):
            def scatter(self, pressures, impedances):
                return pressures[::-1]

        for solver, failures in ((ClearLoop, {'P13a','P54b','WIND03'}), (SwapPressures, {'XA08'})):
            class Control(LuthierConfig):
                def get_trombone_solver_class(self): return solver

            trial = get_injector(Control()).inject(TromboneTrial)
            result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
            self.assertEqual(result['verdict'], 'refuted')
            self.assertEqual({k for k,v in result['verdicts'].items() if v=='refuted'}, failures)
