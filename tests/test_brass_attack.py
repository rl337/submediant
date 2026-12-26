"""Detect stale, bypassed and wrongly signed brass or pressure providers."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.brass_attack import BrassMeter, BrassVoices, BoreTransport
from submediant.pressure_analysis import CurvatureSeparator


class BrassTests(unittest.TestCase):
    def test_onset_clock_and_register(self):
        meter = get_injector(AcceptanceConfig()).inject(BrassMeter)
        pitch = 440*2**(-9/12)
        for n, label in enumerate(('intended', 'octave', 'twelfth'), 1):
            y = np.sin(2*np.pi*n*pitch*np.arange(24000)/48000)
            y[:1200] = 0
            reading = meter.attack(y, 48000, pitch, 2000)
            self.assertEqual(reading.onset_ms, 25)
            self.assertEqual(reading.registers, ('quiet',)+(label,)*19)
            self.assertLess(reading.high_fraction, 1e-7)
        with self.assertRaises(ValueError):
            meter.attack(np.zeros_like(y), 48000, pitch, 2000)

    def test_reject_crossed_characteristics(self):
        solver = get_injector(AcceptanceConfig()).inject(BoreTransport)
        with self.assertRaisesRegex(ValueError, 'shock'):
            solver.transmit([0, 1000, 0], 48000, 2, speed_ms=343, density=1.2, beta=1.2)

    def test_causal_prefix(self):
        separator = get_injector(AcceptanceConfig()).inject(CurvatureSeparator)
        p = np.arange(24).reshape(12, 2)**2
        q = np.arange(11)
        full = separator.separate(p, q, 1)
        first = separator.separate(p[:6], q[:5], 1)
        np.testing.assert_array_equal(first.incoming_pa, full.incoming_pa[:5])
        with self.assertRaises(ValueError):
            separator.separate(p, q, 1, courant=0)

    def test_bypasses_fail_stages(self):
        class Fixed(BrassVoices):
            def lip(self, pressure_pa, *args):
                return super().lip(3000., *args)

            def hybrid(self, drive, *args):
                return super().hybrid(.5, *args)

        class Linear(BoreTransport):
            def transmit(self, pressure_pa, *args, **kwargs):
                return pressure_pa

        class Midpoint(CurvatureSeparator):
            def separate(self, *args):
                return self.projection.separate(*args)

        class Broken(AcceptanceConfig):
            def get_brass_voices_class(self): return Fixed
            def get_bore_transport_class(self): return Linear
            def get_curvature_separator_class(self): return Midpoint

        stories = {s.id: s for s in read_stories()}
        for name in ('lip_start', 'hybrid_start', 'crest_travel', 'pulse_curvature', 'return_phase'):
            with self.subTest(name=name):
                story = stories['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
