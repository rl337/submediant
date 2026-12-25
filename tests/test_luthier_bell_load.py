"""WIND08 and RE10. Preserve strict deltas without pinning roundoff direction."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_bell_load_study import X
from submediant.luthier_bell_load_trial import BellLoadSolver, BellLoadTrial
from submediant.luthier_bell_resolution import BellResolution


def baseline(measurement):
    return (json.dumps(measurement.baseline(),indent=2,allow_nan=False)+'\n').encode()


class BellLoadTests(unittest.TestCase):
    def test_independent_projection_and_resolution(self):
        with TemporaryDirectory() as root:
            a,b,c = [Path(root)/name for name in ('before','after','resolution')]
            self.assertEqual(main(['bell-load-study','--output',str(a)]),0)
            self.assertEqual(main(['bell-load-study','--baseline',str(a),'--output',str(b)]),0)
            self.assertEqual(main(['bell-load-study','--refine','--baseline',str(b),'--output',str(c)]),0)
            report = json.loads(b.read_bytes())
            for key in ('P58a','WIND08','P75a'):
                self.assertEqual(report['verdicts'][key],'verified')
            self.assertEqual(len(set(report['inlet_hashes'])),1)
            self.assertEqual(len(set(report['observed_hashes'])),3)
            self.assertEqual(report['exterior']['checks'],[True,False,False])
            self.assertLess(report['exterior']['frequency_errors'][-1],.005)
            self.assertGreater(report['colour_span_db'],20)
            self.assertGreater(min(report['pulse_deltas']),.02)
            ideal, *physical = report['cases']
            self.assertTrue(all(row['passed'] for row in physical))
            self.assertLess(ideal['after']['reactance_error'],1e-9)
            expected = 'verified' if ideal['delta']['reactance_error']<0 else 'refuted'
            self.assertEqual(report['verdicts']['P62a'],expected)
            self.assertEqual(report['verdict'],expected)
            refined = json.loads(c.read_bytes())
            self.assertEqual(refined['original_verdict'],expected)
            self.assertEqual(refined['verdict'],'verified')
            self.assertLess(refined['cases'][0]['ideal_relative_error'],1e-10)
            with self.assertRaisesRegex(ValueError,'paired report mismatch'):
                get_injector(LuthierConfig()).inject(BellResolution).compare(a.read_bytes())

    def test_changed_load_and_false_reciprocity(self):
        class Invalid(BellLoadSolver):
            def terminal(self, kind):
                return super().terminal(kind) + (.002j*X if kind=='release' else 0.)

            def admissible(self, z):
                return True

            def observe(self, kind, distance, colour):
                z,mic = super().observe(kind,distance,colour)
                return z*distance, mic

        class Control(LuthierConfig):
            def get_bell_load_solver_class(self): return Invalid

        injector = get_injector(Control())
        trial = injector.inject(BellLoadTrial)
        original = trial.compare(baseline(trial.measurement))
        self.assertEqual(original['verdicts'],dict(P58a='refuted',WIND08='refuted',
                                                  P62a='refuted',P75a='verified'))
        revised = injector.inject(BellResolution).compare(json.dumps(original).encode())
        self.assertEqual(revised['verdict'],'refuted')
        with self.assertRaisesRegex(ValueError,'evidence mismatch'):
            trial.compare(b'{}')
