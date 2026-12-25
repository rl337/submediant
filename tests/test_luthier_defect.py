"""BODY03. Surface event replay and transport ablation."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_defect_trial import DefectTrial, SurfaceMotion


class DefectTests(unittest.TestCase):
    def test_crossings_and_switch(self):
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'before', Path(tmp)/'after'
            self.assertEqual(main(['defect-study', '--output', str(a)]), 0)
            self.assertEqual(main(['defect-study', '--baseline', str(a), '--output', str(b)]), 0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdict'], 'verified')
            for row in result['cases']:
                self.assertEqual(len(row['events']), 9)
                self.assertEqual(sum(5400 < e['frame'] <= 7200 for e in row['clock']), 2)
                self.assertEqual([e['direction'] for e in row['events']], [1]*6+[-1]*3)
                self.assertEqual(row['events'][-1]['position_um'], row['events'][3]['position_um'])
            trial = get_injector(LuthierConfig()).inject(DefectTrial)
            self.assertEqual(result, trial.compare(a.read_bytes()))
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                trial.compare(b'{}')

    def test_injected_block_dependent_motion(self):
        class Drift(SurfaceMotion):
            def travel(self, surface, block):
                run = super().travel(surface, block)
                if block == 127:
                    run['events'][0]['frame'] += 1
                return run

        class Control(LuthierConfig):
            def get_surface_motion_class(self): return Drift

        trial = get_injector(Control()).inject(DefectTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'], 'refuted')
