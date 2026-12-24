"""P01 finite-width geometry, equipment injection and frozen comparison."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.equipment_dsp import CedarFactory
from submediant.luthier_bridge import BridgeAssembler, BridgeString, Soundboard
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_equipment import FamilyEquipmentConfig
from submediant.luthier_panel_trial import FiniteWidthBridge, PanelTrial
from test_luthier_families import equipment


class PanelTests(unittest.TestCase):
    def test_verdict_and_replay(self):
        class Control(LuthierConfig):
            def get_finite_width_bridge_class(self): return BridgeAssembler

        with TemporaryDirectory() as tmp:
            baseline = Path(tmp)/'before.json'
            self.assertEqual(main(['panel-study','--output',str(baseline)]),0)
            for config,expected in ((Control(),'refuted'),(None,'verified')):
                output = Path(tmp)/(expected+'.json')
                self.assertEqual(main(['panel-study','--baseline',str(baseline),
                                       '--output',str(output)],config=config),0)
                result = json.loads(output.read_bytes())
                self.assertEqual(result['verdict'],expected)
                self.assertEqual(len(result['cases']),4)
                if config is None:
                    self.assertEqual(result['shift_cases'],3)
                    for row in result['cases']:
                        self.assertLess(row['after']['relative_error'],1e-10)
            changed = json.loads(baseline.read_bytes())
            changed['cases'][1]['peak_hz'] += .25
            with self.assertRaisesRegex(ValueError,'replay mismatch'):
                get_injector(LuthierConfig()).inject(PanelTrial).compare(json.dumps(changed).encode())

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
