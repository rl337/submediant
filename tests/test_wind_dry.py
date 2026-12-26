"""Analytical trends, seed balance and substitutions for dry attack timing."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wind_acoustics import WindAcousticsConfig
from submediant.wind_dry import DryTiming


class DryTimingTests(unittest.TestCase):
    def setUp(self):
        self.model = get_injector(WindAcousticsConfig()).inject(DryTiming)

    def test_signed_pair_medians_and_affine_support(self):
        ramps = (2., 4., 8.)
        # Median pressure is 10 + 2*r, median lag is -1, but median
        # sound is 10 + 2*r because the first output is delayed.
        pressure = 2*np.array(ramps)[:, None, None] + np.array([9., 10., 11.])[None, :, None]
        output = pressure+np.array([9., -1., -1.])[None, :, None]
        for r in (2., 6., 8.):
            estimate = self.model.predict(ramps, pressure, output, r)
            np.testing.assert_allclose(estimate.pressure, [10 + 2*r])
            np.testing.assert_allclose(estimate.lag, [-1])
            np.testing.assert_allclose(estimate.affine, [9 + 2*r])
            np.testing.assert_allclose(estimate.previous, [9 + 2*r])
            np.testing.assert_allclose(estimate.matched, [10 + 2*r])
        for bad in ((ramps, output, 9.), ((2, 2, 8), output, 4.),
                    (ramps, output[:, :2], 6.), (ramps, output*np.nan, 6.)):
            with self.assertRaises(ValueError):
                self.model.predict(bad[0], pressure, bad[1], bad[2])

    def test_extra_ramps_do_not_outvote_the_other_seed(self):
        # First seed corrects by (+2,-3), second by (-4,+1).
        observed = [(12, 7), (11, 5), (20, 9), (6, 11)]
        expected = np.full((4, 2), 10.)
        result = self.model.offset([3, 3, 3, 5], observed, expected)
        np.testing.assert_allclose(result, [-1., -1.])
        with self.assertRaises(ValueError):
            self.model.offset([3], observed, expected)

    def test_control_error_without_candidate_change_is_detected(self):
        class Faulty(DryTiming):
            def predict(self, ramps_ms, pressure, output, ramp_ms):
                row = super().predict(ramps_ms, pressure, output, ramp_ms)
                if ramp_ms == 11:
                    return replace(row, previous=row.previous+[.01, 0., 0.])
                return row

        class Control(AcceptanceConfig):
            def get_dry_timing_class(self): return Faulty

        story = next(s for s in read_stories() if s.id == "taloneth_dry_attack")
        with self.assertRaisesRegex(AssertionError, "controls_sha256"):
            new_runner(Control).run(story)

    def test_one_bad_duration_and_ignored_offset_are_detected(self):
        class Faulty(DryTiming):
            def predict(self, ramps_ms, pressure, output, ramp_ms):
                row = super().predict(ramps_ms, pressure, output, ramp_ms)
                # Affect one secondary threshold without changing the primary median.
                if ramp_ms in (11, 14):
                    return replace(row, lag=row.lag+[1., 0., 0.])
                return row

            def offset(self, seeds, observed, predicted):
                return np.zeros(3)

        class Control(AcceptanceConfig):
            def get_dry_timing_class(self): return Faulty

        stories = {s.id: s for s in read_stories()}
        for name in ("taloneth_dry_attack", "taloneth_dry_replication", "taloneth_seed_balance"):
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, "errors_sha256"):
                new_runner(Control).run(stories[name])
