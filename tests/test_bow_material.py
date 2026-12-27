import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bow_update import BowDrive, BowMaterial, BowUpdateConfig, ModalBow, TensionString


class BowMaterialTests(unittest.TestCase):
    def setUp(self):
        self.wire = TensionString(.69, 3757.5, .000375, 153.)
        self.services = get_injector(BowUpdateConfig())

    def test_material_limits_and_cutoff(self):
        material = self.services.inject(BowMaterial)
        np.testing.assert_array_equal(material.spectrum(self.wire, 1900., 0., 0.),
                                      self.wire.spectrum(1900.))
        self.assertEqual(len(material.spectrum(self.wire, 1770., 180e9, 0.)[0]), 7)
        for cutoff, young, drag in ((220., 180e9, 0.), (1900., -1., 0.), (1900., 1., np.nan)):
            with self.assertRaises(ValueError):
                material.spectrum(self.wire, cutoff, young, drag)

    def test_motion_in_blocks(self):
        solver = self.services.inject(ModalBow)
        args = (*self.wire.spectrum(1900.), self.wire.projection(.13, 8),
                BowDrive(.085, 2., 100.), 48000)
        whole = solver.motion(*args, 120)
        first = solver.motion(*args, 41)
        rest = solver.motion(*args, 79, initial=first[-1])
        np.testing.assert_array_equal(whole, np.vstack((first, rest)))
        for invalid in (np.zeros(8), np.full(16, np.nan)):
            with self.assertRaises(ValueError):
                solver.motion(*args, 3, initial=invalid)

    def test_active_controls(self):
        class Flexible(BowMaterial):
            def spectrum(self, wire, cutoff, young, loss):
                return super().spectrum(wire, cutoff, 0., loss)

        class Undamped(BowMaterial):
            def spectrum(self, wire, cutoff, young, loss):
                return super().spectrum(wire, cutoff, young, 0.)

        class NoBending(AcceptanceConfig):
            def get_bow_material_class(self): return Flexible

        class NoDrag(AcceptanceConfig):
            def get_bow_material_class(self): return Undamped

        story = next(s for s in read_stories() if s.id == 'taloneth_bow_material')
        new_runner().run(story)
        for config in (NoBending, NoDrag):
            with self.subTest(config=config), self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(config).run(story)
