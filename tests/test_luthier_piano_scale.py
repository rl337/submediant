"""XK04, XK05 and P02c. Check mechanical return separately from pitch and loss."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_piano_scale_trial import PianoScaleSolver, PianoScaleTrial


class PianoScaleTests(unittest.TestCase):
    def test_paired_controls(self):
        with TemporaryDirectory() as root:
            before, after = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['piano-scale-study', '--output', str(before)]), 0)
            self.assertEqual(main(['piano-scale-study', '--baseline', str(before),
                                   '--output', str(after)]), 0)
            original = json.loads(before.read_bytes())
            result = json.loads(after.read_bytes())
            self.assertEqual(result['verdicts'], dict(XK04='verified', XK05='verified', P02c='verified'))
            for wire, old in zip(result['wires'], original['wires'], strict=True):
                self.assertEqual(wire['partials_hz'], old['partials_hz'])
                self.assertAlmostEqual(wire['density_kg_m'], .025)
                self.assertGreater(wire['reduction_per_s'], 0)
            self.assertGreater(result['wires'][-1]['stretch_cents'], 11.)
            for row in result['axial']:
                self.assertGreater(row['quadratic_peak_n'], .01)
                self.assertEqual(row['before']['force_relative'], 1.)
                self.assertLess(row['energy_drift'], 1e-7)
                self.assertGreater(row['peak_transfer'], .0003)
            self.assertTrue(result['locations'])
            self.assertAlmostEqual(result['damper'][-1]['rates_per_s'][3], 8., delta=.01)
            original['wires'][0]['density_kg_m'] *= 2
            with self.assertRaisesRegex(ValueError, 'Piano scale baseline mismatch'):
                get_injector(LuthierConfig()).inject(PianoScaleTrial).compare(json.dumps(original))

    def test_no_return(self):
        class NoReaction(PianoScaleSolver):
            def trajectory(self, speed):
                force, energy, axial = super().trajectory(speed)
                return np.zeros_like(force), np.full_like(energy, energy[0]), np.zeros_like(axial)

        class Control(LuthierConfig):
            def get_piano_scale_solver_class(self):
                return NoReaction

        trial = get_injector(Control()).inject(PianoScaleTrial)
        raw = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(raw)
        self.assertEqual(result['verdicts'], dict(XK04='verified', XK05='refuted', P02c='refuted'))
        self.assertTrue(result['locations'])
