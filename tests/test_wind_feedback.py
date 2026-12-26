"""Check pressure and jet timing, amplitude conventions and adverse substitutions."""
from dataclasses import replace
from math import pi
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_feedback import FeedbackMeter, FeedbackMeterConfig, ModeWindow


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.meter = get_injector(FeedbackMeterConfig()).inject(FeedbackMeter)

    def compare(self, pressure, jet):
        return self.meter.compare(pressure, jet, 48000, 1310, floor_pa=1e-12, floor_m_s=1e-12)

    def windows(self, amplitude, phase=0.):
        wave = amplitude*np.cos(2*pi*1310*np.arange(288)/48000+phase)
        return [self.meter.project(x, 27+i*48, 48000, 1310)
                for i, x in enumerate(wave.reshape(6, 48))]

    def test_reject_missing_duplicate_and_misaligned_windows(self):
        p = self.windows(1.)
        for broken in (p[:-1], [p[0], *p[:-1]], [replace(w, start=w.start+1) for w in p],
                       [replace(w, rate_hz=44100) for w in p],
                       [replace(w, frequency_hz=1300) for w in p],
                       [*p[:-1], replace(p[-1], frames=49)]):
            with self.assertRaises(ValueError):
                self.compare(p, broken)
        with self.assertRaises(ValueError):
            self.compare(p[:-1], p[:-1])
        with self.assertRaises(ValueError):
            ModeWindow(0, 48, 48000, 1310, 1., 0., 0.)

    def test_phase_wrap_and_channel_floors(self):
        p = self.windows(2., -pi+.1)
        v = self.windows(.3, pi-.1)
        self.assertAlmostEqual(self.compare(p, v).pressure_lead_rad, .2)
        weak = self.windows(1e-14)
        for pair in ((weak, v), (p, weak)):
            self.assertIsNone(self.compare(*pair).pressure_lead_rad)
        self.assertIsNone(self.compare(weak, v).pressure_pa.growth)
        self.assertIsNone(self.compare(p, weak).jet_m_s.growth)
        self.assertEqual(self.compare(p[:3]+self.windows(0.)[3:], v).pressure_pa.growth, 0.)

    def test_reversed_lead_and_changed_pressure_fail(self):
        class Reversed(FeedbackMeter):
            def compare(self, *args, **kwargs):
                r = super().compare(*args, **kwargs)
                return replace(r, pressure_lead_rad=-r.pressure_lead_rad) if r.pressure_lead_rad else r

        class Biased(FeedbackMeter):
            def compare(self, *args, **kwargs):
                r = super().compare(*args, **kwargs)
                return replace(r, pressure_pa=replace(r.pressure_pa, phasor=r.pressure_pa.phasor*2))

        story = next(s for s in read_stories() if s.id == 'taloneth_bore_contribution')
        for provider, metric in ((Reversed, 'lag_error_rad'), (Biased, 'tone_error')):
            class Broken(AcceptanceConfig):
                def get_feedback_meter_class(self): return provider

            with self.subTest(provider=provider), self.assertRaisesRegex(AssertionError, 'expected '+metric):
                new_runner(Broken).run(story)
