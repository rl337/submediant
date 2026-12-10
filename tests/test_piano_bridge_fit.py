"""Check that the fitting transfer agrees with the bridge radiation probe."""
import unittest

import numpy as np

from scripts.piano_bridge_fit import BASE, RadiationFit
from scripts.piano_bridge_radiation import transfers
from submediant.piano_physical_observation import PianoPanelObservation


class PianoBridgeFitTests(unittest.TestCase):
    def test_nominal_transfer_matches_fixed_force_probe(self):
        frequencies=np.array([0.,220.,1200.,2400.,3650.])
        expected=transfers(PianoPanelObservation(),frequencies,11000.)['nominal']['radiation']['normal']
        result=RadiationFit(frequencies,11000.).power(BASE)
        np.testing.assert_allclose(result, abs(expected)**2, rtol=1e-11,atol=1e-16)

    def test_repeat_view_after_normal_incidence(self):
        model=RadiationFit(np.array([220.,1200.,3650.]),11000.)
        offset=BASE.copy()
        offset[-2:]=(.33,.14)
        first=model.power(offset)
        normal=model.power(BASE)
        np.testing.assert_array_equal(model.power(offset),first)
        self.assertFalse(np.allclose(first,normal))
