"""The experimental response graph executes existing finite-kernel primitives."""
from dataclasses import replace
import unittest
import numpy as np
from submediant.mallet_response_graph import ResponseParameters,MalletResponseRenderer,contact_pulse


class MalletResponseGraphTests(unittest.TestCase):
    def test_causal_unit_area_pulse_and_support(self):
        for tau in (1e-5,1e-4,1e-3):
            with self.subTest(tau=tau):
                pulse=contact_pulse(tau)
                self.assertEqual(len(pulse),max(2,int(np.ceil(12*tau*24000))))
                self.assertAlmostEqual(float(pulse.sum()),1,places=14)
                self.assertGreater(pulse[0],0);self.assertEqual(pulse[-1],0)
                self.assertTrue(np.all(pulse>=0))

    def test_graph_matches_independent_convolution_and_actual_stems(self):
        renderer=MalletResponseRenderer()
        parameters=ResponseParameters('contact-pulse',t60_seconds=(.06,)*4,parameter=-3.5)
        contact,modes=renderer.kernels(parameters,72,'rosewood')
        result=renderer.render(parameters,72,'rosewood')
        expected=np.zeros(len(result.samples))
        for mode in modes:
            contribution=np.convolve(contact,mode)
            expected[:len(contribution)]+=contribution
        np.testing.assert_allclose(result.samples,expected,atol=2e-12,rtol=0)
        np.testing.assert_allclose(result.samples,np.sum(result.modes,axis=0),atol=2e-12,rtol=0)
        np.testing.assert_allclose(result.contact[:len(contact)],contact,atol=2e-12,rtol=0)
        self.assertEqual(len(result.samples),max(map(len,modes))+len(contact)-1)
        np.testing.assert_array_equal(result.samples,renderer.render(parameters,72,'rosewood').samples)

    def test_shared_bar_and_neutral_candidate_equivalence(self):
        renderer=MalletResponseRenderer()
        level=ResponseParameters('level-only',t60_seconds=(.06,)*4)
        a=renderer.render(level,76,'hardrubber').samples
        for kind,parameter in (('empirical-tilt',0.),('contact-pulse',-4.)):
            model=replace(level,kind=kind,parameter=parameter)
            np.testing.assert_array_equal(a,renderer.render(model,76,'hardrubber').samples)
            np.testing.assert_array_equal(a,renderer.render(model,76,'rosewood').samples)
        altered=replace(level,kind='contact-pulse',parameter=-3.)
        self.assertEqual(renderer.mode_frequencies(level,76),renderer.mode_frequencies(altered,76))
        changed=renderer.render(altered,76,'rosewood').samples
        self.assertGreater(len(changed),len(a))
        self.assertGreater(np.max(np.abs(a-changed[:len(a)])),.001)


if __name__=='__main__': unittest.main()
