"""RE05. Keep the short edge visible and hold both ramps and seeds out."""
import json
import unittest

from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_curvature_trial import CurvatureTrial, GrowthCurve


class CurvatureTests(unittest.TestCase):
    def test_replay_and_refutation(self):
        trial = get_injector(LuthierConfig()).inject(CurvatureTrial)
        before = trial.measurement.baseline()
        result = trial.compare(json.dumps(before).encode())
        self.assertEqual(result['verdict'], 'refuted')
        self.assertEqual(len(result['groups']), 4)
        for group in result['groups']:
            self.assertEqual(len(group['leads']), 18)
            self.assertEqual(group['mistakes'], {'candidate':6, 'output':0})
            self.assertEqual({r['seed'] for r in group['cases']}, {43,71,101})
            for row in group['cases']:
                self.assertNotIn(row['target']['ramp_ms'], before['protocol']['training_ms'])
            short, long = group['edges']
            self.assertFalse(short['passed'] or long['passed'])
            self.assertAlmostEqual(short['median_ms']['previous'], 8.115384615)
            self.assertAlmostEqual(long['median_ms']['previous'], .5)
            self.assertAlmostEqual(long['median_ms']['candidate'], 1.701298701)
        before['groups'][0]['training']['6'][0]['output_ms'] += 1
        with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
            trial.compare(json.dumps(before).encode())

    def test_candidate_only_receives_calibration(self):
        class Constant(GrowthCurve):
            def predict(self, points, ramp_ms):
                return points[0].output_ms

        class Control(LuthierConfig):
            def get_curvature_clock_class(self): return Constant

        trial = get_injector(Control()).inject(CurvatureTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        for group in report['groups']:
            for row in group['cases']:
                edge = str(row['target']['distance_mm'])
                self.assertEqual(row['candidate']['prediction_ms'], group['training'][edge][0]['output_ms'])
