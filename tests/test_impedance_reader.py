"""Explicit column formats and phase-sensitive acceptance substitutions."""
import unittest

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_acoustics import BoreSolver, ImpedanceReader, WindAcousticsConfig


class ImpedanceReaderTests(unittest.TestCase):
    def test_units_grid_and_ambiguity(self):
        reader = get_injector(WindAcousticsConfig()).inject(ImpedanceReader)
        for columns, text in [('real-imag', '100 0 -2'), ('magnitude-deg', '100 2 -90'),
                              ('magnitude-rad', '100 2 -1.5707963267948966')]:
            (hz, z), = reader.read(text, columns)
            self.assertEqual(hz, 100.)
            self.assertAlmostEqual(z, -2j)
        for text in ('', '4 1 1\n4 2 1', '3 1 1\n2 1 1', '0 1 2', '1 nan 2', '1 -1 2', '1 2'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                reader.read(text, 'magnitude-deg')
        with self.assertRaises(ValueError):
            reader.read('100 1 1', None)

    def test_adverse_phase_preserves_all_peak_magnitudes(self):
        class Reversed(BoreSolver):
            def impedance(self, *args):
                return super().impedance(*args).conjugate()

        class Conjugated(AcceptanceConfig):
            def get_bore_solver_class(self): return Reversed

        class Guessed(ImpedanceReader):
            def read(self, text, columns):
                return super().read(text, columns or 'real-imag')

        class Implicit(AcceptanceConfig):
            def get_impedance_reader_class(self): return Guessed

        stories = {s.id: s for s in read_stories()}
        for config, story, failure in [(Conjugated, 'fingered_bore', 'nodal_l2'),
                                       (Conjugated, 'tube_dimensions', 'complex_error'),
                                       (Implicit, 'tube_dimensions', 'ambiguous_rejected')]:
            with self.subTest(story=story), self.assertRaisesRegex(AssertionError, failure):
                new_runner(config).run(stories['taloneth_'+story])
