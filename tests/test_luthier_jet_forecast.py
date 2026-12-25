"""RE14 and RE15. Fresh seeds, matched controls and no observed timing input."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_jet_forecast_trial import JetForecastSolver, JetForecastTrial, score


class JetForecastTests(unittest.TestCase):
    def test_independent_holdouts(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['jet-forecast-study','--output',str(a)]),0)
            self.assertEqual(main(['jet-forecast-study','--baseline',str(a),'--output',str(b)]),0)
            result = json.loads(b.read_bytes())
        self.assertEqual(result['verdicts'], {'RE14':'refuted','RE15':'refuted'})
        self.assertEqual(len(result['groups']),4)
        seeds = {'RE14':set(), 'RE15':set()}
        for group in result['groups']:
            study = group['study']
            fresh = [r for r in group['cases'] if r['grid']==study]
            seeds[study].update(c['seed'] for c in fresh)
            self.assertEqual(len(fresh),320 if study=='RE14' else 384)
            self.assertTrue({r['seed'] for r in group['training']}.isdisjoint(
                r['seed'] for r in group['cases']))
            self.assertTrue(all(r['margin_frames']>0 and r['seed']!=r['shuffled_seed'] for r in fresh))
            self.assertFalse(group['scores']['fresh']['checks']['shuffled'])
            if study=='RE15':
                self.assertEqual(group['scores']['pooled']['count'],686)
                self.assertFalse(group['scores']['pooled']['checks']['output'])
        self.assertTrue(seeds['RE14'].isdisjoint(seeds['RE15']))

    def test_injected_zero_shift_and_rejected_edit(self):
        class Blind(JetForecastSolver):
            def predict(self, model, ramp_ms, jet):
                return [0.]*3

        class Control(LuthierConfig):
            def get_jet_forecast_solver_class(self):
                return Blind

        trial = get_injector(Control()).inject(JetForecastTrial)
        before = trial.measurement.baseline()
        for group in before['groups']:
            observed = trial.group(group)
            self.assertFalse(observed['passed'])
            for case in observed['cases']:
                self.assertEqual(case['candidate'],case['unchanged'])
                self.assertEqual(case['candidate'],case['shuffled'])
        before['groups'][0]['training'].pop()
        with self.assertRaisesRegex(ValueError,'Jet forecast baseline mismatch'):
            trial.compare(json.dumps(before).encode())

    def test_strict_controls(self):
        case = dict(target=[0]*3,candidate=[0]*3,output=[8]*3,matched=[6]*3,
                    previous=[5]*3,unchanged=[3]*3,shuffled=[3]*3)
        for study in ('RE14','RE15'):
            self.assertTrue(score(study,[case])['passed'])
            self.assertFalse(score(study,[dict(case,output=[2]*3)])['passed'])
            self.assertFalse(score(study,[dict(case,shuffled=[0]*3)])['passed'])
        self.assertFalse(score('RE14',[dict(case,unchanged=[2]*3)])['passed'])
        self.assertTrue(score('RE15',[dict(case,unchanged=[2]*3)])['passed'])
