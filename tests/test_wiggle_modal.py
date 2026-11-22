"""The opt-in modal engine has explicit integer semantics and isolated state."""
import copy
from dataclasses import FrozenInstanceError
from fractions import Fraction
import unittest

import numpy as np

from submediant.song_model import Recipe
from submediant.wiggle_vm import normalize_recipe, render_recipe


ENGINE = 'submediant-wiggle-modal-v1'
Q = 1 << 30


def mode(a1=Q//2, a2=0, b1=Q):
    return dict(a1Q30=a1, a2Q30=a2, b1Q30=b1)


def filter_recipe(modes=None, tail_ms=1):
    return dict(version=1, engine=ENGINE, kind='filter', output='bar', nodes=[
        dict(id='excitation', op='input', params=dict(name='strike', maxDurationMs=8000), inputs={}),
        dict(id='bar', op='modal', params=dict(modes=modes or [mode()], tailMs=tail_ms),
             inputs={'in': 'excitation'})])


class WiggleModalTests(unittest.TestCase):
    def test_exact_impulse_response_retains_sub_pcm_state_and_complete_tail(self):
        # State has Q30 precision: rounding the node's output must not feed back.
        result = render_recipe(filter_recipe(), inputs={'strike': [1001]})
        self.assertEqual(result.tolist(), [0, 1001, 500, 250, 125, 62, 31, 15, 7, 3, 1] + [0]*14)
        np.testing.assert_array_equal(result, render_recipe(filter_recipe(), inputs={'strike': [1001]}))
        negative = render_recipe(filter_recipe(), inputs={'strike': [-1001]})
        np.testing.assert_array_equal(negative, -result)

    def test_modes_sum_before_saturation_and_state_is_not_output_clipped(self):
        graph = filter_recipe([mode(b1=2*Q), mode(b1=-Q)])
        result = render_recipe(graph, inputs={'strike': [32767]})
        self.assertEqual(result[:4].tolist(), [0, 32767, 16383, 8191])
        graph = filter_recipe([mode(b1=2*Q)])
        result = render_recipe(graph, inputs={'strike': [32767]})
        self.assertEqual(result[:4].tolist(), [0, 32767, 32767, 16383])

    def test_fractional_modes_sum_before_pcm_rounding(self):
        graph = filter_recipe([mode(a1=0, b1=3*Q//4)]*2)
        for excitation, expected in ((1, 1), (-1, -1)):
            with self.subTest(excitation=excitation):
                result = render_recipe(graph, inputs={'strike':[excitation]})
                self.assertEqual(result[:3].tolist(), [0, expected, 0])

    def test_old_engines_reject_extension_and_new_engine_preserves_old_operations(self):
        for engine in ('wiggle-vm-v1', 'wiggle-vm-v2', 'wiggle-vm-v3'):
            graph = filter_recipe(); graph['engine'] = engine
            with self.subTest(engine=engine), self.assertRaisesRegex(ValueError, 'modal engine'):
                normalize_recipe(graph)
        for engine in ('wiggle-vm-v1', ENGINE):
            graph = dict(version=1, engine=engine, kind='sound', output='tone', nodes=[
                dict(id='tone', op='square', params=dict(durationMs=1, frequencyMilliHz=1000), inputs={})])
            self.assertEqual(render_recipe(graph).tolist(), [26213]*24)

    def test_typed_roundtrip_is_immutable_and_defensively_copied(self):
        wire = normalize_recipe(filter_recipe())
        recipe = Recipe.from_dict(wire)
        self.assertEqual(recipe.to_wire(), wire)
        node = next(n for n in recipe.nodes if n.op == 'modal')
        wire['nodes'][0]['params']['modes'][0]['b1Q30'] = 0
        self.assertEqual(node.modes[0].b1_q30, Q)
        with self.assertRaises(FrozenInstanceError):
            node.modes[0].b1_q30 = 0
        detached = recipe.to_wire(); detached['nodes'][0]['params']['modes'].clear()
        self.assertEqual(len(node.modes), 1)

    def test_reject_invalid_coefficients_shape_and_unstable_poles(self):
        invalid = [[], [mode(a2=Q)], [mode(a2=-1)], [mode(a1=Q)],
                   [mode(a1=-Q)], [mode(a1=True)], [mode(b1=2*Q+1)],
                   [dict(mode(), extra=0)], [mode()]*33, [dict(a1Q30=0, a2Q30=0)]]
        for modes in invalid:
            graph = filter_recipe(); graph['nodes'][1]['params']['modes'] = modes
            with self.subTest(modes=modes), self.assertRaises(ValueError):
                normalize_recipe(graph)
        for mutation in (lambda g: g['nodes'][1]['params'].update(tailMs=True),
                         lambda g: g['nodes'][1]['params'].update(tailMs=2001),
                         lambda g: g['nodes'][1]['inputs'].clear()):
            graph = filter_recipe(); mutation(graph)
            with self.assertRaises(ValueError): normalize_recipe(graph)

    def test_mode_work_counts_toward_graph_budget_including_nested_filters(self):
        graph = filter_recipe([mode()]*32, tail_ms=0)
        # Three nodes fit the old frame-only accounting but not 3*32 modal work.
        graph['nodes'].extend([
            dict(id='second', op='modal', params=dict(modes=[mode()]*32, tailMs=0), inputs={'in':'bar'}),
            dict(id='third', op='modal', params=dict(modes=[mode()]*32, tailMs=0), inputs={'in':'second'})])
        graph['output'] = 'third'
        with self.assertRaisesRegex(ValueError, 'resource budget'):
            normalize_recipe(graph)

    def test_impulse_source_is_engine_gated_and_observed_with_modal_tail(self):
        graph = dict(version=1, engine=ENGINE, kind='sound', output='bar', nodes=[
            dict(id='strike', op='impulse', params=dict(amplitudeMilli=500), inputs={}),
            dict(id='bar', op='modal', params=dict(modes=[mode()], tailMs=1), inputs={'in':'strike'})])
        seen = []
        result = render_recipe(graph, _observe=lambda node, samples, scope: seen.append((node, samples.copy(), scope)))
        self.assertEqual(len(result), 48)
        self.assertEqual(result[:4].tolist(), [0, 16383, 8191, 4095])
        self.assertEqual([row[0]['op'] for row in seen], ['impulse', 'modal'])
        self.assertEqual(seen[0][1].tolist(), [16383]+[0]*23)
        graph['engine'] = 'wiggle-vm-v3'
        with self.assertRaisesRegex(ValueError, 'modal engine'): render_recipe(graph)

    def test_combined_recurrence_uses_signed_truncation_once(self):
        coefficients = mode(Q//3, Q//5, Q//7)
        excitation = [7, -3, 1, 0, -9]
        expected = []; last = older = previous = 0
        for index in range(len(excitation)+24):
            state = int(Fraction(coefficients['a1Q30']*last - coefficients['a2Q30']*older
                                 + coefficients['b1Q30']*Q*previous, Q))
            expected.append(int(Fraction(state, Q)))
            older, last = last, state
            previous = excitation[index] if index < len(excitation) else 0
        self.assertEqual(render_recipe(filter_recipe([coefficients]), inputs={'strike':excitation}).tolist(), expected)

    def test_zero_tail_final_input_and_frame_limit_are_explicit(self):
        self.assertEqual(render_recipe(filter_recipe(tail_ms=0), inputs={'strike':[1001]}).tolist(), [0])
        actual = render_recipe(filter_recipe(), inputs={'strike':[0, 1001]})
        self.assertEqual(len(actual), 26)
        self.assertEqual(actual[:4].tolist(), [0, 0, 1001, 500])
        graph = filter_recipe(tail_ms=2000)
        self.assertEqual(len(render_recipe(graph, inputs={'strike':np.zeros(192000, dtype=np.int16)})), 240000)
        graph['nodes'][0]['params']['maxDurationMs'] = 8001
        with self.assertRaisesRegex(ValueError, 'sample count'): normalize_recipe(graph)

    def test_nested_extension_compatibility_and_expanded_mode_budget(self):
        from submediant.wire_format import canonical_hash
        inner = normalize_recipe(filter_recipe())
        key = canonical_hash(inner)
        library = [dict(recipeHash=key, recipe=inner)]
        outer = filter_recipe(); outer['nodes'][1] = dict(
            id='bar', op='filter', params={'recipeHash':key}, inputs={'strike':'excitation'})
        result = render_recipe(outer, library, inputs={'strike':[1001]})
        np.testing.assert_array_equal(result, render_recipe(inner, inputs={'strike':[1001]}))
        for engine in ('wiggle-vm-v1', 'wiggle-vm-v2', 'wiggle-vm-v3'):
            outer['engine'] = engine
            with self.subTest(engine=engine), self.assertRaisesRegex(ValueError, 'engine'):
                normalize_recipe(outer, library)
        middle = copy.deepcopy(outer)
        middle_key = canonical_hash(middle)
        outer['nodes'][1]['params']['recipeHash'] = middle_key
        with self.assertRaisesRegex(ValueError, 'engine'):
            normalize_recipe(outer, [*library, dict(recipeHash=middle_key, recipe=middle)])
        inner = normalize_recipe(filter_recipe([mode()]*32, tail_ms=0)); key = canonical_hash(inner)
        outer['engine'] = ENGINE
        outer['nodes'] = [outer['nodes'][0]] + [dict(id=f'bank{i}', op='filter',
            params={'recipeHash':key}, inputs={'strike':'excitation'}) for i in range(3)] + [
                dict(id='sum', op='mix', params={}, inputs={f'p{i}':f'bank{i}' for i in range(3)})]
        outer['output'] = 'sum'
        with self.assertRaisesRegex(ValueError, 'resource budget'):
            normalize_recipe(outer, [dict(recipeHash=key, recipe=inner)])

    def test_extension_parent_accepts_each_legacy_filter_engine(self):
        from submediant.wire_format import canonical_hash
        for engine in ('wiggle-vm-v1', 'wiggle-vm-v2', 'wiggle-vm-v3'):
            inner = filter_recipe(); inner['engine'] = engine
            inner['nodes'][1] = dict(id='bar', op='gain', params={}, inputs={'in':'excitation'})
            inner = normalize_recipe(inner); key = canonical_hash(inner)
            outer = filter_recipe()
            outer['nodes'][1] = dict(id='bar', op='filter', params={'recipeHash':key}, inputs={'strike':'excitation'})
            with self.subTest(engine=engine):
                result = render_recipe(outer, [dict(recipeHash=key, recipe=inner)], inputs={'strike':[1001]})
                self.assertEqual(result.tolist(), [1001])

    def test_direct_construction_and_near_boundary_stability(self):
        from submediant.song_model import ModalMode, ModalNode
        for coefficient in (Q-1, -Q+1):
            normalize_recipe(filter_recipe([mode(a1=coefficient)], tail_ms=0))
        normalize_recipe(filter_recipe([mode(a1=2*Q-2, a2=Q-1)], tail_ms=0))
        with self.assertRaises(ValueError): ModalMode(True, 0, Q)
        with self.assertRaises(ValueError): ModalMode(Q, 0, Q)
        with self.assertRaises(ValueError): ModalNode('bar', {'in':'excitation'}, [], 1)
        modes = [ModalMode(Q//2, 0, Q)]
        node = ModalNode('bar', {'in':'excitation'}, modes, 1); modes.clear()
        self.assertEqual(len(node.modes), 1)

    def test_lowering_matches_independent_analytic_response_and_reports_pole_error(self):
        from submediant.modal_synthesis import lower_damped_mode
        samples = np.array([5000, -1000, 250, 0, -2000], dtype=np.int16)
        for hz, t60 in ((300., .02), (1100., .08), (4000., .05)):
            lowered = lower_damped_mode(hz, t60, .15)
            m = lowered.mode
            graph = filter_recipe([mode(m.a1_q30, m.a2_q30, m.b1_q30)], tail_ms=100)
            actual = render_recipe(graph, inputs={'strike':samples})
            t = np.arange(len(actual))/24000
            kernel = .15*np.exp(-np.log(1000)*t/t60)*np.sin(2*np.pi*hz*t)
            expected = np.convolve(samples, kernel)[:len(actual)]
            with self.subTest(hz=hz):
                self.assertLess(float(np.max(np.abs(actual-expected))), 1.01)
                self.assertLess(abs(lowered.achieved_frequency_hz-hz), .001)
                self.assertLess(abs(lowered.achieved_t60_seconds-t60), 1e-6)
        for values in ((0,.1,1), (12000,.1,1), (440,0,1), (440,.1,3),
                       (True,.1,1), (float('nan'),.1,1), (440,float('inf'),1),
                       (440,1e-30,1), (440,1e30,1)):
            with self.subTest(values=values), self.assertRaises(ValueError): lower_damped_mode(*values)

    def test_opt_in_studio_asset_sequence_trace_and_legacy_capabilities(self):
        from hashlib import sha256
        from pathlib import Path
        from submediant import RenderTrace
        from submediant.song_model import SongData
        from submediant.studio import Studio, StudioDefinition, IncompatibleSongError
        from test_audio_trace import wiggle, wav, sequence_fixture
        graph = dict(version=1, engine=ENGINE, kind='sound', output='bar', nodes=[
            dict(id='strike', op='impulse', params={}, inputs={}),
            dict(id='bar', op='modal', params=dict(modes=[mode()], tailMs=1), inputs={'in':'strike'})])
        raw, _ = sequence_fixture()
        raw['assets'] = {'rack':[wiggle('modal-bar', graph)]}
        # Independent exact response: trunc(32767/2**k), followed by event gain.
        response = np.array([0]+[32767//(2**k) for k in range(47)])
        expected = np.zeros(140, dtype=np.int32)
        raw['events'][1]['offsetFrames'] = 30
        for event in raw['events']:
            event['rootId'] = 'modal-bar'
            at = event['offsetFrames']; expected[at:at+48] += np.floor(response*.25+.5).astype(np.int32)
        raw['expectedWavSha256'] = sha256(wav(expected)).hexdigest()
        song = SongData.from_dict(raw)
        with self.assertRaises(IncompatibleSongError): Studio().session(song)
        descriptor = dict(format='submediant.studio', version=1, id='ordinary')
        defaults = StudioDefinition.from_dict(descriptor)
        self.assertNotIn(ENGINE, defaults.engines); self.assertNotIn('modal', defaults.operations)
        definitions = [StudioDefinition.modal(), StudioDefinition.load(
            Path(__file__).resolve().parents[1]/'studios/modal.studio.json')]
        for definition in definitions:
            session = Studio(definition).session(song)
            trace = RenderTrace(0,140,('rack','modal-bar'))
            with self.subTest(studio=definition.id):
                self.assertEqual(session.render_audio(trace=trace), wav(expected))
                self.assertEqual(session.render_audio(), wav(expected))
                self.assertEqual(len([n for n in trace.nodes if n.node['op']=='modal']), 2)
        # Both sides of the capability declaration matter.
        from dataclasses import replace
        for definition in (replace(StudioDefinition.modal(), operations=defaults.operations),
                           replace(StudioDefinition.modal(), engines=defaults.engines)):
            with self.assertRaises(IncompatibleSongError): Studio(definition).session(song)


if __name__ == '__main__': unittest.main()
