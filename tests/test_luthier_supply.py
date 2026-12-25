"""AIR05. Coupled and independently regulated outlets."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_supply_trial import SupplySolver, SupplyTrial


class SupplyTests(unittest.TestCase):
    def test_demand_and_isolation(self):
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'a', Path(tmp)/'b'
            self.assertEqual(main(['supply-study', '--output', str(a)]), 0)
            self.assertEqual(main(['supply-study', '--baseline', str(a), '--output', str(b)]), 0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdict'], 'verified')
            rows = report['cases']
            self.assertEqual(len(rows), 6)
            for r in rows:
                self.assertEqual(r['isolated']['sag_pa'], 0)
                self.assertGreater(r['partner']['sag_pa'], 40)
                self.assertLess(r['peak_error_pa'], .01)
                self.assertEqual(r['errors']['recovery_ms'], 0)
            for low, high in zip(rows[::2], rows[1::2], strict=True):
                self.assertGreater(high['measured']['sag_pa'], low['measured']['sag_pa'])
            trial = get_injector(LuthierConfig()).inject(SupplyTrial)
            self.assertEqual(report, trial.compare(a.read_bytes()))
            with self.assertRaisesRegex(ValueError, 'Incompatible'):
                trial.compare(b'{}')

    def test_leak_between_supplies(self):
        class Crossed(SupplySolver):
            def trace(self, s, demand, shared):
                return super().trace(s, demand, True)
        class Control(LuthierConfig):
            def get_supply_solver_class(self): return Crossed
        trial = get_injector(Control()).inject(SupplyTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(report['verdict'], 'refuted')
        self.assertFalse(any(r['passed'] for r in report['cases']))
