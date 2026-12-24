"""AIR01 paired validation, limits and a deliberately disconnected branch."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from submediant.luthier_bore_trial import BoreSolver
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_holes_study import CASES, HZ, HolesMeasurement, target
from submediant.luthier_holes_trial import HolesSolver, HolesTrial


class HolesTests(unittest.TestCase):
    def test_no_branches(self):
        plain = replace(CASES[0], positions_m=(), opened=())
        expected = BoreSolver().solve(plain.tube, HZ)
        for z in (target(plain), HolesSolver().solve(plain)):
            np.testing.assert_allclose(z, expected, rtol=1e-10)

    def test_native_and_disconnected(self):
        class Disconnected(HolesSolver):
            implementation_id = 'disconnected'
            def solve(self, case):
                return super().solve(replace(case, positions_m=case.positions_m[1:], opened=case.opened[1:]))

        class Control(LuthierConfig):
            def get_holes_solver_class(self): return Disconnected

        with TemporaryDirectory() as tmp:
            baseline = Path(tmp)/'baseline'
            self.assertEqual(main(['holes-study','--output',str(baseline)]), 0)
            data = json.loads(baseline.read_bytes())
            self.assertEqual([c['baseline']['first_abs'] for c in data['cases']], [0]*3)
            for config, verdict in ((None,'verified'), (Control(),'refuted')):
                output = Path(tmp)/verdict
                self.assertEqual(main(['holes-study','--baseline',str(baseline),
                                       '--output',str(output)], config=config), 0)
                result = json.loads(output.read_bytes())
                self.assertEqual(result['verdict'], verdict)
                self.assertTrue(all(c['passed'] for c in result['controls']))
                if config is None:
                    for case in result['cases']:
                        self.assertLess(case['delta']['held_mae'], 0)
                        self.assertEqual(case['delta']['first_abs'], 0)
            data['cases'].reverse()
            with self.assertRaises(ValueError):
                HolesTrial(HolesMeasurement(BoreSolver()), HolesSolver()).compare(json.dumps(data).encode())
