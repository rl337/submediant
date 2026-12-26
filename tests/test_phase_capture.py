"""Adverse evidence tests for projected and direct jet measurements."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from pyiv import get_injector

from acceptance.captures import capture
from acceptance.config import AcceptanceConfig
from acceptance.phase_capture import PhaseCapture
from submediant.wind_acoustics import JetQuadrature


class PhaseCaptureTests(unittest.TestCase):
    def setUp(self):
        self.reader = get_injector(AcceptanceConfig()).inject(PhaseCapture)

    def test_early_velocity_controls(self):
        baseline = self.reader.forecast.turbulence.compare_prefixes()
        self.assertGreater(baseline["min_gain"], 0.)
        self.assertGreater(baseline["total_gain"], 2.19)
        for aim in (0, 100):
            with self.subTest(aim=aim):
                rows = self.reader.observations(aim)
                self.assertEqual(len(rows), 1765)
                self.assertEqual(min(r.take.margin for r in rows), 76)
                self.assertLess(max(r.paired_error for r in rows), 1e-10)
                self.assertGreater(min(r.rotated_error for r in rows), 1e-6)

    def test_mismatched_take_and_invalid_scans_stop_measurement(self):
        rows = capture("re18-re19")
        historical = rows[0]
        fresh = next(r for r in rows if r[:2] == [0, 1301])
        changed = deepcopy(historical)
        changed[3][0][0] += 1e-9
        late = deepcopy(fresh)
        late[7][0][1] = 289
        invalid = deepcopy(fresh)
        invalid[5][2][3] = float("-inf")
        for evidence, message in (([changed], "Historical jet mismatch"),
                                  ([historical, historical], "Unpaired jet attack"),
                                  ([fresh], "Incomplete jet attacks"),
                                  ([late], "Jet prefix reaches onset"),
                                  ([invalid], "Incomplete pressure")):
            with self.subTest(message=message), patch("acceptance.phase_capture.capture", return_value=evidence):
                with self.assertRaisesRegex(ValueError, message):
                    self.reader.observations(0)

    def test_wrong_phase_cannot_reach_forecasting(self):
        class Reversed(JetQuadrature):
            def resolve(self, *args):
                cosine, sine = super().resolve(*args)
                return cosine, -sine

        class Broken(AcceptanceConfig):
            def get_jet_quadrature_class(self): return Reversed

        with self.assertRaisesRegex(ValueError, "Quadrature mismatch"):
            get_injector(Broken()).inject(PhaseCapture).observations(0)

    def test_rotated_seed_must_change_the_observed_component(self):
        rows = capture("re18-re19")
        first, second = [r for r in rows if r[0] == 0 and r[1] in (1301, 1302) and r[2] == 18.25]
        # Make both independent fits agree while erasing the seed distinction.
        second[3:5] = first[3:5]
        with patch("acceptance.phase_capture.capture", return_value=rows):
            with self.assertRaisesRegex(ValueError, "Unresolved rotated excitation"):
                self.reader.observations(0)
