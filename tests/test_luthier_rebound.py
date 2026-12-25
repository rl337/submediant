"""MOVE05 CLI replay, stale evidence and injected control."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_rebound_trial import ReboundSolver, ReboundTrial


class ReboundTests(unittest.TestCase):
    def test_paired_evidence(self):
        with TemporaryDirectory() as tmp:
            before, after = Path(tmp)/'before', Path(tmp)/'after'
            self.assertEqual(main(['rebound-study','--output',str(before)]),0)
            self.assertEqual(main(['rebound-study','--baseline',str(before),'--output',str(after)]),0)
            trial = get_injector(LuthierConfig()).inject(ReboundTrial)
            report = json.loads(after.read_bytes())
            self.assertEqual(report,trial.compare(before.read_bytes()))
            self.assertEqual(report['verdict'],'verified')
            cases = report['cases']
            self.assertEqual(len(cases),6)
            for a,b in zip(cases[::2],cases[1::2],strict=True):
                free,checked = a['result'],b['result']
                self.assertEqual(free['first_ns'],checked['first_ns'])
                self.assertGreater(checked['grip_to_apex_ns'],0.)
                for key in ('height_m','time_s','second_ns'):
                    self.assertLess(checked[key],free[key])
            self.assertAlmostEqual(cases[-1]['result']['time_s'],.12148023,places=6)
            with self.assertRaisesRegex(ValueError,'mismatch'):
                trial.compare(b'{}')

    def test_disconnected_control(self):
        class Disconnected(ReboundSolver):
            def solve(self, stroke):
                return super().solve(replace(stroke,drag_per_s=0.))

        class Control(LuthierConfig):
            def get_rebound_solver_class(self): return Disconnected

        trial = get_injector(Control()).inject(ReboundTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(report['verdict'],'refuted')
        self.assertEqual([r['passed'] for r in report['cases']],[True,False]*3)
