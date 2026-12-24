"""S02 checks the instrument path and paired measurement independently."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.bowed_dsp import ContactNoiseFactory
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_performance import BowedNote, BowTechnique
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_equipment import BowSurface, FamilyEquipmentConfig, RosinContact
from submediant.luthier_rosin_study import crossing
from submediant.luthier_rosin_trial import ExponentialRosin, RosinDesign, RosinTrial
from test_bowed_dsp import performed, blocks
from test_luthier_families import equipment


class RosinTests(unittest.TestCase):
    def test_constant_cap_reference_seconds(self):
        surface = BowSurface(torsional_admittance=0.)
        self.assertAlmostEqual(crossing(surface,0.,-.1,1.),.7/(8000*.1),places=13)

    def test_paired_verdict_and_replay(self):
        class Unchanged(RosinDesign):
            def create(self, surface):
                return RosinContact(surface)

        class Control(LuthierConfig):
            def get_rosin_design_class(self): return Unchanged

        with TemporaryDirectory() as tmp:
            baseline = Path(tmp)/'before.json'
            self.assertEqual(main(['rosin-study','--output',str(baseline)]),0)
            args = ['rosin-study','--baseline',str(baseline),'--output']
            for config,expected in ((Control(),'refuted'),(None,'verified')):
                output = Path(tmp)/(expected+'.json')
                self.assertEqual(main([*args,str(output)],config=config),0)
                result = json.loads(output.read_bytes())
                self.assertEqual(result['verdict'],expected)
                self.assertEqual(len(result['cases']),48)
                self.assertEqual(result['original_error_frames'],18)
                self.assertEqual(result['candidate_error_frames'],18 if config else 0)
            changed = json.loads(baseline.read_bytes())
            changed['cases'][0]['onset_frame'] += 1
            baseline.write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError,'replay mismatch'):
                get_injector(LuthierConfig()).inject(RosinTrial).compare(baseline.read_bytes())

    def test_equipment_replacement_and_session_replay(self):
        class Workshop(FamilyEquipmentConfig):
            def get_rosin_contact_class(self): return ExponentialRosin

        definition = CelloDefinition('c','Cello')
        notes = performed((BowedNote('a',0,2100,50,.5,'m',bow=BowTechnique(string='string-2')),))
        results = []
        for config,kind in ((FamilyEquipmentConfig,RosinContact),(Workshop,ExponentialRosin)):
            injector,_ = equipment(config)
            source = injector.inject(ContactNoiseFactory).create(definition,definition.strings[1])
            self.assertIs(type(source.friction),kind)
            results.append(blocks(source,notes,2400,2400)['out'])
            np.testing.assert_array_equal(results[-1],blocks(source,notes,2400,127)['out'])
        self.assertFalse(np.array_equal(*results))
