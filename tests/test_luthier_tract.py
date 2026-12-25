"""AIR07. Oral identity, cavity opening and an injected formant-only control."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_tract_study import oral_only
from submediant.luthier_tract_trial import TractSolver, TractTrial


class TractTests(unittest.TestCase):
    def test_tract_series(self):
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'a', Path(tmp)/'b'
            self.assertEqual(main(['tract-study', '--output', str(a)]), 0)
            self.assertEqual(main(['tract-study', '--baseline', str(a), '--output', str(b)]), 0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdict'], 'verified')
            rows = result['cases']
            self.assertEqual(len(rows), 12)
            for i in (0, 4, 8):
                self.assertLess(rows[i]['before']['control']['relative_l2'], 1e-9)
                for row, expected in zip(rows[i+1:i+4], (261, 452, 657), strict=True):
                    self.assertLess(abs(row['candidate']['min_hz']-expected), 1)
                    self.assertLess(row['delta']['min_error_hz'], 0)
            trial = get_injector(LuthierConfig()).inject(TractTrial)
            self.assertEqual(trial.compare(a.read_bytes()), result)
            with self.assertRaisesRegex(ValueError, 'Incompatible'):
                trial.compare(b'{}')

    def test_ignoring_nasal_branch_fails_open_cases(self):
        class Oral(TractSolver):
            transfer = staticmethod(oral_only)
        class Control(LuthierConfig):
            def get_tract_solver_class(self): return Oral
        trial = get_injector(Control()).inject(TractTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(report['verdict'], 'refuted')
        self.assertEqual(sum(r['passed'] for r in report['cases']), 3)
