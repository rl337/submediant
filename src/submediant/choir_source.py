"""Glottal flow, section resonance and enveloped operator observations.

See the choir source study for Pajupilli, Dexed and Android FM attribution.
"""
from dataclasses import dataclass
from math import atan, isfinite, pi, sqrt, tan

import numpy as np

from .component_model import integer, require
from .feedback import FeedbackConfig, OperatorPair, OperatorState, PhaseVoice


@dataclass(frozen=True)
class PulseReading:
    period_frames: int
    gain: float
    residual_fraction: float


class FlowCycles:
    """Measure complete cycles with a raised cosine opening and closed tail."""

    def measure(self, flow) -> tuple[PulseReading, ...]:
        values = np.asarray(flow, float)
        require(values.ndim == 1 and values.size and np.isfinite(values).all()
                and values[0] > 0 and values[-1] == 0 and (values >= 0).all(),
                'Expected complete nonnegative flow cycles')
        changes = np.flatnonzero(np.diff(values > 0))+1
        starts = np.r_[0, changes[1::2], values.size]
        readings = []
        for start, close, end in zip(starts[:-1], changes[::2], starts[1:], strict=True):
            pulse = values[start:close]
            require(pulse.size >= 4, 'Unresolved open phase')
            shape = .5-.5*np.cos(2*pi*(np.arange(pulse.size)+.5)/pulse.size)
            gain = (pulse @ shape)/(shape @ shape)
            fit = gain*shape
            residual = np.linalg.norm(pulse-fit)/np.linalg.norm(fit)
            readings.append(PulseReading(int(end-start), float(gain), float(residual)))
        return tuple(readings)


@dataclass(frozen=True)
class SplitTract:
    """Equal-length cylindrical halves, given front area relative to rear."""
    length_m: float
    area_ratio: float

    def __post_init__(self):
        require(all(0 < a < float('inf') for a in (self.length_m, self.area_ratio)),
                'Invalid tube dimensions')

    @property
    def first_hz(self) -> float:
        return 343*atan(sqrt(self.area_ratio))/(pi*self.length_m)


class JawAdjustment:
    """Aim near the second harmonic or open toward the fundamental."""

    def move(self, tract: SplitTract, fundamental_hz: float, *, second: bool) -> SplitTract:
        target = fundamental_hz*(2 if second else 1.03)
        require(type(second) is bool and 0 < target < 343/(2*tract.length_m),
                'Target outside the first resonance branch')
        wanted = tan(pi*tract.length_m*target/343)**2
        area = tract.area_ratio
        if second:
            if .8*area <= wanted <= 1.2*area:
                area = wanted
        else:
            area = min(1.5*area, max(wanted, area))
        return SplitTract(tract.length_m, area)


class CarrierEnvelope:
    """Linear attack on the carrier, independent of the modulation clock."""

    def __init__(self, pair: OperatorPair):
        self.pair = pair

    def render(self, voice: PhaseVoice, state: OperatorState, frames: int,
               attack_frames: int, peak: float):
        integer(attack_frames, 1, 100000000, 'carrier attack')
        require(isfinite(peak) and peak >= 0, 'Invalid carrier gain')
        first = state.elapsed
        wave = np.fromiter(self.pair.stream(voice, state, frames), float)
        gain = np.minimum(1., (first+1+np.arange(wave.size))/attack_frames)
        return wave*peak*gain


class ChoirSourceConfig(FeedbackConfig):
    def get_flow_cycles_class(self): return FlowCycles
    def get_jaw_adjustment_class(self): return JawAdjustment
    def get_carrier_envelope_class(self): return CarrierEnvelope

    def configure(self):
        super().configure()
        self.register(FlowCycles, self.get_flow_cycles_class(), singleton=True)
        self.register(JawAdjustment, self.get_jaw_adjustment_class(), singleton=True)
        self.register(CarrierEnvelope, self.get_carrier_envelope_class(), singleton=True)
