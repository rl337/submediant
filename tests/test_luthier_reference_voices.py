"""Reference playback is independent of the acquisition workflow."""
import unittest
import numpy as np
from pyiv import get_injector

from submediant.component_model import RATE
from submediant.luthier_reference_config import ReferenceVoiceConfig
from submediant.luthier_reference_voices import GrooveProbe, ReferenceVoices


class ReferenceVoiceTests(unittest.TestCase):
    def test_dry_voice_support_and_course(self):
        voices = get_injector(ReferenceVoiceConfig()).inject(ReferenceVoices)
        low = voices.pluck(52, .6, 1)
        other = voices.pluck(52, .6, 2)
        self.assertFalse(np.array_equal(low, other))
        np.testing.assert_array_equal(low, voices.pluck(52, .6, 1))
        for signal in (low, voices.stroke(50, .82, 3), voices.strike(60, .6)):
            self.assertEqual(signal.shape, (RATE,))
            self.assertTrue(np.isfinite(signal).all())
            self.assertGreater(np.linalg.norm(signal), 0.)
        with self.assertRaises(ValueError):
            voices.pluck(52, .6, 7)

    def test_surface_injection_and_isolation(self):
        class Muted(GrooveProbe):
            def render(self, rpm, seed):
                return np.zeros(RATE)

        class Control(ReferenceVoiceConfig):
            def get_groove_probe_class(self): return Muted

        actual = get_injector(ReferenceVoiceConfig()).inject(ReferenceVoices)
        control = get_injector(Control()).inject(ReferenceVoices)
        first = actual.surface(45)
        self.assertGreater(np.linalg.norm(first), 0.)
        self.assertFalse(np.array_equal(first, actual.surface(45, seed=3)))
        np.testing.assert_array_equal(control.surface(45), np.zeros(RATE))
        np.testing.assert_array_equal(first, actual.surface(45))
