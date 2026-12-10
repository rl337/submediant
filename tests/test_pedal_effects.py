"""Patchable pedal behavior through audio blocks and the equipment studio."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from submediant.audio_component import BlockOptions
from submediant.component_model import RATE, Direction, SignalRef
from submediant.equipment_model import EquipmentStudioDefinition, decode_device
from submediant.equipment_studio import EquipmentStudio, EquipmentStudioConfig
from submediant.pedal_dsp import PedalFactory
from submediant.pedal_model import PedalEffect
from submediant.performance_model import MusicalSong, PartAssignment, PerformanceBinding


def pedal(effect, **settings):
    return decode_device({
        'kind': 'pedal', 'id': 'fx', 'label': 'Effect',
        'effect': effect, 'settings': settings,
    })


def render(component, source, frames, size):
    return np.concatenate([block.outputs['out'] for block in
                           component.audio_blocks((), {'in': source}, frames, BlockOptions(size))])


class PedalEffectsTests(unittest.TestCase):
    def test_each_effect_has_patchable_ports_and_observed_output(self):
        self.assertEqual(len(PedalEffect), 10)
        time = np.arange(2231) / RATE
        source = .62 * np.sin(2 * np.pi * 311 * time)
        for effect in PedalEffect:
            with self.subTest(effect=effect):
                definition = pedal(effect.value)
                self.assertIs(definition.component.port('in').direction, Direction.INPUT)
                self.assertIs(definition.component.port('out').direction, Direction.OUTPUT)
                self.assertEqual(definition.component.panel.elements[-1].signal, SignalRef(('fx',), 'out'))
                runtime = PedalFactory().create(definition)
                frames = len(source) + definition.tail_frames + 9
                first = render(runtime, source, frames, 257)
                self.assertTrue(np.isfinite(first).all())
                self.assertGreater(np.max(np.abs(first[:len(source)] - source)), .005)
                np.testing.assert_allclose(first, render(runtime, source, frames, 509), atol=2e-12, rtol=0)
                np.testing.assert_array_equal(first, render(runtime, source, frames, 257))
                np.testing.assert_array_equal(first[-9:], 0)
                if definition.tail_frames:
                    self.assertTrue(np.any(first[len(source):-9]))
                bypass = PedalFactory().create(replace(definition, bypass=True))
                self.assertEqual(bypass.definition.tail_frames, 0)
                np.testing.assert_array_equal(render(bypass, source, len(source), 1), source)

    def test_delay_overlapping_repeats_preserve_full_scale(self):
        for settings in ({}, {'time_ms': 20, 'feedback': .85, 'repeats': 8, 'mix': 1}):
            with self.subTest(settings=settings):
                echo = pedal('delay', **settings)
                source = np.ones(echo.tail_frames + 1024)
                output = render(PedalFactory().create(echo), source, len(source), 257)
                self.assertLessEqual(float(np.max(output)), 1.)
                np.testing.assert_array_equal(output[echo.tail_frames:], 1.)

    def test_delay_repeats_and_compressor_steady_gain(self):
        echo = pedal('delay', time_ms=40, repeats=3, feedback=.5, mix=.5)
        impulse = render(PedalFactory().create(echo), np.ones(1), echo.tail_frames + 2, 1)
        np.testing.assert_array_equal(np.flatnonzero(impulse), [0, 960, 1920, 2880])
        np.testing.assert_array_equal(impulse[[0, 960, 1920, 2880]], [.5, 2/7, 1/7, 1/14])
        compression = pedal('compressor', threshold_db=-12, ratio=4, attack_ms=5)
        output = render(PedalFactory().create(compression), np.full(8000, .5), 8000, 41)
        expected = .5 * 10 ** ((-12 - 20 * np.log10(.5)) * .75 / 20)
        self.assertAlmostEqual(output[-1], expected, places=12)
        self.assertGreater(output[0], output[-1])

    def test_rejects_unknown_effects_controls_and_bad_values(self):
        for effect, settings in [('unknown', {}), ('delay', {'rate_hz': 1}),
                                 ('delay', {'feedback': True}), ('delay', {'feedback': .99}),
                                 ('reverb', {'mix': float('nan')})]:
            with self.subTest(effect=effect, settings=settings), self.assertRaises(ValueError):
                pedal(effect, **settings)

    def test_guitar_and_drums_patch_through_real_spooled_studio(self):
        class CountingFactory(PedalFactory):
            implementation_id = 'test.counting-pedal-v1'

            def create(self, definition):
                calls.append(definition.id)
                return super().create(definition)

        class PedalStudioConfig(EquipmentStudioConfig):
            def get_pedal_factory_class(self):
                return CountingFactory

        calls = []
        song = MusicalSong.from_dict({
            'format': 'submediant.performance', 'version': 1, 'title': 'Pedal patch',
            'sampleRate': RATE, 'durationFrames': 4000,
            'parts': [
                {'id': 'lead', 'family': 'string', 'notes': [
                    {'id': 'lead-a', 'startFrame': 3, 'durationFrames': 3997,
                     'pitch': 64, 'velocity': .75, 'voice': 'string-4'}]},
                {'id': 'beat', 'family': 'percussion', 'notes': [
                    {'id': 'beat-a', 'startFrame': 123, 'durationFrames': 500,
                     'pitch': 36, 'velocity': .8, 'voice': 'kick'}]},
            ],
        })
        definition = EquipmentStudioDefinition.from_dict({
            'format': 'submediant.equipment-studio', 'version': 1, 'id': 'pedal-patch',
            'devices': [
                {'id': 'guitar', 'label': 'Guitar', 'kind': 'guitar', 'showComponents': False},
                {'id': 'kit', 'label': 'Kit', 'kind': 'drum-kit'},
                {'id': 'echo', 'label': 'Delay', 'kind': 'pedal', 'effect': 'delay'},
                {'id': 'clip', 'label': 'Distortion', 'kind': 'pedal', 'effect': 'distortion'},
                {'id': 'mix', 'label': 'Mixer', 'kind': 'mixer', 'gain': .5},
            ],
            'connections': [
                {'source': [source, 'out'], 'target': [target, 'in'], 'gain': gain}
                for source, target, gain in [('guitar', 'echo', 1), ('kit', 'clip', 1),
                                             ('echo', 'mix', .5), ('clip', 'mix', .5)]
            ],
            'master': ['mix', 'out'],
        })
        binding = PerformanceBinding((PartAssignment('lead', 'guitar'), PartAssignment('beat', 'kit')))
        from submediant.equipment_skins import ChromePedalSkin
        from submediant.skin_model import ATOMCORE, resolve_skin
        chrome = resolve_skin('chrome-pedal')
        standard_session = EquipmentStudio(definition).session(song, binding)
        reference = standard_session.render()
        board = standard_session.video.boards.create(reference, song.title, definition, None, ATOMCORE)
        self.assertIs(board.skin_for(('echo',)).definition, chrome)
        self.assertIsInstance(board.skin_for(('clip',)).renderer, ChromePedalSkin)
        self.assertIs(board.skin_for(('mix',)).definition, ATOMCORE)
        standard_frame = board.frame(0, 24)

        override = replace(definition, devices=tuple(
            replace(device, skin=ATOMCORE) if device.id == 'echo' else device
            for device in definition.devices
        ))
        override_session = EquipmentStudio(override).session(song, binding)
        with override_session.render() as overridden:
            alternate = override_session.video.boards.create(overridden, song.title, override, None, ATOMCORE)
            self.assertIs(alternate.skin_for(('echo',)).definition, ATOMCORE)
            self.assertNotEqual(standard_frame.tobytes(), alternate.frame(0, 24).tobytes())
            self.assertEqual(reference.wav, overridden.wav)

        session = EquipmentStudio(definition, PedalStudioConfig).session(song, binding)
        with TemporaryDirectory() as folder, session.export(Path(folder) / 'pedals.wav') as result:
            self.assertCountEqual(calls, ['echo', 'clip'])
            self.assertGreater(result.frames, song.duration_frames)
            for source, target in [('guitar', 'echo'), ('kit', 'clip')]:
                dry = result.signals[SignalRef((source,), 'out')]
                wet = result.signals[SignalRef((target,), 'out')]
                self.assertGreater(np.max(np.abs(dry[:] - wet[:len(dry)])), .001)
            self.assertEqual(reference.wav, result.wav)
            self.assertNotEqual(reference.render_id, result.render_id)
