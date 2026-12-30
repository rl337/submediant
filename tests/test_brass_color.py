import unittest

import numpy as np
from pyiv import get_injector

from acceptance.brasscolor import probe, spectrum
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.brass_color import BrassColorConfig, BellShelf, BrassCutoff, DiodeLowpass


class BrassColorTests(unittest.TestCase):
    def test_spectrum_and_bell(self):
        x = probe()
        bins, fraction = spectrum(x)
        self.assertAlmostEqual(-bins[19].imag, .55/2)
        self.assertAlmostEqual(fraction, .23**2/(.23**2+.55**2))
        bell = get_injector(BrassColorConfig()).inject(BellShelf)
        np.testing.assert_array_equal(bell.radiate(x, 0), x)
        np.testing.assert_allclose(bell.radiate([1, 0], 1), [.55+.84*.85, -.16*.84*.85])
        for invalid in (x[:10], np.zeros_like(x), x*np.nan):
            with self.assertRaises(ValueError):
                spectrum(invalid)

    def test_no_shared_state(self):
        low = get_injector(BrassColorConfig()).inject(DiodeLowpass)
        x = probe()
        first = low.filter(x, 48000, 3800, 1.4, .8)
        np.testing.assert_array_equal(low.filter(-x, 48000, 3800, 1.4, .8), -first)
        np.testing.assert_array_equal(x, probe())
        for invalid in ([], [np.inf], [[1.]]):
            with self.assertRaises(ValueError):
                low.filter(invalid, 48000, 3800, 1.4, .8)
        for settings in ((48000, 25000, 1., 0.), (48000, 100, 0., 0.), (48000, 100, 1., 2.)):
            with self.assertRaises(ValueError):
                low.filter(x, *settings)

    def test_fixed_drive(self):
        class Fixed(DiodeLowpass):
            def filter(self, samples, rate_hz, cutoff_hz, q, drive):
                return super().filter(samples, rate_hz, cutoff_hz, q, .2)

        class Adverse(AcceptanceConfig):
            def get_diode_lowpass_class(self): return Fixed

        story = next(s for s in read_stories() if s.id == 'taloneth_brass_color')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)

    def test_partial_blocks_and_ignored_cutoff(self):
        class Frozen(DiodeLowpass):
            def modulated(self, samples, rate_hz, cutoffs_hz, *args, **kwargs):
                return super().modulated(samples, rate_hz, np.full(len(cutoffs_hz), 3800.),
                                         *args, **kwargs)

        class FrozenConfig(AcceptanceConfig):
            def get_diode_lowpass_class(self): return Frozen

        low = get_injector(BrassColorConfig()).inject(DiodeLowpass)
        signal = probe()[:101]
        expected = low.filter(signal, 48000, 3800., 1.4, .2)
        actual = low.modulated(signal, 48000, [3800.]*3, 48, 1.4, .2)
        np.testing.assert_array_equal(expected, actual)
        for schedule, frames in (([3800.]*2, 48), ([3800.], 0), ([np.nan], 101),
                                 ([22., 3800., 24000.], 48)):
            with self.assertRaises(ValueError):
                low.modulated(signal, 48000, schedule, frames, 1.4, .2)
        story = next(s for s in read_stories() if s.id == 'taloneth_move_cutoff')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(FrozenConfig).run(story)

    def test_predicted_cutoff(self):
        cutoff = get_injector(BrassColorConfig()).inject(BrassCutoff)
        exact = cutoff.held(60, .8, 48000, 9001, 1)
        np.testing.assert_array_equal(exact[::48], cutoff.held(60, .8, 48000, 9001, 48))
        self.assertGreater(np.max(exact), max(exact[0], exact[-1]))
        for args in ((-1, .1, 48000, 100, 48), (60, np.nan, 48000, 100, 48),
                     (60, .8, 48000, 0, 48), (60, .8, 48000, 100, 0)):
            with self.assertRaises(ValueError):
                cutoff.held(*args)
        with self.assertRaises(ValueError):
            BrassCutoff(depth=np.inf)

        class FrozenConfig(AcceptanceConfig):
            def get_brass_cutoff(self): return BrassCutoff(depth=0.)

        story = next(s for s in read_stories() if s.id == 'taloneth_predict_cutoff')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(FrozenConfig).run(story)
