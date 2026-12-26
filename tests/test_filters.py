"""Exercise both the spectrum scores and the filter processing path."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.filter_transfer import FilterTransfer, FilterTransferConfig, SpectrumPair


class FilterTests(unittest.TestCase):
    def test_orthogonal_and_level_only(self):
        service = get_injector(FilterTransferConfig()).inject(FilterTransfer)
        self.assertEqual(service.errors(SpectrumPair(1., 4., 2.)), (0., 100.))
        shape, level = service.errors(SpectrumPair(1., 1., 0.))
        self.assertEqual(shape, 100.)
        self.assertAlmostEqual(level, 100*np.sqrt(2))

    def test_invalid_observations(self):
        service = get_injector(FilterTransferConfig()).inject(FilterTransfer)
        for args in ((0., 1., 0.), (1., 1., 2.), (1., np.nan, 1.)):
            with self.assertRaises(ValueError):
                SpectrumPair(*args)
        with self.assertRaises(ValueError):
            service.apply(np.ones(2), np.ones(4))
        with self.assertRaises(ValueError):
            service.smooth(np.ones(7), 6)

    def test_ignore_smoothing_shift_delay_and_bias_scores(self):
        class Bypass(FilterTransfer):
            def smooth(self, taps, fft_size):
                return taps

        class Late(FilterTransfer):
            def apply(self, samples, taps):
                return np.roll(super().apply(samples, taps), 1)

        class WrongMagnitude(FilterTransfer):
            def errors(self, pair):
                shape, _ = super().errors(pair)
                return shape, shape

        story = next(s for s in read_stories() if s.id == 'taloneth_groove_transfer')
        for provider, metric in ((Bypass, 'tap_error'), (Late, 'fixed_error'),
                                 (WrongMagnitude, 'magnitude_error')):
            class Broken(AcceptanceConfig):
                def get_filter_transfer_class(self): return provider

            with self.subTest(provider=provider), self.assertRaisesRegex(AssertionError, 'expected '+metric):
                new_runner(Broken).run(story)

    def test_private_replay_requires_all_inputs(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        story = next(s for s in read_stories() if s.id == 'taloneth_pluck_transfer')
        with TemporaryDirectory() as folder, patch.dict('os.environ', SUBMEDIANT_REFERENCE_ROOT=folder):
            with self.assertRaisesRegex(AssertionError, 'REF14'):
                new_runner().run(story)

    def test_collapsed_native_unisons(self):
        from acceptance.reference import ReferenceSessions

        class FixedCourse(ReferenceSessions):
            def open(self):
                session = super().open()
                pluck = session.pluck
                session.pluck = lambda **kw: pluck(**{**kw, 'string': 2})
                return session

        class Broken(AcceptanceConfig):
            def get_reference_sessions_class(self): return FixedCourse

        story = next(s for s in read_stories() if s.id == 'taloneth_pluck_smoothing')
        with self.assertRaisesRegex(AssertionError, 'Collapsed native controls'):
            new_runner(Broken).run(story)
