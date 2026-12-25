"""HIT04 CLI replay, stale evidence and injected control."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_unison_trial import UnisonSolver, UnisonTrial


class UnisonTests(unittest.TestCase):
    def test_paired_evidence(self):
        with TemporaryDirectory() as tmp:
            before, after = Path(tmp)/'before', Path(tmp)/'after'
            self.assertEqual(main(['unison-study','--output',str(before)]),0)
            self.assertEqual(main(['unison-study','--baseline',str(before),'--output',str(after)]),0)
            trial = get_injector(LuthierConfig()).inject(UnisonTrial)
            report = json.loads(after.read_bytes())
            self.assertEqual(report,trial.compare(before.read_bytes()))
            self.assertEqual(report['verdict'],'verified')
            cases = report['cases']
            self.assertEqual(len(cases),4)
            self.assertEqual(cases[0]['result']['peak_receiver_j'],0.)
            unison = cases[1]['result']
            self.assertAlmostEqual(unison['receiver_fraction'],.22385235,places=7)
            self.assertGreater(unison['decay_per_s'][0],6*unison['decay_per_s'][1])
            self.assertLess(unison['bridge_j'][1],1e-20)
            self.assertGreater(cases[3]['result']['bridge_j'][1],1e-6)
            with self.assertRaisesRegex(ValueError,'mismatch'):
                trial.compare(b'{}')

    def test_disconnected_control(self):
        class Disconnected(UnisonSolver):
            def solve(self, pair):
                return super().solve(replace(pair,bridge_ns_m=0.))

        class Control(LuthierConfig):
            def get_unison_solver_class(self): return Disconnected

        trial = get_injector(Control()).inject(UnisonTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(report['verdict'],'refuted')
        self.assertEqual([r['passed'] for r in report['cases']],[True,False,True,False])
