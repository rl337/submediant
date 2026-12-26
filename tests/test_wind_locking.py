"""Regression checks for the standalone pressure path and its adverse controls."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.component_model import RATE
from submediant.luthier_acoustic_models import AcousticModelConfig
from submediant.wind_acoustics import Cylinder
from submediant.wind_locking import MouthResponse, TravelingBore


class TravelingBoreTests(unittest.TestCase):
    def test_unequal_delays_and_repeated_echoes_start_at_rest(self):
        bore = get_injector(AcousticModelConfig()).inject(TravelingBore)
        tubes = (Cylinder(344/RATE, .01), Cylinder(344*3/RATE, .01))
        drive = np.zeros(18)
        drive[0] = 1.
        incident = np.zeros_like(drive)
        incident[8], incident[16] = -.5, .125
        for _ in range(2):
            incoming, outgoing = bore.trace(tubes, -.5, drive, MouthResponse(.5))
            np.testing.assert_allclose(incoming, incident, atol=1e-13)
            np.testing.assert_allclose(outgoing, drive+.5*incident, atol=1e-13)

    def test_invalid_geometry_and_drive(self):
        bore = get_injector(AcousticModelConfig()).inject(TravelingBore)
        tube = Cylinder(344/RATE, .01)
        for sections, bell, wave in (([], 0., [1.]), ([tube], 1.1, [1.]), ([tube], 0., [np.nan]),
                                      ([Cylinder(344*1.5/RATE, .01)], 0., [1.])):
            with self.subTest(sections=sections, bell=bell, wave=wave), self.assertRaises(ValueError):
                bore.trace(sections, bell, np.array(wave), MouthResponse())

    def test_missing_return_or_fixed_reflection_rejected(self):
        class Prescribed(TravelingBore):
            def trace(self, tubes, reflection, drive_pa, mouth):
                return super().trace(tubes, reflection, drive_pa, MouthResponse())

        class FixedBell(TravelingBore):
            def trace(self, tubes, reflection, drive_pa, mouth):
                return super().trace(tubes, -.8, drive_pa, mouth)

        class NoFeedback(AcceptanceConfig):
            def get_traveling_bore_class(self): return Prescribed

        class NoChange(AcceptanceConfig):
            def get_traveling_bore_class(self): return FixedBell

        stories = {s.id: s for s in read_stories()}
        for name in ("taloneth_lip_echo", "taloneth_reed_echo"):
            with self.subTest(story=name), self.assertRaisesRegex(AssertionError, "response"):
                new_runner(NoFeedback).run(stories[name])
        with self.assertRaisesRegex(AssertionError, "arrival"):
            new_runner(NoChange).run(stories["taloneth_imposed_pitch"])
