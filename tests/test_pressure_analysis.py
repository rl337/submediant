"""Check direction, observability, branch domain and provider replacements."""
import unittest
from dataclasses import replace

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.pressure_analysis import BoreIdentifier, LipStability, LipSystem, PressureProbe


class PressureTests(unittest.TestCase):
    def test_invalid_observations(self):
        injector = get_injector(AcceptanceConfig())
        calibration = injector.inject(PressureProbe).calibrate(np.eye(2), np.eye(2), 10.)
        with self.assertRaises(ValueError):
            calibration.estimate([[1., .01]], .01)
        with self.assertRaises(ValueError):
            injector.inject(BoreIdentifier).fit(np.arange(1, 9), np.zeros(8), 2)
        lip = injector.inject(LipStability)
        system = LipSystem(200, 160, 0, 0)
        with self.assertRaises(ValueError):
            lip.cycle(system, 500, .1)
        self.assertIsNone(lip.attack(system, 100, 200, .002, .002, .001, .01, .1))

    def test_stories_detect_substitutions(self):
        class Detuned(BoreIdentifier):
            def fit(self, *args):
                return tuple(replace(m, pole=m.pole+1j) for m in super().fit(*args))

        class WrongPlane(PressureProbe):
            def calibrate(self, *args):
                return replace(super().calibrate(*args), characteristic=1.)

        class Frozen(LipStability):
            def forced(self, system, *args):
                return super().forced(replace(system, phase_rad=0), *args)

            def attack(self, *args):
                return None

        class Broken(AcceptanceConfig):
            def get_lip_stability_class(self): return Frozen
            def get_pressure_probe_class(self): return WrongPlane
            def get_bore_identifier_class(self): return Detuned

        stories = {s.id: s for s in read_stories()}
        for key in ('hidden_notch', 'probe_plane', 'lip_phase', 'lip_growth'):
            with self.subTest(key=key), self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(Broken).run(stories['taloneth_'+key])
