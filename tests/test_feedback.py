"""Exercise feedback state in isolation and demonstrate that substitutions matter."""
import unittest
from dataclasses import replace
from math import sin, tau

from pyiv import get_injector

from submediant.feedback import FeedbackConfig, OperatorPair, OperatorState, PhaseVoice


class FeedbackTests(unittest.TestCase):
    def test_two_independent_streams_share_one_provider(self):
        pair = get_injector(FeedbackConfig()).inject(OperatorPair)
        voice = PhaseVoice(.125, .25, .5, .125, .25, 2)
        a, b = OperatorState(), OperatorState()
        self.assertEqual(list(pair.stream(voice, a, 1)), [0.])
        self.assertEqual(b, OperatorState())
        self.assertAlmostEqual(next(pair.stream(voice, a, 1)), sin(tau*(.125+.25)))
        # The third sample depends on the newest modulator output.
        modulation = .1875*sin(tau*(.5+.25*.25))
        self.assertAlmostEqual(next(pair.stream(voice, a, 1)), sin(tau*(.25+modulation)))
        self.assertEqual((a.older, a.recent), (.25, modulation))
        with self.assertRaises(ValueError):
            replace(voice, ramp_frames=0)
        with self.assertRaises(ValueError):
            replace(voice, feedback_cycles=float('nan'))

    def test_faulty_providers_fail_their_respective_stages(self):
        from acceptance.catalog import read_stories
        from acceptance.config import AcceptanceConfig, new_runner

        class Cleared(OperatorPair):
            def stream(self, voice, state, frames):
                state.older = state.recent = 0.
                return super().stream(voice, state, frames)

        class AlwaysSmooth(OperatorPair):
            def stream(self, voice, state, frames):
                return super().stream(replace(voice, interpolate=True), state, frames)

        class Reversed(OperatorPair):
            # Inverting the feedback wave preserves both power ratio and partition invariance.
            def stream(self, voice, state, frames):
                for sample in super().stream(voice, state, frames):
                    yield -sample if voice.feedback_cycles else sample

        class InvalidReset(OperatorPair):
            def retrigger(self, state, reset):
                if reset:
                    state.carrier = float("nan")

        class NeverReset(OperatorPair):
            def retrigger(self, state, reset):
                pass

        stories = {story.id: story for story in read_stories()}
        for provider, story, metric in (
                (Cleared, "taloneth_partitioned_tone", "paths"),
                (AlwaysSmooth, "taloneth_partitioned_tone", "held_microdb"),
                (Reversed, "taloneth_partitioned_tone", "feedback_error"),
                (InvalidReset, "taloneth_phase_retrigger", "phase_error"),
                (NeverReset, "taloneth_phase_retrigger", "phase_error")):
            class Broken(AcceptanceConfig):
                def get_operator_pair_class(self): return provider

            with self.subTest(provider=provider), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Broken).run(stories[story])
