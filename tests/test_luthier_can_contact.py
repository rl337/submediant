"""Controlled can-contact arms preserve other vessels and bounded replay."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_vessels import VesselStudyConfig, VesselStudyRenderer, vessel_catalog
from submediant.luthier_can_contact import CanContactOptions, CanContactConfig, shell_candidate, shell_candidates
from submediant.luthier_can_contact import CanStructuralVariation


class CanContactTests(unittest.TestCase):
    def renderer(self, enabled):
        class Selected(CanContactConfig):
            def get_contact_options(self):return CanContactOptions(enabled=enabled)
        return get_injector(Selected()).inject(VesselStudyRenderer)

    def test_disabled_and_glass_paths_preserve_the_original_response(self):
        original=get_injector(VesselStudyConfig()).inject(VesselStudyRenderer)
        pulse=np.sin(np.linspace(0,np.pi,16));pulse/=pulse.sum()
        for body in (vessel_catalog()[0],vessel_catalog()[3]):
            np.testing.assert_array_equal(self.renderer(False).contact_response(body,pulse,337),
                                          original.response(body.structure,pulse))
        glass=vessel_catalog()[0]
        np.testing.assert_array_equal(self.renderer(True).contact_response(glass,pulse,337),
                                      original.response(glass.structure,pulse))

    def test_seeded_force_parts_sum_to_output_with_finite_tail(self):
        body=vessel_catalog()[3];pulse=np.ones(16)/16
        renderer=self.renderer(True)
        force,burst=renderer.contact_parts(body,pulse,337)
        np.testing.assert_array_equal(renderer.contact_response(body,pulse,337),force+burst)
        np.testing.assert_array_equal(burst,renderer.contact_parts(body,pulse,337)[1])
        self.assertFalse(np.array_equal(burst,renderer.contact_parts(body,pulse,338)[1]))
        self.assertLess(np.max(abs((force+burst)[-200:])),1e-5)
        with self.assertRaises(ValueError):renderer.contact_parts(body,np.ones(1000),337)

    def test_candidate_changes_only_aluminum_structure_and_keeps_modal_budget(self):
        body=vessel_catalog()[3]
        candidate=shell_candidate(body,shell_candidates()[body.id])
        self.assertEqual(candidate.cavity,body.cavity)
        self.assertEqual(candidate.pan,body.pan)
        self.assertEqual(len(candidate.structure),8)
        self.assertNotEqual(candidate.structure,body.structure)
        with self.assertRaises(ValueError):shell_candidate(vessel_catalog()[0],shell_candidates()[body.id])
        with self.assertRaises(ValueError):replace(CanContactOptions(),burst_gain=float('nan'))

    def test_structural_factors_preserve_frequency_and_separate_weight_from_loss(self):
        body=vessel_catalog()[3];body=shell_candidate(body,shell_candidates()[body.id])
        neutral=CanStructuralVariation().apply(body)
        self.assertEqual(neutral.structure,body.structure)
        for variation in (CanStructuralVariation(.5,1),CanStructuralVariation(0,1.6),CanStructuralVariation(.5,1.6)):
            revised=variation.apply(body)
            self.assertEqual(revised.cavity,body.cavity)
            self.assertEqual(tuple(m.frequency_hz for m in revised.structure),tuple(m.frequency_hz for m in body.structure))
            for index,(before,after) in enumerate(zip(body.structure,revised.structure)):
                if variation.upper_weight_power==0 or before.frequency_hz<1800:
                    self.assertEqual(before.gain,after.gain)
                if variation.body_decay_scale==1 or index not in (1,2,3,4):
                    self.assertEqual(before.amplitude_t60_s,after.amplitude_t60_s)

    def test_new_structural_protocol_cannot_fall_back_to_contact_defaults(self):
        from scripts.luthier_can_contact import validate_comparison
        p={'experimentType':'can-structure-refinement',
           'contactStudy':{'arms':['previous-combined','upper-resonances','body-ring','both']}}
        with self.assertRaisesRegex(ValueError,'Incomplete structural protocol'):
            validate_comparison(p)


if __name__=='__main__':unittest.main()
