from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.apex_motion import ApexBore, ApexModes, ApexMotionConfig, ParallelReed, ReedJunction


class ApexMotionTests(unittest.TestCase):
    def test_boundaries_and_fresh_pressure(self):
        with self.assertRaises(ValueError):
            ApexBore(.5, .04, .5, 1., 343.)
        engine = get_injector(ApexMotionConfig()).inject(ParallelReed)
        bore = ReedJunction(360., 3., .05, 343., 490., 2200., 30., 8000., .97, .95)
        drive, opening = np.full(500, .55), np.full(500, .6)
        for invalid in (replace(bore, tip_m=.0001), replace(bore, tip_m=1.)):
            with self.assertRaises(ValueError):
                engine.pressure(invalid, drive, opening, 96000)
        with self.assertRaises(ValueError):
            engine.pressure(bore, drive, opening[:-1], 96000)
        first = engine.pressure(bore, drive, opening, 96000)
        self.assertGreater(np.max(abs(first)), .01)
        np.testing.assert_allclose(engine.pressure(bore, drive, opening*0, 96000), 0., atol=1e-12)
        np.testing.assert_array_equal(first, engine.pressure(bore, drive, opening, 96000))

    def test_injected_shortcuts(self):
        class Lumped(ApexModes):
            def phase(self, distance_m, wave_number, *, lumped):
                return super().phase(distance_m, wave_number, lumped=True)

        class Fixed(ParallelReed):
            def pressure(self, neck, mouth, aperture, rate_hz):
                return super().pressure(replace(neck, tip_m=.08), mouth, aperture, rate_hz)

        class Adverse(AcceptanceConfig):
            def get_apex_modes_class(self): return Lumped
            def get_parallel_reed_class(self): return Fixed

        stories = {s.id: s for s in read_stories()}
        for name in ('taloneth_apex_vent', 'taloneth_apex_pressure'):
            with self.subTest(name=name):
                new_runner().run(stories[name])
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Adverse).run(stories[name])
