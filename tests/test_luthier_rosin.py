"""Injection and repeatability of exponential sticking contact."""
import unittest

import numpy as np

from submediant.bowed_dsp import ContactNoiseFactory
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_performance import BowedNote, BowTechnique
from submediant.luthier_equipment import BowSurface, FamilyEquipmentConfig, RosinContact
from submediant.luthier_rosin import ExponentialRosin
from test_bowed_dsp import performed, blocks
from test_luthier_families import equipment


class RosinTests(unittest.TestCase):
    def test_zero_admittance_uses_original_contact(self):
        surface = BowSurface(torsional_admittance=0.)
        for speed in (.1,-.1):
            for displacement in (0.,.0003):
                self.assertEqual(ExponentialRosin(surface)._response(displacement, speed, .7),
                                 RosinContact(surface)._response(displacement, speed, .7))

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
