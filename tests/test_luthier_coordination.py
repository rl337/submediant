"""Hand and foot schedules preserve score offsets and separate acoustic loss."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_coordination_trial import ContactSchedule, CoordinationTrial


class CoordinationTests(unittest.TestCase):
    def test_paired_study_and_score_boundaries(self):
        with TemporaryDirectory() as folder:
            a, b = Path(folder)/'before', Path(folder)/'after'
            self.assertEqual(main(['coordination-study', '--output', str(a)]), 0)
            self.assertEqual(main(['coordination-study', '--baseline', str(a), '--output', str(b)]), 0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdict'], 'verified')
            self.assertEqual(len(result['cases']), 38)
            hands, feet, rhythms, partials = (
                [r for r in result['cases'] if r['key']==key]
                for key in ('MOVE08','MOVE11','MOVE25','P45a'))
            self.assertEqual([r['predicted_overlap'] for r in hands], [1,0,0]*2)
            self.assertEqual([r['predicted_overlap'] for r in feet], [721,720,1,0,1,0,0,0])
            self.assertEqual([r['after']['first_conflict'] for r in hands], ['next',None,None]*2)
            self.assertEqual(sum(r['after']['status']=='infeasible' for r in rhythms), 3)
            for left, right in zip(rhythms[::2], rhythms[1::2], strict=True):
                self.assertEqual(left['predicted_errors'][:2], right['predicted_errors'][:2])
                self.assertEqual(left['hand_minus_kick'], 64)
                self.assertEqual(right['hand_minus_kick'], 48)
                self.assertEqual(left['kick_minus_hat'], 64)
                self.assertEqual(left['score'][-1]['event']['frame'], 1200)
            for unloaded, half, full in zip(partials[::3],partials[1::3],partials[2::3],strict=True):
                self.assertGreater(unloaded['after'][0], half['after'][0])
                self.assertGreater(half['after'][0], full['after'][0])
            self.assertAlmostEqual(partials[0]['after'][2], partials[2]['after'][2])
            self.assertGreater(partials[3]['after'][2], partials[5]['after'][2])
            trial = get_injector(LuthierConfig()).inject(CoordinationTrial)
            changed = json.loads(a.read_bytes())
            changed['calibration'][0] += 1
            with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
                trial.compare(json.dumps(changed).encode())

    def test_unreserved_transfer_only_breaks_feet(self):
        class Instant(ContactSchedule):
            def release(self, key, inputs):
                return inputs['dwell'] if key=='MOVE11' else super().release(key, inputs)

        class Control(LuthierConfig):
            def get_coordination_solver_class(self): return Instant

        trial = get_injector(Control()).inject(CoordinationTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
        self.assertEqual(result['verdicts'], dict(MOVE08='verified', MOVE11='refuted',
                                                  MOVE25='verified', P45a='verified'))
