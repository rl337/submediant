"""Phase modulation with two-sample feedback and a separate triangular gain clock.

The averaged feedback path follows the operator 6 to 5 branch in Pajupilli
(066976b, fmsynth.cc, Apache-2.0). All phases and deviations are in cycles.
"""
from dataclasses import dataclass
from math import isfinite, sin, tau
from typing import Iterator

from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class PhaseVoice:
    """Oscillator increments per frame and modulator depth at each ramp end."""
    carrier_step: float
    modulator_step: float
    feedback_cycles: float
    gain_min: float
    gain_max: float
    ramp_frames: int
    interpolate: bool = True

    def __post_init__(self):
        require(all(isfinite(x) for x in (self.carrier_step, self.modulator_step,
                                          self.feedback_cycles, self.gain_min, self.gain_max))
                and 0 <= self.gain_min <= self.gain_max, "Invalid phase voice")
        require(type(self.ramp_frames) is int and self.ramp_frames > 0
                and type(self.interpolate) is bool, "Invalid gain clock")


@dataclass
class OperatorState:
    """One stream's next phases, two prior deviations and elapsed frame count."""
    carrier: float = 0.
    modulator: float = 0.
    older: float = 0.
    recent: float = 0.
    elapsed: int = 0
    gain: float = 0.


class OperatorPair:
    """Render any number of frames into a caller-owned stream, independent of host size."""
    implementation_id = "submediant.phase-feedback-v1"

    def retrigger(self, state: OperatorState, reset: bool):
        """Optionally synchronize oscillator phases, leaving depth and history intact."""
        if reset:
            state.carrier = state.modulator = 0.

    def stream(self, voice: PhaseVoice, state: OperatorState, frames: int) -> Iterator[float]:
        require(type(frames) is int and frames >= 0, "Invalid stream length")
        for _ in range(frames):
            ramp, tick = divmod(state.elapsed, voice.ramp_frames)
            fraction = (tick+1)/voice.ramp_frames if voice.interpolate else 1.
            if ramp % 2:
                fraction = 1.-fraction
            state.gain = voice.gain_min + fraction*(voice.gain_max-voice.gain_min)
            phase = state.modulator + voice.feedback_cycles*(state.older+state.recent)/2
            state.older, state.recent = state.recent, state.gain*sin(tau*phase)
            sample = sin(tau*(state.carrier+state.recent))
            state.carrier = (state.carrier+voice.carrier_step) % 1.
            state.modulator = (state.modulator+voice.modulator_step) % 1.
            state.elapsed += 1
            yield sample


class FeedbackConfig(Config):
    def get_operator_pair_class(self): return OperatorPair

    def configure(self):
        super().configure()
        self.register(OperatorPair, self.get_operator_pair_class(), singleton=True)
