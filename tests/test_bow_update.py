from math import exp, sqrt
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bow_update import BowDrive, BowTangent, BowUpdateConfig, ModalBow, TensionString


class BowUpdateTests(unittest.TestCase):
    def test_bounds_and_singular_contact(self):
        solver = get_injector(BowUpdateConfig()).inject(ModalBow)
        # Single mode at slip -.1 with slope -load*sqrt(200)*exp(-.5).
        load = (1+(1000/96000)**2)*96000*exp(.5)/sqrt(200)
        drive = BowDrive(.1, load, 100.)
        with self.assertRaisesRegex(ValueError, 'Singular'):
            solver.motion([1000], [0], [1], drive, 48000, 1)
        with self.assertRaises(ValueError):
            solver.motion([1000], [], [1], drive, 48000, 1)
        with self.assertRaises(ValueError):
            TensionString(0, 10, .01, 1)
        with self.assertRaises(ValueError):
            BowDrive(.05, -1., 100.)
        self.assertEqual(len(TensionString(.69, 3757.5, .000375, 153.).spectrum(20000.)[0]), 90)

    def test_local_state_and_no_load(self):
        solver = get_injector(BowUpdateConfig()).inject(ModalBow)
        def stroke(load):
            return solver.motion([1000], [0], [1], BowDrive(.05, load, 100.), 48000, 40)
        first = stroke(10.)
        self.assertGreater(np.linalg.norm(first), 0.)
        np.testing.assert_array_equal(stroke(0.), 0.)
        np.testing.assert_array_equal(first, stroke(10.))

    def test_adverse_substitutions(self):
        class Flat(BowTangent):
            def coefficients(self, drive, slip):
                force, _ = super().coefficients(drive, slip)
                return force, 0.

        class Fixed(ModalBow):
            def motion(self, omega, damping, contact, drive, rate_hz, frames):
                contact = TensionString(.69, 3757.5, .000375, 153.).projection(.13, len(contact))
                return super().motion(omega, damping, contact, drive, rate_hz, frames)

        class FrozenSlope(AcceptanceConfig):
            def get_bow_tangent_class(self): return Flat

        class FrozenSite(AcceptanceConfig):
            def get_modal_bow_class(self): return Fixed

        stories = {s.id: s for s in read_stories()}
        for key, config in (('friction_slope', FrozenSlope), ('bow_site', FrozenSite)):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(config).run(story)
