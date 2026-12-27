"""Bound numerical domains and reject misplaced loads in the executable stories."""
import unittest

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.string_feedback import (CubicFeedback, DoubleWell, GrazingSupport,
                                         StringFeedbackConfig, SupportMode)


class StringFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(StringFeedbackConfig())

    def test_head_tension_and_resolution(self):
        def head(tension):
            return SupportMode.circular(.16, .3, tension, .004, 25.)
        self.assertAlmostEqual(head(400).frequency_hz, 2*head(100).frequency_hz)
        with self.assertRaises(ValueError):
            head(-1.)
        support = self.services.inject(GrazingSupport)
        with self.assertRaises(ValueError):
            support.ring(head(400), None, 180., 0., 0., .7, 100, 10)

    def test_invalid_feedback_boundaries(self):
        with self.assertRaises(ValueError):
            self.services.inject(DoubleWell).settle([0.], 0., 2., 1., 50., .3)
        with self.assertRaises(ValueError):
            self.services.inject(CubicFeedback).response([1.], 24000, 48000, 1., 1., .25, 3.)

    def test_stories_reject_adverse_bindings(self):
        class Grounded(GrazingSupport):
            def ring(self, donor, receiver, *args):
                return super().ring(donor, None, *args)

        class Fixed(CubicFeedback):
            def response(self, drive, center_hz, rate_hz, quality, gain, damping, smoothing):
                return super().response(drive, center_hz, rate_hz, quality, .5, damping, smoothing)

        class OpenLoop(DoubleWell):
            def settle(self, forces, gain, *args):
                return super().settle(forces, 0., *args)

        class Broken(AcceptanceConfig):
            def get_grazing_support_class(self): return Grounded
            def get_cubic_feedback_class(self): return Fixed
            def get_double_well_class(self): return OpenLoop

        stories = {s.id: s for s in read_stories()}
        for key in ('banjo_decay', 'sitar_graze', 'cubic_bank', 'well_switch'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
