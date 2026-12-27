import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.holesweeps import brackets, reference
from submediant.luthier_acoustic_models import AcousticModelConfig
from submediant.wind_valve import ResonancePeaks


class HoleSweepTests(unittest.TestCase):
    def setUp(self):
        self.peaks = get_injector(AcousticModelConfig()).inject(ResonancePeaks)

    def test_known_quartic(self):
        offset = np.arange(-3, 4)-.37
        profile = np.sqrt(.1+offset**2+.25*offset**4)
        for dip in (True, False):
            signal = (2-3j)*(profile if dip else 1/profile)
            original = signal.copy()
            measured = self.peaks.quartic(signal, 100., .25, 1, dip=dip)
            np.testing.assert_allclose(measured, [100+.25*3.37], rtol=0, atol=1e-10)
            np.testing.assert_array_equal(signal, original)

    def test_missing_neighbors_or_ambiguous_peak(self):
        for values in ([1, 3, 2, 1, 1], [1, 2, 3, 3, 1], [1, 0, 2, 1, 1],
                       [1, 2, 3, 1, np.nan], [1, 8, 9, 8, 1]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.peaks.quartic(values, 100., .25, 1, dip=False)

    def test_misaligned_reference(self):
        response, local = reference(30)
        local[1, 0] *= 1j
        with self.assertRaisesRegex(ValueError, 'Unaligned'):
            brackets(response, local)

    def test_bin_substitution(self):
        class Binned(ResonancePeaks):
            def quartic(self, response, start_hz, spacing_hz, count, *, dip):
                m = abs(response)
                peaks = 1+np.flatnonzero((m[1:-1] > m[:-2]) & (m[1:-1] > m[2:]))
                return start_hz+spacing_hz*peaks[:count]

        class Adverse(AcceptanceConfig):
            def get_resonance_peaks_class(self): return Binned

        story = next(s for s in read_stories() if s.id == 'taloneth_exterior_grid')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)
