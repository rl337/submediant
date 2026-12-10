"""Exclusive switching works across blocks and does not alter the input clock."""
import unittest

import numpy as np

from submediant import EquipmentStudio, EquipmentStudioDefinition, MusicalSong, PerformanceBinding
from submediant.audio_component import BlockOptions
from submediant.combination_splitter import CombinationSplitter, CombinationSplitterDefinition, SplitterCue, SplitterOutput


class CombinationSplitterTests(unittest.TestCase):
    def test_fades_are_exclusive_and_block_invariant(self):
        definition = CombinationSplitterDefinition(
            'switcher', 'Switcher', outputs=(SplitterOutput('one', 'One', .5), SplitterOutput('two', 'Two')),
            cues=(SplitterCue(0, 'one'), SplitterCue(6, 'two'), SplitterCue(12, 'one')), fade_frames=2,
        )
        runtime = CombinationSplitter(definition)
        source = np.ones(16)
        expected = np.array([
            [.5, .5, .5, .5, .5, .25, 0, 0, 0, 0, 0, 0, 0, .25, .5, .5],
            [0, 0, 0, 0, 0, 0, 0, .5, 1, 1, 1, .5, 0, 0, 0, 0],
        ])
        for size in (1, 5, 16):
            with self.subTest(size=size):
                blocks = list(runtime.audio_blocks((), {'in': source}, len(source), BlockOptions(size)))
                actual = np.stack([np.concatenate([block.outputs[name] for block in blocks])
                                   for name in ('one', 'two')])
                np.testing.assert_array_equal(expected, actual)
        self.assertEqual(runtime.level_at(6), ('two', 0.))
        self.assertEqual(runtime.level_at(11), ('two', .5))

    def test_inconsistent_schedule_fails_validation(self):
        for cues in (
            (SplitterCue(1, 'one'),),
            (SplitterCue(0, 'unknown'),),
            (SplitterCue(0, 'one'), SplitterCue(3, 'two')),
            (SplitterCue(0, 'one'), SplitterCue(4, 'one')),
        ):
            with self.subTest(cues=cues), self.assertRaises(ValueError):
                CombinationSplitterDefinition(
                    'switcher', 'Switcher', outputs=(SplitterOutput('one', 'One'), SplitterOutput('two', 'Two')),
                    cues=cues, fade_frames=2,
                )

    def test_direct_stereo_routes_each_selection_to_its_console_side(self):
        rig = {
            'format': 'submediant.equipment-studio', 'version': 1, 'id': 'stereo-switch',
            'devices': [
                {'kind': 'simple-electric-guitar', 'id': 'guitar', 'label': 'Guitar',
                 'showComponents': False},
                {'kind': 'combination-splitter', 'id': 'selector', 'label': 'Selector',
                 'outputs': [{'id': 'one', 'label': 'One'}, {'id': 'two', 'label': 'Two'}],
                 'cues': [{'startFrame': 0, 'output': 'one'}, {'startFrame': 1200, 'output': 'two'}]},
                {'kind': 'stereo-mixer', 'id': 'console', 'label': 'Console', 'channels': [
                    {'id': 'one', 'label': 'One', 'right': 0},
                    {'id': 'two', 'label': 'Two', 'left': 0},
                ]},
            ],
            'connections': [
                {'source': ['guitar', 'out'], 'target': ['selector', 'in']},
                {'source': ['selector', 'one'], 'target': ['console', 'one']},
                {'source': ['selector', 'two'], 'target': ['console', 'two']},
            ],
            'master': ['console', 'left'], 'masterRight': ['console', 'right'],
        }
        song = MusicalSong.from_dict({
            'format': 'submediant.performance', 'version': 1, 'title': 'Switch',
            'sampleRate': 24000, 'durationFrames': 2400,
            'parts': [{'id': 'lead', 'family': 'string', 'notes': [
                {'id': 'held', 'startFrame': 0, 'durationFrames': 2400, 'pitch': 67,
                 'velocity': .8, 'voice': 'string-6'},
            ]}],
        })
        binding = PerformanceBinding.from_dict({
            'format': 'submediant.binding', 'version': 1,
            'assignments': [{'part': 'lead', 'device': 'guitar'}],
        })
        studio = EquipmentStudioDefinition.from_dict(rig)
        self.assertEqual(studio.master_ports, ('left', 'right'))
        with EquipmentStudio(studio).session(song, binding).render() as result:
            self.assertGreater(np.count_nonzero(result.pcm[:1200, 0]), 1000)
            self.assertGreater(np.count_nonzero(result.pcm[1200:2400, 1]), 1000)
            np.testing.assert_array_equal(result.pcm[:1200, 1], 0)
            np.testing.assert_array_equal(result.pcm[1200:, 0], 0)
        for right in (['console', 'left'], ['selector', 'two']):
            with self.subTest(master_right=right), self.assertRaisesRegex(ValueError, 'shared left/right'):
                EquipmentStudioDefinition.from_dict(dict(rig, masterRight=right))
