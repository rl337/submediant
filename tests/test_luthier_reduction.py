"""Bridge quadrature and injected piano anti-alias filtering."""
import unittest

import numpy as np

from submediant.luthier_contact import ContactResolution
from submediant.luthier_decimation import EquirippleContact
from submediant.luthier_bridge import Soundboard
from submediant.luthier_sparse_bridge import MomentBridge
from submediant.luthier_equipment import FamilyEquipmentConfig
from submediant.piano_equipment import PianoFactory
from test_luthier_families import equipment
from submediant.equipment_dsp import CedarFactory


class ReductionTests(unittest.TestCase):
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
        class Filtered(FamilyEquipmentConfig):
            def get_hammer_contact_class(self): return EquirippleContact
            def get_contact_resolution(self): return ContactResolution(4,True)
            def get_bridge_assembler_class(self): return MomentBridge

        custom,_ = equipment(Filtered)
        normal,_ = equipment()
        for factory in (PianoFactory,CedarFactory):
            self.assertNotEqual(custom.inject(factory).implementation_identity(),
                                normal.inject(factory).implementation_identity())
        self.assertIsInstance(custom.inject(PianoFactory).contact,EquirippleContact)
        self.assertIsInstance(custom.inject(CedarFactory).bridge.assembler,MomentBridge)
        self.assertFalse(normal.inject(PianoFactory).contact.resolution.lowpass)
        taps = np.asarray(custom.inject(PianoFactory).contact.coefficients())
        self.assertEqual(len(taps),65)
        self.assertAlmostEqual(taps.sum(),1.)
        np.testing.assert_array_equal(taps,taps[::-1])
