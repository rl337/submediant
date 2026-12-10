"""Check the force and radiation observations independently of audio gain."""
import unittest

import numpy as np

from submediant.component_model import RATE
from submediant.piano_hammer import PianoHammer, forced_mode
from submediant.piano_physical_observation import PianoPanelObservation, string_bridge_force


class PianoPhysicalObservationTests(unittest.TestCase):
    def test_unnormalized_force_preserves_the_contact_impulse(self):
        hammer = PianoHammer()
        soft, hard = (hammer.contact_force_newtons(440., velocity, False) for velocity in (.2, .9))
        self.assertGreater(hard.sum()/RATE, soft.sum()/RATE)
        np.testing.assert_array_equal(hard/hard.sum(), hammer.force(440., .9, False))

    def test_flexible_single_mode_has_expected_bridge_force(self):
        hammer = PianoHammer()
        force = np.r_[0.,10.,0.]
        hz, frames, strike, t60 = 220., 600, .125, 2.
        result = string_bridge_force(hammer,force,hz,0.,strike,t60,0.,frames,1)
        age = np.arange(frames)/RATE
        decay = np.log(1000)/t60
        expected = -4*hz*np.sin(np.pi*strike)*forced_mode(force/RATE,hz,decay,age)
        np.testing.assert_allclose(result,expected,atol=1e-14)

    def test_bending_shear_changes_endpoint_force_without_changing_tuning(self):
        hammer = PianoHammer()
        force = np.r_[0.,10.,0.]
        stiffness = .012
        args = (hammer,force,220.,stiffness,.125,2.,0.,600,1)
        tension = string_bridge_force(*args)
        combined = string_bridge_force(*args,bending_shear=True)
        np.testing.assert_allclose(combined,(1+stiffness)*tension,atol=1e-14)
        flexible = args[:3]+(0.,)+args[4:]
        np.testing.assert_array_equal(string_bridge_force(*flexible),
                                      string_bridge_force(*flexible,bending_shear=True))

    def test_panel_observations_are_linear_and_causal(self):
        panel = PianoPanelObservation()
        force = np.zeros(1200)
        force[20] = 10.
        response = panel.observe(force)
        for single, double in zip(response,panel.observe(2*force)):
            np.testing.assert_allclose(double,2*single,atol=1e-14)
            np.testing.assert_allclose(single[:20],0.,atol=1e-14)
            self.assertGreater(np.max(abs(single)), 0.)
