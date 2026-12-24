"""Paired CLI checks and replacement controls for L2-C01 and L2-B01."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_contact import ContactResolution, HammerContact
from submediant.luthier_decimation import ContactDesign, EquirippleContact
from submediant.luthier_bridge import BridgeAssembler, Soundboard
from submediant.luthier_sparse_bridge import MomentBridge
from submediant.luthier_contact_trial import ContactTrial
from submediant.luthier_sparse_bridge import PinTrial
from submediant.luthier_equipment import FamilyEquipmentConfig
from submediant.piano_equipment import PianoFactory
from test_luthier_families import equipment
from submediant.equipment_dsp import CedarFactory


class ReductionTests(unittest.TestCase):
    def test_measure_compare_and_negative_controls(self):
        class Unchanged(ContactDesign):
            def create(self, factor):
                return HammerContact(ContactResolution(factor,True))

        class Control(LuthierConfig):
            def get_contact_design_class(self): return Unchanged
            def get_moment_bridge_class(self): return BridgeAssembler

        for command,count,trial in (('contact-study',4,ContactTrial),('pin-study',3,PinTrial)):
            with self.subTest(command=command),TemporaryDirectory() as tmp:
                native = Path(tmp)/'native.json'
                self.assertEqual(main([command,'--output',str(native)]),0)
                original = native.read_bytes()
                for config,verdict in ((Control(),'refuted'),(None,'verified')):
                    output = Path(tmp)/(verdict+'.json')
                    self.assertEqual(main([command,'--baseline',str(native),'--output',str(output)],
                                          config=config),0)
                    report = json.loads(output.read_bytes())
                    self.assertEqual(len(report['cases']),count)
                    self.assertEqual(report['verdict'],verdict)
                    self.assertEqual(native.read_bytes(),original)
                damaged = json.loads(original)
                damaged['cases'].pop()
                with self.assertRaisesRegex(ValueError,'Inconclusive'):
                    get_injector(LuthierConfig()).inject(trial).compare(json.dumps(damaged).encode())

    def test_sparse_weights_and_stations(self):
        bridge = MomentBridge()
        for size in range(2,65):
            board = Soundboard(pins=size)
            masses = bridge.pin_masses(board)
            self.assertGreaterEqual(min(masses),0.)
            self.assertAlmostEqual(sum(masses),board.bridge_kg,places=13)
        pins = np.arange(9*2*4).reshape(9,2,4)
        for i,row in enumerate(pins):
            np.testing.assert_array_equal(bridge.attachment(pins,i/8),row)

    def test_equipment_override_changes_identity_and_preserves_defaults(self):
        class Study(FamilyEquipmentConfig):
            def get_hammer_contact_class(self): return EquirippleContact
            def get_contact_resolution(self): return ContactResolution(4,True)
            def get_bridge_assembler_class(self): return MomentBridge

        custom,_ = equipment(Study)
        normal,_ = equipment()
        for factory in (PianoFactory,CedarFactory):
            self.assertNotEqual(custom.inject(factory).implementation_identity(),
                                normal.inject(factory).implementation_identity())
        self.assertIsInstance(custom.inject(PianoFactory).contact,EquirippleContact)
        self.assertIsInstance(custom.inject(CedarFactory).bridge.assembler,MomentBridge)
        self.assertFalse(normal.inject(PianoFactory).contact.resolution.lowpass)
