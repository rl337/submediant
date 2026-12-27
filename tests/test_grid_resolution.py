import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.luthier_acoustic_models import AcousticModelConfig
from submediant.wind_valve import ResonancePeaks


class GridResolutionTests(unittest.TestCase):
    def test_extrema_in_frequency_order(self):
        peaks = get_injector(AcousticModelConfig()).inject(ResonancePeaks)
        z = np.array([2., 0., 2., 2., 1., 2.])
        original = z.copy()
        np.testing.assert_allclose(peaks.extrema(z, 50., .5, 2, dip=True), [50.5, 52.])
        np.testing.assert_array_equal(original, z)
        for data in ([1., 2., 3.], [1., 2., 2., 2., 1.], [1., np.nan, 1.], [0., 1., 0.]):
            with self.assertRaises(ValueError):
                peaks.extrema(data, 1., .5, 1, dip=False)

    def test_magnitude_substitution(self):
        class Magnitude(ResonancePeaks):
            def extrema(self, response, *args, dip):
                return self.estimate(1/response if dip else response, *args)

        class Adverse(AcceptanceConfig):
            def get_resonance_peaks_class(self): return Magnitude

        story = next(s for s in read_stories() if s.id == 'taloneth_grid_resolution')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)
