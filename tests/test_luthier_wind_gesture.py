"""Wind control schedules and independent loss of each movement mechanism."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_wind_gesture_trial import Slide, WindGestureSolver, WindGestureTrial


class WindGestureTests(unittest.TestCase):
    def test_fingers_lips_and_retained_pressure(self):
        with TemporaryDirectory() as folder:
            a, b = Path(folder)/'before', Path(folder)/'after'
            self.assertEqual(main(['wind-gesture-study', '--output', str(a)]), 0)
            self.assertEqual(main(['wind-gesture-study', '--baseline', str(a), '--output', str(b)]), 0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdicts'], dict(MOVE23='verified', MOVE24='verified',
                                                       P43a='verified', P43b='verified'))
            for key, misses in [('pads',20), ('slides',8), ('pipes',9)]:
                self.assertEqual(sum(not r['original_pass'] for r in result[key]), misses)
                self.assertTrue(all(r['invariant'] and r['passed'] for r in result[key]))
            self.assertEqual([r['ms'] for r in result['pads'] if r['after']['register']==2], [4,6,8])
            self.assertEqual([r['after']['first_hz'] for r in result['pads'] if r['ms']==8],
                             [590.625,570.125,319.125])
            self.assertEqual([r['after']['first_hz'] for r in result['pads'] if r['ms']==16],
                             [570.125]*3)
            self.assertEqual(sum(r['after']['upper_lock'] for r in result['slides']), 1)
            late = result['slides'][1]['after']
            self.assertEqual(late['intended_frame']-late['onset_frame'],960)
            tongue, breath, muted = [r['after'] for r in result['pipes'] if r['gap_ms']==16]
            self.assertEqual(tongue['mouth_pa'], 1.)
            self.assertLess(breath['mouth_pa'], .05)
            self.assertLess(tongue['internal_pa'], breath['internal_pa'])
            self.assertEqual((muted['internal_pa'],muted['audible_pa']), (1.,0.))
            changed = json.loads(a.read_bytes())
            changed['slides'][1]['gesture']['lip_ms'] = 0
            with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
                get_injector(LuthierConfig()).inject(WindGestureTrial).compare(json.dumps(changed).encode())

    def test_injected_frozen_moves_and_mute(self):
        class Static(WindGestureSolver):
            def pads(self, order, ms):
                return super().pads(order,16)

            def brass(self, path, block):
                return super().brass(Slide(0,0,0),block)

            def pipe(self, mode, gap_ms, block):
                return super().pipe('mute',gap_ms,block)

        class Control(LuthierConfig):
            def get_wind_gesture_solver_class(self): return Static

        trial = get_injector(Control()).inject(WindGestureTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdicts'], dict(MOVE23='refuted', MOVE24='refuted',
                                                   P43a='refuted', P43b='refuted'))
