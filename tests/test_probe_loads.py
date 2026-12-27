import unittest

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bore_geometry import BoreGeometryConfig, ProbeCalibration


class ProbeLoadTests(unittest.TestCase):
    def test_standard_permutation_and_pole(self):
        service = get_injector(BoreGeometryConfig()).inject(ProbeCalibration)
        other = get_injector(BoreGeometryConfig()).inject(ProbeCalibration)
        self.assertIsNot(service, other)
        z = (2., 10., 12.)
        x = tuple(3j+10/t for t in z)
        for a, b in ((x, z), (x[::-1], z[::-1])):
            calibration = service.fit(a, b)
            for observed, target in zip(x, z):
                self.assertAlmostEqual(calibration.impedance(observed), target)
            self.assertAlmostEqual(calibration.impedance(3j+10/(5+1j)), 5+1j)
            for value in (3j, float('nan')):
                with self.assertRaises(ValueError):
                    calibration.impedance(value)

    def test_unresolved(self):
        service = get_injector(BoreGeometryConfig()).inject(ProbeCalibration)
        good = (2, 4, 1)
        for invalid in ((1, 1, 2), (2, 3, 3+1e-14), (1, 2), (1, 2, 3j*float('inf'))):
            for a, b in ((good, invalid), (invalid, good)):
                with self.assertRaises(ValueError):
                    service.fit(a, b)

    def test_scale_error_fails(self):
        class WrongScale(ProbeCalibration):
            def fit(self, ratios, loads):
                return super().fit(ratios, [2*z for z in loads])

        class Adverse(AcceptanceConfig):
            def get_probe_calibration_class(self): return WrongScale

        story = next(s for s in read_stories() if s.id == 'taloneth_probe_loads')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)
