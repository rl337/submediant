"""Frozen-profile lowering is separate from acoustic fitting."""
from dataclasses import replace
import unittest
import numpy as np

from submediant.fitted_mallet_bridge import FittedMalletBridge, FittedMalletBridgeConfig, compile_fitted_hit
from submediant.mallet_response_graph import ResponseParameters
from submediant.studio import Studio, StudioDefinition, IncompatibleSongError
from submediant.studio_instruments import RecipeRenderer
from unittest.mock import patch


class FittedMalletBridgeTests(unittest.TestCase):
    def test_real_sequence_and_deterministic_replay(self):
        params = ResponseParameters('contact-pulse', parameter=-4.)
        hit = compile_fitted_hit(params, 72, 'hardrubber')
        self.assertEqual(hit.wav, Studio(StudioDefinition.modal()).session(hit.song).render_audio())
        self.assertEqual(hit.wav, compile_fitted_hit(params, 72, 'hardrubber').wav)
        with self.assertRaises(IncompatibleSongError):
            Studio().session(hit.song).render_audio()
        self.assertLess(np.max(np.abs(hit.samples)), 32767)
        self.assertEqual(hit.samples[0], 0)

    def test_candidates_preserve_shared_bar_and_explicit_contact(self):
        base = ResponseParameters('level-only')
        neutral = compile_fitted_hit(base, 76, 'hardrubber')
        for kind, parameter in (('empirical-tilt', 0.), ('contact-pulse', -4.)):
            variant = replace(base, kind=kind, parameter=parameter)
            np.testing.assert_array_equal(neutral.samples, compile_fitted_hit(variant, 76, 'rosewood').samples)
        contact = compile_fitted_hit(replace(base, kind='contact-pulse', parameter=-3.),76,'rosewood')
        self.assertNotEqual(neutral.lowering.contact_alpha_milli, contact.lowering.contact_alpha_milli)
        self.assertEqual([m.mode for m in neutral.lowering.modes], [m.mode for m in contact.lowering.modes])

    def test_injected_compiler_override_is_executed(self):
        class Quieter(FittedMalletBridge):
            implementation_id = 'test.quieter-bridge'
            def lower(self, parameters, pitch, mallet):
                return super().lower(replace(parameters, level=parameters.level/2), pitch, mallet)
        class Custom(FittedMalletBridgeConfig):
            def get_bridge_class(self): return Quieter
        params = ResponseParameters('level-only')
        first = compile_fitted_hit(params,72,'hardrubber')
        second = compile_fitted_hit(params,72,'hardrubber',config_type=Custom)
        self.assertNotEqual(first.wav, second.wav)
        self.assertNotEqual(first.lowering.identity, second.lowering.identity)

    def test_pruning_and_invalid_inputs(self):
        params = ResponseParameters('level-only')
        hit = compile_fitted_hit(params,108,'hardrubber')
        self.assertEqual(len(hit.lowering.modes), 2)
        self.assertEqual(hit.lowering.mode_indices, (0,1))
        for pitch, mallet in ((True,'hardrubber'),(52,'hardrubber'),(109,'hardrubber'),(72,'unknown')):
            with self.assertRaises(ValueError): compile_fitted_hit(params,pitch,mallet)

    def test_intermediate_saturation_is_rejected_before_sequence_playback(self):
        class Saturated(RecipeRenderer):
            def render(self, recipe, library=(), inputs=None, observe=None):
                observe({'id':'bad-mode','op':'modal'},np.array([32767],dtype=np.int32),())
                return np.array([0],dtype=np.int32)
        class Custom(FittedMalletBridgeConfig):
            def get_recipe_renderer_class(self): return Saturated
        with self.assertRaisesRegex(ValueError,'intermediate saturation'):
            compile_fitted_hit(ResponseParameters('level-only'),72,'hardrubber',config_type=Custom)

    def test_invalid_lowering_never_calls_renderer_and_pcm_is_immutable(self):
        with patch.object(RecipeRenderer,'render',side_effect=AssertionError('DSP ran')):
            with self.assertRaises(ValueError): compile_fitted_hit(None,72,'hardrubber')
        hit = compile_fitted_hit(ResponseParameters('level-only'),72,'hardrubber')
        with self.assertRaises(ValueError): hit.samples[0]=1

    def test_nominal_anchor_and_full_support_error_detect_omissions(self):
        from scripts.fitted_bridge_study import difference, floating_backend
        params=ResponseParameters('contact-pulse',parameter=-3.,t60_seconds=(.06,.09,.12,.15))
        hit=compile_fitted_hit(params,72,'rosewood')
        approximation=floating_backend(hit.lowering)
        self.assertEqual(len(approximation),len(hit.samples))
        self.assertEqual(approximation[0],0)
        # Difference includes tails, not just the overlapping prefix.
        mismatch=difference(np.array([1.,0.,1.]),np.array([1.]))
        self.assertAlmostEqual(mismatch['relative_l2'],1/np.sqrt(2))
        with self.assertRaisesRegex(ValueError,'Near-silent'):
            difference(np.zeros(4),np.zeros(4))

    def test_fixed_internal_gain_reduces_quiet_multimode_boundary_error(self):
        from submediant.mallet_response_graph import MalletResponseRenderer
        from submediant.modal_synthesis import lower_damped_mode
        from submediant.wiggle_vm import render_recipe
        from scripts.fitted_bridge_study import difference
        params=ResponseParameters('level-only',level=.02,gains=(1.,.5,.5,.5))
        hit=compile_fitted_hit(params,65,'hardrubber')
        self.assertEqual(hit.lowering.internal_gain,4)
        self.assertEqual(hit.lowering.parameters,params)
        # Recreate the same graph without internal gain: identical poles,
        # lengths, contact, taper and final target amplitude.
        wire=hit.lowering.recipe.to_wire()
        nodes=wire['nodes']; output=next(n for n in nodes if n['id']=='restore-level')['inputs']['in']
        wire['output']=output; wire['nodes']=[n for n in nodes if n['id']!='restore-level']
        for node in wire['nodes']:
            if node['op']=='modal':
                index=int(node['id'].split('-')[1]); position=hit.lowering.mode_indices.index(index)
                lowered=hit.lowering.modes[position]
                unscaled=lower_damped_mode(lowered.frequency_hz,lowered.t60_seconds,lowered.gain/4)
                self.assertEqual(unscaled.mode.a1_q30,lowered.mode.a1_q30)
                self.assertEqual(unscaled.mode.a2_q30,lowered.mode.a2_q30)
                node['params']['modes'][0]['b1Q30']=unscaled.mode.b1_q30
        original=render_recipe(wire)
        oracle=MalletResponseRenderer().render(params,65,'hardrubber').samples*32767
        self.assertEqual(len(original),len(hit.samples))
        self.assertLess(difference(oracle,hit.samples)['relative_l2'],
                        .85*difference(oracle,original)['relative_l2'])

    def test_unrepresentable_scaled_gain_fails_without_dsp(self):
        parameters=ResponseParameters('empirical-tilt',gains=(1.,1.,1.,1.),level=.25,
                                      relative_level_db=12,parameter=6)
        with patch.object(RecipeRenderer,'render',side_effect=AssertionError('DSP ran')):
            with self.assertRaisesRegex(ValueError,'gain'):
                compile_fitted_hit(parameters,72,'rosewood')

    def test_real_clipping_before_attenuation_cannot_be_hidden(self):
        from submediant.modal_synthesis import lower_damped_mode
        from submediant.song_model import Recipe
        from submediant.wiggle_vm import render_recipe,normalize_recipe
        class Loud(FittedMalletBridge):
            def lower(self,parameters,pitch,mallet):
                lowered=super().lower(parameters,pitch,mallet)
                wire=lowered.recipe.to_wire()
                for node in wire['nodes']:
                    if node['op']=='modal':
                        node['params']['modes'][0]['b1Q30']=lower_damped_mode(500,.5,1.9).mode.b1_q30
                        node['params']['modes'][0]['a1Q30']=lower_damped_mode(500,.5,1.9).mode.a1_q30
                        node['params']['modes'][0]['a2Q30']=lower_damped_mode(500,.5,1.9).mode.a2_q30
                return replace(lowered,recipe=Recipe.from_normalized(normalize_recipe(wire)))
        params=ResponseParameters('level-only')
        bridge=Loud(RecipeRenderer())
        # The final waveform alone looks safe: the attenuation hides clipping.
        final=render_recipe(bridge.lower(params,72,'hardrubber').recipe)
        self.assertLess(np.max(np.abs(final)),32767)
        with self.assertRaisesRegex(ValueError,'intermediate saturation'):
            bridge.compile(params,72,'hardrubber')


if __name__ == '__main__': unittest.main()
