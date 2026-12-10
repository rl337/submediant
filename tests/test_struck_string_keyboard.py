"""Exercise Luthier compilation and standalone keyboard playback."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from submediant.audio_component import AudioBlock
from submediant.component_model import RATE
from submediant.instrument_candidate import CandidateConfig, CandidateFactory, InstrumentCandidate
from submediant.performance_model import Note
from submediant.physical_modeler import ModelingRequest, PhysicalModeler, PhysicalModelerConfig
from submediant.struck_string_keyboard import piano_profile


class StruckStringKeyboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = piano_profile()
        request = ModelingRequest('test-piano', 'Piano prior', cls.profile, 'Authored prior',
                                  'none', 'identity', 1)
        modeler = get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        cls.candidate, cls.report = modeler.run(request)
        cls.factory = get_injector(CandidateConfig()).inject(CandidateFactory)

    def test_standalone_roundtrip_and_polyphonic_block_parity(self):
        restored = InstrumentCandidate.parse(self.candidate.to_json())
        self.assertEqual(restored, self.candidate)
        self.assertEqual(restored.family, 'struck-string-keyboard')
        self.assertEqual(self.report['fit']['status'], 'uncalibrated-prior')
        self.assertEqual(self.report['comparisons'], [])
        keyboard = self.factory.create_audio_component(restored)
        notes = (Note('bass', 0, 600, 21, .6, 'key-21'),
                 Note('middle', 93, 1440, 60, .7, 'key-60'),
                 Note('treble', 93, 900, 108, .6, 'key-108'))
        frames = max(n.end_frame for n in notes) + self.profile.release_frames
        whole = keyboard.process(notes, {}, frames).outputs['out']
        state = keyboard.block_state(tuple(reversed(notes)), frames)
        blocks = [
            keyboard.process_block(notes, {}, AudioBlock(start, min(127, frames - start), frames), state).outputs['out']
            for start in range(0, frames, 127)
        ]
        np.testing.assert_array_equal(whole, np.concatenate(blocks))
        self.assertGreater(np.max(np.abs(whole[notes[1].end_frame:])), 0)
        self.assertEqual(whole[-1], 0)
        solo = [keyboard.process((note,), {}, frames).outputs['out'] for note in notes]
        np.testing.assert_array_equal(whole, sum(solo))

    def test_velocity_changes_spectrum_and_zero_velocity_is_silent(self):
        keyboard = self.factory.create_audio_component(self.candidate)
        note = Note('a', 0, RATE, 69, .25, 'key-69')
        frames = note.end_frame + self.profile.release_frames
        soft, hard, silent = [
            keyboard.process((replace(note, velocity=velocity),), {}, frames).outputs['out']
            for velocity in (.25, .9, 0.)
        ]
        self.assertGreater(np.linalg.norm(hard), np.linalg.norm(soft))
        self.assertFalse(np.any(silent))
        spectra = [np.abs(np.fft.rfft(signal[:RATE])) for signal in (soft, hard)]
        for spectrum in spectra:
            self.assertAlmostEqual(np.argmax(spectrum), 440, delta=2)
        self.assertGreater(np.linalg.norm(spectra[1][1750:]) / spectra[1][440],
                           np.linalg.norm(spectra[0][1750:]) / spectra[0][440])

    def test_schedule_rejects_unplayable_notes_and_truncation(self):
        keyboard = self.factory.create_audio_component(self.candidate)
        note = Note('a', 0, 100, 60, .5, 'key-60')
        frames = note.end_frame + self.profile.release_frames
        with self.assertRaisesRegex(ValueError, 'Unavailable keyboard'):
            keyboard.process((replace(note, pitch=20, voice='key-20'),), {}, frames)
        with self.assertRaisesRegex(ValueError, 'Unavailable keyboard'):
            keyboard.process((replace(note, voice='string-1'),), {}, frames)
        with self.assertRaisesRegex(ValueError, 'truncates damper release'):
            keyboard.process((note,), {}, frames - 1)
        with self.assertRaisesRegex(ValueError, 'Overlapping gates'):
            keyboard.process((note, replace(note, id='b')), {}, frames)
