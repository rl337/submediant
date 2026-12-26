"""Independent checks for scattered valve power and peak measurement."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.luthier_acoustic_models import AcousticModelConfig
from submediant.wind_valve import ResonancePeaks, ValveScattering


class ValveTests(unittest.TestCase):
    def test_unitary_scattering_and_resolved_maxima(self):
        injector = get_injector(AcousticModelConfig())
        solver = injector.inject(ValveScattering)
        for fraction in (0., .17, .5, .88, 1.):
            matrix = solver.junction(fraction)
            np.testing.assert_allclose(matrix @ matrix.T, np.eye(3), atol=1e-14)
        with self.assertRaises(ValueError):
            solver.junction(1.1)
        peaks = injector.inject(ResonancePeaks)
        np.testing.assert_allclose(peaks.estimate(np.array([0, 1, 1, 0]), 10., 2., 1), [13.])
        with self.assertRaises(ValueError):
            peaks.estimate(np.array([0, 1, 1, 1, 0]), 10., 2., 1)

    def test_missing_return_and_spectrum_mutation(self):
        class Discarded(ValveScattering):
            def junction(self, opening):
                result = super().junction(opening)
                result[1:, 1:] = 0.
                return result

        class Mutating(ResonancePeaks):
            def estimate(self, response, *args):
                values = super().estimate(response, *args)
                if np.iscomplexobj(response):
                    response[0] = 0.
                return values

        class MissingPeak(ResonancePeaks):
            def estimate(self, response, *args):
                values = super().estimate(response, *args)
                return values[:1] if np.iscomplexobj(response) else values

        class Incomplete(AcceptanceConfig):
            def get_resonance_peaks_class(self): return MissingPeak

        class NoReturns(AcceptanceConfig):
            def get_valve_scattering_class(self): return Discarded

        class BadMeter(AcceptanceConfig):
            def get_resonance_peaks_class(self): return Mutating

        stories = {s.id: s for s in read_stories()}
        with self.assertRaisesRegex(AssertionError, "power_error"):
            new_runner(NoReturns).run(stories["taloneth_slide_power"])
        with self.assertRaisesRegex(AssertionError, "three ordered"):
            new_runner(Incomplete).run(stories["taloneth_valve_peaks"])
        with self.assertRaisesRegex(AssertionError, "preserved"):
            new_runner(BadMeter).run(stories["taloneth_valve_peaks"])
