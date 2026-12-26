"""Exercise contact history validation and adverse voice and pressure controls."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.contact_history import Attachment, ContactHistoryConfig, DelayFactory, DrivenResponse
from submediant.wind_feedback import WaveSeparator


class HistoryTests(unittest.TestCase):
    def test_direction_and_finite_force(self):
        attachment = Attachment('neck', 'body', 'maple', (0., 1.), 48000)
        for edit in (dict(receiver='neck'), dict(material=' '), dict(force_n=(np.nan,)),
                     dict(force_n=[]), dict(rate_hz=0)):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                replace(attachment, **edit)

    def test_fresh_and_fractional_line(self):
        factory = get_injector(ContactHistoryConfig()).inject(DelayFactory)
        left, right = (factory.create(4, 2.5, .5) for _ in range(2))
        self.assertEqual([left.tick(i) for i in (1, 0, 0, 0)], [0, 0, .5, .5])
        self.assertEqual([right.tick(0) for _ in range(6)], [0]*6)
        with self.assertRaises(ValueError):
            right.bend(5, 3)

    def test_reject_missing_face_or_impossible_impedance(self):
        meter = get_injector(AcceptanceConfig()).inject(WaveSeparator)
        for n, z in [(3, 1.), (4, 0.), (4, np.inf)]:
            with self.assertRaises(ValueError):
                meter.separate(np.ones((n, 2)), np.ones(3), z)

    def test_blind_providers_are_detected(self):
        class SkipBend(DelayFactory):
            def create(self, *args):
                line = super().create(*args)
                line.bend = lambda target, ticks: line.assign(target)
                return line

        class Reversed(WaveSeparator):
            def separate(self, pressure, flow, impedance):
                return super().separate(pressure, -flow, impedance)

        class Silent(DrivenResponse):
            def transition(self, drive, before, *args):
                return np.zeros_like(before)

        class Broken(AcceptanceConfig):
            def get_delay_factory_class(self): return SkipBend
            def get_wave_separator_class(self): return Reversed
            def get_driven_response_class(self): return Silent

        stories = {s.id: s for s in read_stories()}
        for name in ('muted_loop', 'bore_direction', 'wear_transition'):
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(Broken).run(stories['taloneth_'+name])
