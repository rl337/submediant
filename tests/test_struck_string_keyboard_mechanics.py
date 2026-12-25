"""Portable detailed piano mechanics and causal key/body tails."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector
from scipy.signal import convolve

from submediant.audio_component import AudioBlock, BlockOptions
from submediant.instrument_candidate import CandidateConfig, CandidateFactory, InstrumentCandidate
from submediant.performance_model import Note
from submediant.physical_modeler import ModelingRequest, PhysicalModeler, PhysicalModelerConfig
from submediant.struck_string_keyboard import (
    CoupledStruckStringKeyboard, KeyboardMechanics, KeyboardRegister, SoundboardMode, PianoAction, piano_profile,
)


class KeyboardMechanicsTests(unittest.TestCase):
    def setUp(self):
        self.factory = get_injector(CandidateConfig()).inject(CandidateFactory)
        self.modeler = get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        self.profile = replace(piano_profile(), mechanics=KeyboardMechanics(
            registers=(KeyboardRegister(21, -10., 0., 1., .12),
                       KeyboardRegister(69, 0., 2., .75, .11),
                       KeyboardRegister(108, 35., 3., .28, .10)),
            onset_seconds=.0007, late_decay_mix=.22, late_decay_ratio=2.4,
            damper_t60_seconds=.065, undamped_from_pitch=91,
            soundboard_modes=(SoundboardMode(240., .13, .8), SoundboardMode(520., .11, -.6)),
            soundboard_mix=.35, release_noise_gain=.004, release_noise_t60_seconds=.065,
        ))
        self.note = Note('probe', 11, 3200, 60, .72, 'key-60')

    def candidate(self, profile):
        request = ModelingRequest('deep-test', 'Detailed piano', profile,
                                  'Illustrative test profile', 'none', 'identity', 1)
        candidate, _ = self.modeler.run(request)
        return InstrumentCandidate.parse(candidate.to_json())

    def test_candidate_stream_cleanup_and_repeat(self):
        for profile in (piano_profile(), self.profile, replace(self.profile, action=PianoAction())):
            keyboard = self.factory.create_audio_component(self.candidate(profile))
            with self.subTest(renderer=type(keyboard).__name__):
                notes = (self.note,)
                frames = self.note.end_frame + keyboard.tail_frames(self.note.pitch)
                expected = keyboard.process(notes, {}, frames).outputs['out']
                for size in (509, 1021):
                    parts = [b.outputs['out'] for b in keyboard.audio_blocks(
                        notes, {}, frames, BlockOptions(size))]
                    np.testing.assert_array_equal(np.concatenate(parts), expected)
                state = keyboard.block_state(notes, frames)
                keyboard.release_block_state(state)
                self.assertFalse(state)

    def test_round_trip_and_exact_polyphonic_blocks(self):
        candidate = self.candidate(self.profile)
        component = self.factory.create_audio_component(candidate)
        self.assertEqual(candidate.model, self.profile)
        self.assertTrue(candidate.runtime_identity[-1].endswith('-v2'))
        high = Note('treble', 100, 4800, 100, .61, 'key-100')
        notes = (self.note, high)
        frames = max(n.end_frame + component.tail_frames(n.pitch) for n in notes)
        whole = component.process(notes, {}, frames).outputs['out']
        state = component.block_state(tuple(reversed(notes)), frames)
        blocks = [component.process_block(notes, {}, AudioBlock(i, min(317, frames-i), frames), state).outputs['out']
                  for i in range(0, frames, 317)]
        np.testing.assert_array_equal(np.concatenate(blocks), whole)
        with self.assertRaisesRegex(ValueError, 'truncates'):
            component.block_state(notes, frames-1)

    def test_finite_hammer_force_spectrum(self):
        duration = .001
        times = np.linspace(-duration/2, duration/2, 20001)
        pulse = (1 + np.cos(2 * np.pi * times / duration)) / duration
        for hz in (300, 1000, 1700, 2700):
            samples = pulse * np.cos(2 * np.pi * hz * times)
            expected = abs(np.sum((samples[:-1] + samples[1:]) / 2) * (times[1] - times[0]))
            self.assertAlmostEqual(CoupledStruckStringKeyboard.force_weight('raised-cosine', hz, duration),
                                   expected, places=8)
        mechanics = replace(self.profile.mechanics, contact_law='raised-cosine')
        candidate = self.candidate(replace(self.profile, mechanics=mechanics))
        self.assertEqual(candidate.model.mechanics.contact_law, 'raised-cosine')

    def test_soundboard_matches_independent_causal_convolution(self):
        wet = self.factory.create_audio_component(self.candidate(self.profile))
        m = self.profile.mechanics
        dry = self.factory.create_audio_component(self.candidate(replace(self.profile, mechanics=replace(m, soundboard_mix=0.))))
        dry_frames = self.note.end_frame + dry.tail_frames(self.note.pitch)
        frames = self.note.end_frame + wet.tail_frames(self.note.pitch)
        excitation = dry.process((self.note,), {}, dry_frames).outputs['out']
        impulse = wet._board_kernel()
        expected = convolve(excitation, impulse, method='direct')
        expected[:len(excitation)] += (1-m.soundboard_mix)*excitation
        rendered = wet.process((self.note,), {}, frames).outputs['out']
        np.testing.assert_allclose(rendered, expected, atol=2e-16, rtol=1e-12)
        self.assertGreater(np.max(np.abs(rendered[dry_frames:])), 0)

    def test_key_up_damper_differs_from_undamped_string(self):
        m = replace(self.profile.mechanics, soundboard_mix=0., release_noise_gain=0.)
        undamped = self.factory.create_audio_component(self.candidate(replace(self.profile,mechanics=replace(m,undamped_from_pitch=0))))
        damped = self.factory.create_audio_component(self.candidate(replace(self.profile,mechanics=m)))
        frames = self.note.end_frame + damped.tail_frames(self.note.pitch)
        a,b = (renderer.process((self.note,),{},frames).outputs['out'] for renderer in (damped,undamped))
        np.testing.assert_array_equal(a[:self.note.end_frame], b[:self.note.end_frame])
        self.assertLess(np.linalg.norm(a[self.note.end_frame:]), np.linalg.norm(b[self.note.end_frame:]))
