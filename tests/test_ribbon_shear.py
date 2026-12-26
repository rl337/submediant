"""Detect a missing speed gradient or shear coupling even with conserved reaction."""
from dataclasses import replace
import unittest

import numpy as np

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.ribbon_shear import RibbonShear, RibbonSprings


class Uniform(RibbonShear):
    def travel(self, springs, load, speeds, frames, rate):
        return super().travel(springs, load, np.full_like(speeds, speeds.mean()), frames, rate)


class Independent(RibbonShear):
    def travel(self, springs, *args):
        return super().travel(replace(springs, shear_length_m=0.), *args)


class RibbonShearTests(unittest.TestCase):
    def test_adverse_substitutions(self):
        stage = next(s for s in read_stories() if s.id == "taloneth_edge_release")
        for solver in (Uniform, Independent):
            class Broken(AcceptanceConfig):
                def get_ribbon_shear_class(self): return solver

            with self.subTest(solver=solver), self.assertRaisesRegex(
                    AssertionError, "expected (ordered|edge_offsets|rms_nanonewtons)"):
                new_runner(Broken).run(stage)

    def test_undriven_band_remains_loaded_without_slip(self):
        bed = RibbonSprings(.01, 1000., .0005, .8)
        motion = RibbonShear().travel(bed, .3, np.zeros(1), 4, 24000)
        np.testing.assert_array_equal(motion.first_slip, [0])
        np.testing.assert_array_equal(motion.normal_n, [.3])
        np.testing.assert_array_equal(motion.force_n, np.zeros((4, 1)))
        with self.assertRaises(ValueError):
            RibbonShear().travel(bed, .3, np.array([np.nan]), 4, 24000)
