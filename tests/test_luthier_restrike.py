"""HIT01 comparison, null intervention and replay checks."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_contact import HammerContact
from submediant.luthier_hammer_study import PROTOCOL as H01
from submediant.luthier_restrike_study import WireCrossing, impulse
from submediant.luthier_restrike_trial import MovingWireContact, RestrikeTrial
from submediant.piano_hammer import PianoHammer


class FreshOnly(MovingWireContact):
    implementation_id = 'ignore-incoming-motion'

    def force(self, hammer, wire, velocity):
        return super().force(hammer, WireCrossing(wire.hz, 0.), velocity)


class ResetConfig(LuthierConfig):
    def get_moving_wire_contact_class(self):
        return FreshOnly


class RestrikeTests(unittest.TestCase):
    def test_frozen_comparison_and_negative_control(self):
        with TemporaryDirectory() as tmp:
            baseline = Path(tmp)/'before.json'
            main(['restrike-study', '--output', str(baseline)])
            for config, verdict in ((ResetConfig(), 'refuted'), (LuthierConfig(), 'verified')):
                output = Path(tmp)/(verdict+'.json')
                main(['restrike-study', '--baseline', str(baseline), '--output', str(output)],
                     config=config)
                report = json.loads(output.read_bytes())
                self.assertEqual(report['verdict'], verdict)
                self.assertEqual(len(report['cases']), 6)
                for row in report['cases']:
                    self.assertTrue(row['resting_parity'])
                    self.assertEqual(row['passed'], verdict == 'verified')
            changed = json.loads(baseline.read_bytes())
            changed['cases'][0]['target_ns'] *= 2
            with self.assertRaisesRegex(ValueError, 'replay mismatch'):
                get_injector(LuthierConfig()).inject(RestrikeTrial).compare(json.dumps(changed).encode())

    def test_h01_force_bins_at_rest(self):
        engine = get_injector(LuthierConfig())
        contact = engine.inject(HammerContact)
        candidate = engine.inject(MovingWireContact)
        hammer = PianoHammer()
        for hz in H01['frequencies_hz']:
            for velocity in H01['velocities']:
                np.testing.assert_array_equal(
                    candidate.force(hammer, WireCrossing(hz, 0.), velocity),
                    contact.force(hammer, hz, velocity))

    def test_impulse_units_and_validation(self):
        self.assertAlmostEqual(impulse([2.]*240), .02)
        for bad in ([], [0.], [-1., 2.], [float('nan')]):
            with self.assertRaises(ValueError):
                impulse(bad)
