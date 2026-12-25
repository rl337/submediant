"""HIT06. Check loaded peaks and injection of a disconnected resonator."""
from dataclasses import replace
import json
import unittest

from pyiv import get_injector

from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_resonator_trial import ResonatorTrial, TubeSolver


class ResonatorTests(unittest.TestCase):
    def test_sweep(self):
        trial = get_injector(LuthierConfig()).inject(ResonatorTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result['verdict'], 'verified')
        self.assertEqual(result['cases'][2]['peaks_hz'], [422.,457.375])
        self.assertEqual(result['cases'][-1]['peaks_hz'], [440.])
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            trial.compare(b'{}')

    def test_disconnected_control(self):
        class Bare(TubeSolver):
            def assemble(self, c):
                return super().assemble(replace(c, coupling=0.))

        class Control(LuthierConfig):
            def get_resonator_solver_class(self): return Bare

        trial = get_injector(Control()).inject(ResonatorTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual([r['passed'] for r in result['cases']], [False]*5+[True])
