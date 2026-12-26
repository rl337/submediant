"""Negative controls for the timing boundary and signed jet measurements."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from pyiv import get_injector

from acceptance import captures
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_acoustics import WindAcousticsConfig
from submediant.wind_turbulence import JetSignature


class TurbulenceTests(unittest.TestCase):
    def test_window_units_and_physical_limits(self):
        model = get_injector(WindAcousticsConfig()).inject(JetSignature)
        # Velocities (-3, 1), (0, 0), (2, 2) in m/s.
        moments = np.array([[[-2, 10], [0, 0], [4, 8]]])
        np.testing.assert_allclose(model.features(moments, 2), [[[-1, np.sqrt(5)], [0, 0], [2, 2]]])
        for values, width in ((moments, 0), ([[0, -1]], 2), ([[2, 1]], 2),
                              ([[1, np.nan]], 2), ([1, 2], 2), ([], 2)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                model.features(values, width)

    def test_capture_integrity_before_decoding(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(captures, "DIRECTORY", Path(directory)):
            (Path(directory)/"xa23-pajupilli.json").write_bytes(b"[]")
            with self.assertRaisesRegex(ValueError, "Changed wind capture"):
                captures.capture("xa23")

    def test_unsigned_velocity_fails_despite_matching_power(self):
        class Unsigned(JetSignature):
            def features(self, moments, window_frames):
                return abs(super().features(moments, window_frames))

        class Control(AcceptanceConfig):
            def get_jet_signature_class(self): return Unsigned

        story = next(s for s in read_stories() if s.id == "taloneth_jet_prefix")
        with self.assertRaisesRegex(AssertionError, "max_error"):
            new_runner(Control).run(story)

    def test_prefix_cannot_touch_a_later_bracket(self):
        def early_pressure(name):
            rows = captures.capture(name)
            if name == "xa20":
                rows[0][6][0][1] = 289  # Left end of the bracket is frame 288.
            return rows

        story = next(s for s in read_stories() if s.id == "taloneth_jet_prefix")
        with patch("acceptance.turbulence.capture", early_pressure):
            with self.assertRaisesRegex(AssertionError, "reaches an onset bracket"):
                new_runner().run(story)
