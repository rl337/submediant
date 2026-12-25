"""HIT05 CLI replay, stale evidence and injected control."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_damper_trial import DamperSolver, DamperTrial


class DamperTests(unittest.TestCase):
    def test_paired_evidence(self):
        with TemporaryDirectory() as tmp:
            before, after = Path(tmp)/'before', Path(tmp)/'after'
            self.assertEqual(main(['damper-study','--output',str(before)]),0)
            self.assertEqual(main(['damper-study','--baseline',str(before),'--output',str(after)]),0)
            trial = get_injector(LuthierConfig()).inject(DamperTrial)
            report = json.loads(after.read_bytes())
            self.assertEqual(report,trial.compare(before.read_bytes()))
            self.assertEqual(report['verdict'],'verified')
            cases = report['cases']
            self.assertEqual(len(cases),9)
            free,half,full = [row['rates_per_s'] for row in cases[:3]]
            for i in (0,2):
                self.assertGreater(full[i],half[i])
                self.assertGreater(half[i],free[i])
            for i in (1,3):
                self.assertAlmostEqual(free[i],full[i],places=8)
            self.assertGreater(cases[-1]['rates_per_s'][3],12.)
            with self.assertRaisesRegex(ValueError,'mismatch'):
                trial.compare(b'{}')

    def test_disconnected_control(self):
        class Disconnected(DamperSolver):
            def solve(self, pad):
                return super().solve(replace(pad,pedal=1.))

        class Control(LuthierConfig):
            def get_damper_solver_class(self): return Disconnected

        trial = get_injector(Control()).inject(DamperTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(report['verdict'],'refuted')
        self.assertEqual([r['passed'] for r in report['cases']],[True,False,False]*3)
