"""Pedal timing, selective capture and deterministic piano receiver behavior."""
from dataclasses import replace
import unittest

import numpy as np

from submediant.audio_component import AudioBlock
from submediant.performance_model import Note
from submediant.piano_action import PianoPedal, damper_contact
from submediant.struck_string_keyboard import PianoAction
import test_struck_string_keyboard_mechanics as mechanics_tests


class PianoActionTests(unittest.TestCase):
    def setUp(self):
        case = mechanics_tests.KeyboardMechanicsTests()
        case.setUp()
        self.factory = case.factory
        self.profile = replace(case.profile, action=PianoAction())
        self.candidate = case.candidate(self.profile)
        self.strike = Note('strike', 3000, 3600, 45, .9, 'key-45')
        self.held = Note('silent', 1000, 11000, 57, 0., 'key-57')
        self.frames = 63000

    def render(self, pedals=(), extra=()):
        keyboard = self.factory.create_audio_component(self.candidate, piano_pedals=pedals)
        return keyboard.process((self.strike, *extra), {}, self.frames)

    @staticmethod
    def pair(name, start, stop=12000):
        return (PianoPedal(start,name,True), PianoPedal(stop,name,False))

    def test_silent_holds_and_sostenuto_capture_only_prior_keys(self):
        quiet = self.factory.create_audio_component(self.candidate).process((self.held,), {}, self.frames)
        self.assertFalse(np.any(quiet.outputs['out']))
        baseline = self.render()
        held = self.render(extra=(self.held,))
        sympathetic = held.internal['sympathetic']
        self.assertFalse(np.any(sympathetic[:self.strike.start_frame]))
        self.assertGreater(np.linalg.norm(sympathetic), np.linalg.norm(baseline.internal['sympathetic']))
        short_held = replace(self.held,duration_frames=1500)
        captured = self.render(self.pair('sostenuto', 2000), (short_held,))
        np.testing.assert_array_equal(held.outputs['out'], captured.outputs['out'])
        unlatched = self.render(self.pair('sostenuto', 500), (short_held,))
        np.testing.assert_array_equal(baseline.outputs['out'], unlatched.outputs['out'])

    def test_sustain_extends_struck_signal_and_una_corda_changes_attack(self):
        base = self.render()
        sustained = self.render(self.pair('sustain', 2000))
        output = lambda result: result.outputs['out'] - result.internal['sympathetic']
        tail = slice(10000,11500)
        self.assertGreater(np.linalg.norm(output(sustained)[tail]), 10*np.linalg.norm(output(base)[tail]))
        self.assertLess(np.linalg.norm(output(sustained)[14500:16000]), np.linalg.norm(output(sustained)[tail]))
        soft = self.render(self.pair('una-corda', 2000))
        attack = slice(3000,4500)
        self.assertLess(np.linalg.norm(output(soft)[attack]),np.linalg.norm(output(base)[attack]))

    def test_damper_contact_softens_release_with_identical_attack(self):
        legacy=self.render()
        config=replace(self.profile,action=replace(self.profile.action,damper_close_frames=2400))
        edited=mechanics_tests.KeyboardMechanicsTests()
        edited.setUp()
        candidate=edited.candidate(config)
        soft=self.factory.create_audio_component(candidate).process((self.strike,),{},self.frames)
        # Bridge radiation is padded by FFT roundoff before key-up.
        a,b=(r.outputs['out'] for r in (legacy,soft))
        np.testing.assert_allclose(a[:self.strike.end_frame],b[:self.strike.end_frame],atol=1e-15)
        release=slice(self.strike.end_frame+600,self.strike.end_frame+1500)
        self.assertGreater(np.linalg.norm(b[release]),np.linalg.norm(a[release]))
        contact=damper_contact(2401,2400)
        self.assertEqual((contact[0],contact[-1]),(0.,1.))
        self.assertTrue(np.all(np.diff(contact)>=0))

    def test_blocks_and_invalid_pedal_schedules(self):
        notes = (self.strike, self.held)
        keyboard = self.factory.create_audio_component(self.candidate, piano_pedals=self.pair('sustain', 2000))
        state = keyboard.block_state(notes, self.frames)
        whole = keyboard.process(notes, {}, self.frames)
        blocks = [keyboard.process_block(notes, {}, AudioBlock(start,min(499,self.frames-start),self.frames),state)
                  for start in range(0,self.frames,499)]
        for group,name in (('outputs','out'),('internal','sympathetic')):
            np.testing.assert_array_equal(getattr(whole,group)[name],
                                          np.concatenate([getattr(block,group)[name] for block in blocks]))
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            self.render((PianoPedal(2000,'sustain',True),PianoPedal(2000,'sustain',False)))
        with self.assertRaisesRegex(ValueError, 'redundant'):
            self.render((PianoPedal(2000,'sustain',False),))
