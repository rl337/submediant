"""RE07. Preserve failed subgroups and reject training or meter drift."""
import json
import unittest

from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_lag_curve_trial import LagCurveSolver, LagCurveTrial, compare_leads
from submediant.luthier_lag_trial import LagMeter


class LagCurveTests(unittest.TestCase):
    def test_paired_predictions(self):
        trial = get_injector(LuthierConfig()).inject(LagCurveTrial)
        before = trial.measurement.baseline()
        result = trial.compare(json.dumps(before).encode())
        self.assertEqual(result['verdict'],'refuted')
        self.assertEqual([g['passed'] for g in result['groups']],[True,False,False,False])
        for g in result['groups']:
            self.assertEqual(len(g['cases']),42)
            self.assertEqual({c['seed'] for c in g['cases']},{131,167,211})
            self.assertTrue(all(c['ramp_ms'] not in (8,18,32,46,60) for c in g['cases']))
            self.assertTrue(g['edges'][1]['passed'])
            self.assertEqual(g['leads']['sign_errors'],{'output':0,'candidate':0})
            self.assertEqual(len(g['leads']['pairs']),21)
        before['groups'][0]['calibration']['6'][0]['lag'][0] += 1
        with self.assertRaisesRegex(ValueError,'RE07 baseline mismatch'):
            trial.compare(json.dumps(before).encode())

    def test_control_and_failed_prerequisite(self):
        class NoLag(LagCurveSolver):
            def predict(self, calibration, ramp_ms):
                return [0.]*3

        class Substitute(LuthierConfig):
            def get_lag_curve_solver_class(self): return NoLag

        trial = get_injector(Substitute()).inject(LagCurveTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertTrue(all(not g['leads']['passed'] for g in report['groups']))

        class Rounded(LagMeter):
            def crossing(self, first, left, right): return first

        class BadMeter(LuthierConfig):
            def get_lag_meter_class(self): return Rounded

        with self.assertRaisesRegex(ValueError,'XA20 failed'):
            get_injector(BadMeter()).inject(LagCurveTrial).measurement.baseline()

    def test_tie_boundary_and_sign(self):
        def row(t):
            return dict(seed=1,ramp_ms=10,target=[0,t,0],output=[0,t,0],candidate=[0,-t,0])
        result = compare_leads([row(12),row(10),row(13),row(10)])
        self.assertEqual([p['tie'] for p in result['pairs']],[True,False])
        self.assertEqual(result['sign_errors']['candidate'],1)
