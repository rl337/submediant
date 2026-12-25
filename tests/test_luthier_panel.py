"""Finite-width bridge geometry and equipment injection."""
from dataclasses import replace
import unittest

import numpy as np

from submediant.equipment_dsp import CedarFactory
from submediant.luthier_bridge import BridgeAssembler, BridgeString, Soundboard
from submediant.luthier_equipment import FamilyEquipmentConfig
from submediant.luthier_panel import FiniteWidthBridge
from test_luthier_families import equipment


class PanelTests(unittest.TestCase):
    def test_equipment_and_geometry(self):
        class Workshop(FamilyEquipmentConfig):
            def get_bridge_assembler_class(self): return FiniteWidthBridge

        a = equipment()[0].inject(CedarFactory)
        b = equipment(Workshop)[0].inject(CedarFactory)
        self.assertIs(type(a.bridge.assembler),BridgeAssembler)
        self.assertNotEqual(a.implementation_identity(),b.implementation_identity())
        model = b.bridge.assembler
        strings = (BridgeString(220.,.3),)
        board = Soundboard(rib_station=.5)
        bare = replace(board,rib_height_m=0.)
        original = a.bridge.assembler.assemble(bare,strings)
        control = model.assemble(bare,strings)
        reinforced = model.assemble(board,strings)
        for name in ('mass','stiffness','ports','damping'):
            np.testing.assert_array_equal(getattr(original,name),getattr(control,name))
        for name in ('mass','stiffness'):
            delta = getattr(reinforced,name)-getattr(control,name)
            self.assertGreater(np.linalg.eigvalsh(delta).min(),-1e-9)
            self.assertGreater(delta[2,2],0.)  # mode (1,2) has a node on the centerline
        with self.assertRaisesRegex(ValueError,'outside panel'):
            model.assemble(replace(board,rib_station=.99),strings)
