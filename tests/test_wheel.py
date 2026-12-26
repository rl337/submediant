"""Tonewheel routing, release and provider substitution checks."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.tonewheel import TonewheelBank, TonewheelConfig, WheelContact, WheelLayout


class WheelTests(unittest.TestCase):
    def test_silent_gap_preserves_rotation(self):
        bank = get_injector(TonewheelConfig()).inject(TonewheelBank)
        layout = WheelLayout(0, tuple(range(1, 13)), tuple(reversed(range(12))))
        self.assertEqual(bank.route(layout, -36), (0, 11))
        self.assertEqual(bank.route(layout, 47), (11, 0))
        contacts = (WheelContact(0, 0, 1, 1.), WheelContact(12, 4, 5, 1.))
        signal = bank.mix(layout, contacts, 6, 32, leakage=.5)
        np.testing.assert_allclose(signal[4], [np.exp(1j*np.pi/4), -.5], atol=1e-14)
        np.testing.assert_array_equal(signal[[1, 2, 3, 5]], 0)
        np.testing.assert_array_equal(signal, bank.mix(layout, contacts, 6, 32, leakage=.5))

    def test_invalid_layout_contact_and_rate(self):
        with self.assertRaises(ValueError):
            WheelLayout(1, (100.,)*12, (0,)*12)
        with self.assertRaises(ValueError):
            WheelContact(1, 3, 3, .5)
        bank = get_injector(TonewheelConfig()).inject(TonewheelBank)
        with self.assertRaises(ValueError):
            bank.rotate(12000., 8, 24000)

    def test_substituted_bank_changes_routing_and_drive(self):
        class Faulty(TonewheelBank):
            def route(self, layout, request):
                slot, _ = super().route(layout, request)
                return slot, layout.low + (slot-layout.low+1) % len(layout.frequencies_hz)

            def rotate(self, frequency_hz, frames, rate_hz, **kwargs):
                return super().rotate(frequency_hz, frames, rate_hz, ripple_hz=5., amplitude_rad=.015)

        class Control(AcceptanceConfig):
            def get_tonewheel_bank_class(self): return Faulty

        stories = {s.id: s for s in read_stories()}
        for name, metric in (("contacts", "routes"), ("ripple", "absolute_correlation")):
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, "expected "+metric):
                new_runner(Control).run(stories["taloneth_tonewheel_"+name])

    def test_late_release_fails_even_when_all_overlap_samples_match(self):
        class Late(TonewheelBank):
            def mix(self, layout, contacts, frames, rate_hz, *, leakage):
                first, second = contacts
                late = WheelContact(second.request, second.start, second.stop+1, second.gain)
                return super().mix(layout, (first, late), frames, rate_hz, leakage=leakage)

        class Control(AcceptanceConfig):
            def get_tonewheel_bank_class(self): return Late

        story = next(s for s in read_stories() if s.id == "taloneth_tonewheel_contacts")
        with self.assertRaisesRegex(AssertionError, "expected signal_error"):
            new_runner(Control).run(story)
