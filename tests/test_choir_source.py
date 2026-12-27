import unittest
from dataclasses import replace

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.choir_source import (
    CarrierEnvelope, ChoirSourceConfig, FlowCycles, JawAdjustment, SplitTract,
)
from submediant.feedback import OperatorPair, OperatorState, PhaseVoice


class ChoirSourceTests(unittest.TestCase):
    def test_invalid_inputs(self):
        services = get_injector(ChoirSourceConfig())
        observer = services.inject(FlowCycles)
        for invalid in ([], [1, 0], [1, 2, 3, 4], [1, 2, -1, 0], [1, float('nan'), 1, 0]):
            with self.assertRaises(ValueError):
                observer.measure(invalid)
        with self.assertRaises(ValueError):
            SplitTract(.2, -1)
        with self.assertRaises(ValueError):
            services.inject(JawAdjustment).move(SplitTract(.2, 1), 500, second=True)
        with self.assertRaises(ValueError):
            services.inject(CarrierEnvelope).render(
                PhaseVoice(.01, .02, 0., 0., .2, 10), OperatorState(), 64, 0, .5)

    def test_adverse_stories(self):
        class Clean(FlowCycles):
            def measure(self, flow):
                return tuple(replace(p, residual_fraction=0.) for p in super().measure(flow))

        class Fixed(JawAdjustment):
            def move(self, tract, fundamental_hz, *, second):
                return tract

        class Normal(OperatorPair):
            def stream(self, voice, state, frames):
                return super().stream(replace(voice, feedback_cycles=1/16), state, frames)

        class Short(CarrierEnvelope):
            def render(self, voice, state, frames, attack_frames, peak):
                return super().render(voice, state, frames, 128, peak)

        class Adverse(AcceptanceConfig):
            def get_flow_cycles_class(self): return Clean
            def get_jaw_adjustment_class(self): return Fixed
            def get_operator_pair_class(self): return Normal
            def get_carrier_envelope_class(self): return Short

        stories = {s.id: s for s in read_stories()}
        for key in ('glottal_cycles', 'section_tuning', 'feedback_shift', 'carrier_attack'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Adverse).run(story)
