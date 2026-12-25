"""MOVE20/21 and RE08. Preserve the original failure under resolution changes."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_keyboard_refinement import KeyboardRefinement, RefinedMotion
from submediant.luthier_keyboard_trial import KeyboardMotion, KeyboardTrial


class KeyboardTests(unittest.TestCase):
    def test_release_edges_and_convergence(self):
        with TemporaryDirectory() as folder:
            a,b,c = [Path(folder)/name for name in ('gates','motion','refined')]
            self.assertEqual(main(['keyboard-study','--output',str(a)]),0)
            self.assertEqual(main(['keyboard-study','--baseline',str(a),'--output',str(b)]),0)
            self.assertEqual(main(['keyboard-study','--refine','--baseline',str(b),'--output',str(c)]),0)
            initial = json.loads(b.read_bytes())
            self.assertEqual(initial['verdicts'],dict(MOVE20='verified',MOVE21='refuted',XK06='refuted'))
            hand = initial['hand']
            self.assertEqual(sum(r['feasible'] for r in hand),8)
            self.assertEqual({r['after']['bottom'] for r in hand},{600,1080})
            for row in initial['pedals']:
                self.assertTrue(row['timing_pass'])
                self.assertFalse(row['energy_pass'])
                result = row['after']
                late = row['inputs']['capture_offset']==1
                self.assertEqual(result['captured'],[61] if late else [60,61])
                self.assertEqual(result['soft_at_strike'],not late)
                self.assertEqual(result['left_conflict'],row['inputs']['soft_release']==1200)
            report = json.loads(c.read_bytes())
            self.assertEqual(report['verdict'],'verified')
            self.assertEqual(report['original_verdicts'],initial['verdicts'])
            for peak in report['peaks']:
                self.assertLess(peak['after'],1e-10)
                self.assertAlmostEqual(peak['before']/peak['after'],16,delta=.1)
            self.assertEqual(len(report['cases']),36)
            self.assertTrue(all(r['after']['pad_work_j'][2]==0 for r in report['cases']))

    def test_injected_controls_and_replay(self):
        class NeverResets(KeyboardMotion):
            def hand(self, case):
                return dict(super().hand(case),repeat=False)

        class SilentBoard(RefinedMotion):
            def energy(self, controls):
                return dict(super().energy(controls),board_j=0.)

        class Control(LuthierConfig):
            def get_keyboard_motion_class(self): return NeverResets
            def get_keyboard_refined_motion_class(self): return SilentBoard

        native = get_injector(LuthierConfig()).inject(KeyboardTrial)
        evidence = (json.dumps(native.measurement.baseline(),indent=2)+'\n').encode()
        trial = get_injector(Control()).inject(KeyboardTrial)
        self.assertEqual(trial.compare(evidence)['verdicts']['MOVE20'],'refuted')
        with self.assertRaisesRegex(ValueError,'baseline mismatch'):
            trial.compare(b'{}')

        class Disconnected(LuthierConfig):
            def get_keyboard_refined_motion_class(self): return SilentBoard

        retry = get_injector(Disconnected()).inject(KeyboardRefinement)
        paired = native.compare(evidence)
        self.assertEqual(retry.compare(json.dumps(paired).encode())['verdict'],'refuted')
        paired['pedals'][0]['after']['board_j'] = 0.
        with self.assertRaisesRegex(ValueError,'RE08 baseline mismatch'):
            retry.compare(json.dumps(paired).encode())
