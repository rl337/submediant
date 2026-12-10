"""Verify piano scale tuning and passive bridge loss."""
import math
import unittest

import numpy as np

from submediant.piano_panel_radiation import PianoRadiationProfile
from submediant.piano_string_scale import PianoStringScale, PianoWire, bridge_decay


class PianoStringScaleTests(unittest.TestCase):
    def test_length_tension_and_core_recover_declared_tuning(self):
        scale=PianoStringScale((PianoWire(21,1.53,730.,.00116),
                                PianoWire(69,.40,780.,.00096),
                                PianoWire(108,.052,680.,.00068)),False)
        stiffness=[]
        for pitch in (21,69,108):
            hz=440*2**((pitch-69)/12)
            length,tension,b,density=scale.properties(pitch,hz)
            self.assertAlmostEqual(math.sqrt(tension/density*(1+b))/(2*length),hz)
            stiffness.append(b)
        self.assertLess(stiffness[0],stiffness[1])
        self.assertLess(stiffness[1],stiffness[2])

    def test_unison_inventory_and_una_corda(self):
        scale = PianoStringScale((PianoWire(21,1.53,730.,.00116),
                                  PianoWire(108,.052,680.,.00068)),False,True)
        self.assertEqual([scale.count(p) for p in (33,45,69)],[1,2,3])
        self.assertEqual([scale.count(p,True) for p in (33,45,69)],[1,1,2])

    def test_bridge_loses_energy_only_into_real_mobility(self):
        np.testing.assert_allclose(bridge_decay(440,2.,np.array([0j,.01j])),0.,atol=1e-12)
        real=bridge_decay(440,2.,np.array([.01+.01j]))
        self.assertGreater(real[0],0.)
        radiation=PianoRadiationProfile(.4,.31,.93,1.10,1.64,.158,-.043)
        self.assertTrue(np.all(radiation.local_mobility(np.array([100.,440.,2600.])).real>0))
