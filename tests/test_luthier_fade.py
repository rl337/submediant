"""CORE05. Hold the absolute and historical relative gates independent."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_fault_study import AbruptSwitch
from submediant.luthier_fade_trial import FadeTrial


class FadeTests(unittest.TestCase):
    def test_phase_sweep_preserves_relative_failures(self):
        with TemporaryDirectory() as tmp:
            before, after = Path(tmp)/'before',Path(tmp)/'after'
            self.assertEqual(main(['fade-study','--output',str(before)]),0)
            self.assertEqual(main(['fade-study','--baseline',str(before),'--output',str(after)]),0)
            result = json.loads(after.read_bytes())
            self.assertEqual(result['verdict'],'verified')
            self.assertEqual(len(result['cases']),10)
            positions = [p for row in result['cases'] for p in row['positions']]
            self.assertEqual(len(positions),320)
            self.assertEqual(sum(p['ratio_gate'] for p in positions if p['start']==601),6)
            self.assertTrue(any(p['delta_fs']>0 for p in positions))
            self.assertTrue(all(p['step_fs']<=.0001 and p['valid'] for p in positions))
            self.assertTrue(all(r['worst_fs']<r['worst_abrupt_fs'] for r in result['cases']))

    def test_abrupt_control(self):
        class Control(LuthierConfig):
            def get_fault_switch_class(self): return AbruptSwitch

        trial = get_injector(Control()).inject(FadeTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result['verdict'],'refuted')
        self.assertTrue(all(r['worst_fs']==r['worst_abrupt_fs'] for r in result['cases']))
