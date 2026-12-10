"""Verify nonlinear felt contact and causal modal force response."""
from dataclasses import replace
import math
import unittest

import numpy as np

from submediant.component_model import RATE
from submediant.piano_hammer import HammerRegister, PianoHammer, forced_mode


class PianoHammerTests(unittest.TestCase):
    def test_contact_changes_with_tension_velocity_and_una_corda(self):
        hammer = PianoHammer(tension_n=800.)
        force = hammer.force(220., .85, False)
        self.assertEqual(force[0] < force.max(), True)
        self.assertAlmostEqual(force.sum(), 1.)
        self.assertLessEqual(len(force), RATE//70+1)
        self.assertTrue(np.all(force >= 0))
        for variant in (hammer.force(220., .3, False), hammer.force(220., .85, True),
                        PianoHammer(tension_n=550.).force(220., .85, False)):
            self.assertFalse(np.array_equal(force, variant))

    def test_string_reflection_cannot_change_contact_before_arrival(self):
        hammer = PianoHammer()
        fundamental, strike = 440., .13
        outgoing = hammer.contact_force_newtons(fundamental,.76,False)
        reflected = hammer.contact_force_newtons(fundamental,.76,False,reflected_strike=strike)
        prefix = int(RATE*strike/fundamental)
        np.testing.assert_array_equal(outgoing[:prefix],reflected[:prefix])
        self.assertTrue(np.isfinite(reflected).all())
        self.assertFalse(np.array_equal(outgoing,reflected))

    def test_register_hypothesis_changes_contact_without_a_gain_change(self):
        reference=PianoHammer()
        fitted=replace(reference,registers=(HammerRegister(48,.6,.5),HammerRegister(72,1.2,1.5)))
        mass,stiffness=reference.effective_parameters(262.)
        after=fitted.effective_parameters(262.,60)
        self.assertAlmostEqual(after[0],.9*mass)
        self.assertAlmostEqual(after[1],stiffness)
        self.assertEqual(fitted.impact_gain,reference.impact_gain)
        self.assertFalse(np.array_equal(
            reference.contact_force_newtons(262.,.6,False),
            fitted.contact_force_newtons(262.,.6,False,pitch=60)))

    def test_causal_mode_response_matches_direct_convolution(self):
        force = PianoHammer().force(220., .6, False)
        age = np.arange(2500)/RATE
        hz,decay = 220., 8.
        impulse = np.sin(2*math.pi*hz*age) * np.exp(-decay*age)
        expected = np.convolve(force,impulse)[:len(age)]
        np.testing.assert_allclose(forced_mode(force,hz,decay,age),expected,atol=8e-14)
