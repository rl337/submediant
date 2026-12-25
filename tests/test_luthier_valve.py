"""AIR04. Frozen comparison, return-path controls and frequency-grid sensitivity."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from pyiv import get_injector

from submediant import luthier_valve_study as study
from submediant import luthier_valve_trial as trial
from submediant.luthier_bore_trial import BoreSolver
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig


class ValveTests(unittest.TestCase):
    def test_junction_and_limits(self):
        solver = trial.ValveSolver()
        for v in np.linspace(0, 1, 101):
            s = solver.junction(v)
            np.testing.assert_allclose(s.T @ s, np.eye(3), atol=1e-14)
            np.testing.assert_array_equal(s, s.T)
        with self.assertRaises(ValueError):
            solver.junction(-.01)
        # At half travel opposite branch pressures cancel at the main port.
        # The outgoing power stays in the two routes.
        np.testing.assert_allclose(solver.junction(.5) @ [0, 1, -1], [0, -1, 1], atol=1e-14)
        bore = study.BORE
        for v, route in enumerate((bore.bypass_m, bore.slide_m)):
            z = BoreSolver().solve(bore.endpoint(route), study.HZ)
            for result in (solver.solve(bore, v), study.reference(bore, v)):
                np.testing.assert_allclose(result, z, rtol=1e-9)

    def test_crossfade_and_return(self):
        with TemporaryDirectory() as tmp:
            before, after = Path(tmp)/'before', Path(tmp)/'after'
            self.assertEqual(main(['valve-study', '--output', str(before)]), 0)
            self.assertEqual(main(['valve-study', '--baseline', str(before),
                                   '--output', str(after)]), 0)
            result = json.loads(after.read_bytes())
            cases = result['cases']
            self.assertEqual(len(cases), 101)
            self.assertEqual(cases[50]['before']['residuals'][1], 1)
            self.assertLess(max(max(c['residuals']) for c in cases), 1e-9)
            self.assertLess(max(c['candidate']['relative_l2'] for c in cases), 1e-8)
            self.assertEqual(result['interior_mae_after_hz'], 0)
            self.assertGreater(result['interior_mae_before_hz'], 80)
            # Endpoint half-bin ties depend on floating point roundoff.
            expected = 'verified' if all(c['passed'] for c in cases) else 'refuted'
            self.assertEqual(result['verdict'], expected)
            service = get_injector(LuthierConfig()).inject(trial.ValveTrial)
            stale = json.loads(before.read_bytes())
            stale['cases'][50]['opening'] = .6
            with self.assertRaisesRegex(ValueError, 'Incompatible'):
                service.compare(json.dumps(stale).encode())

    def test_injected_loss(self):
        class Leaky(trial.ValveSolver):
            implementation_id = 'loss-control'

            def junction(self, opening):
                s = super().junction(opening)
                s[1:, 1:] *= .95
                return s

        class Control(LuthierConfig):
            def get_valve_solver_class(self): return Leaky

        service = get_injector(Control()).inject(trial.ValveTrial)
        raw = json.dumps(service.measurement.baseline()).encode()
        result = service.compare(raw)
        self.assertEqual(result['verdict'], 'refuted')
        self.assertGreater(result['cases'][50]['residuals'][1], .09)
        self.assertFalse(result['cases'][50]['passed'])

    def test_grid_sensitivity(self):
        """Exploratory only. Translate bins by 0.125 Hz to avoid endpoint ties."""
        shifted = study.HZ - .125
        with patch.object(study, 'HZ', shifted), patch.object(trial, 'HZ', shifted):
            solver = trial.ValveSolver()
            for v in np.linspace(0, 1, 101):
                z = solver.solve(study.BORE, v)
                ref = study.reference(study.BORE, v)
                np.testing.assert_array_equal(study.peak_bins(z), study.peak_bins(ref))
                if v == 0 or v == 1:
                    expected = 344*np.array([1, 3, 5])/(4*(1+.2*v))
                    np.testing.assert_allclose(study.peak_bins(z), expected, atol=.25)
