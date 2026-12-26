"""Mass-weighted modal matching with reordered, reversed and rotated shapes."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_panel import ModalAlignment


class ModalAlignmentTests(unittest.TestCase):
    def test_rescaling_and_distinct_spans(self):
        matcher = get_injector(FamilyCandidateConfig()).inject(ModalAlignment)
        metric = np.diag([1., 4., 9.])
        basis = np.eye(3)[:, :2]
        permuted = basis[:, ::-1]*[-.2, 3.]
        order, result = matcher.match(basis, permuted, metric)
        np.testing.assert_array_equal(order, [1, 0])
        np.testing.assert_allclose(result, basis*[3., .2])
        changed = basis.copy()
        changed[2, 0] = 1./3
        self.assertAlmostEqual(matcher.span_angle(basis, changed, metric), np.pi/4)
        with self.assertRaises(ValueError):
            matcher.match(basis, basis*0, metric)

    def test_sorting_without_tracking_misses_crossings(self):
        class Unmatched(ModalAlignment):
            def match(self, previous, current, mass):
                return np.arange(current.shape[1]), current

        class Broken(AcceptanceConfig):
            def get_modal_alignment_class(self): return Unmatched

        story = next(s for s in read_stories() if s.id == 'taloneth_rib_crossings')
        with self.assertRaisesRegex(AssertionError, 'wrong'):
            new_runner(Broken).run(story)
