"""Opt-in Q30 modal execution and physical-parameter authoring.

Only pinned wire coefficients determine execution. Floating-point lowering is
an authoring step, not a cross-platform coefficient-generation guarantee.
"""
from dataclasses import dataclass
import math

import numpy as np

from .song_model import ModalMode
from .wire_format import RATE, require

Q30 = 1 << 30


def trunc_zero(value, divisor):
    return value // divisor if value >= 0 else -((-value) // divisor)


def render_modal(samples, frames, modes):
    """Fresh state per invocation; sum full-precision modes before saturation."""
    excitation = samples.tolist()
    summed = [0] * frames
    for mode in modes:
        last = older = previous_input = 0
        for index in range(frames):
            state = trunc_zero(mode.a1_q30*last - mode.a2_q30*older
                               + mode.b1_q30*Q30*previous_input, Q30)
            summed[index] += state
            older, last = last, state
            previous_input = excitation[index] if index < len(excitation) else 0
    return np.asarray([max(-32768, min(32767, trunc_zero(s, Q30))) for s in summed], dtype=np.int32)


@dataclass(frozen=True)
class LoweredDampedMode:
    mode: ModalMode
    frequency_hz: float
    t60_seconds: float
    gain: float
    achieved_frequency_hz: float
    achieved_t60_seconds: float


def lower_damped_mode(frequency_hz, t60_seconds, gain=1.):
    """Lower gain*r**n*sin(omega*n), rounding coefficients to nearest/even.

    Requested and achieved pole parameters are returned as compiler provenance.
    Recipes serialize only the validated integer ``mode`` coefficients.
    """
    for value, label in ((frequency_hz, 'frequency'), (t60_seconds, 'T60'), (gain, 'gain')):
        require(type(value) in (int, float) and math.isfinite(value), f'Invalid modal {label}')
    require(0 < frequency_hz < RATE/2, 'Modal frequency must be below Nyquist and positive')
    require(t60_seconds > 0, 'Modal T60 must be positive')
    require(-2 <= gain <= 2, 'Modal gain must be between -2 and 2')
    # Divide after multiplying to avoid underflow of a very small positive T60.
    radius = math.exp((-math.log(1000)/RATE)/t60_seconds)
    omega = 2*math.pi*frequency_hz/RATE
    mode = ModalMode(round(2*radius*math.cos(omega)*Q30), round(radius*radius*Q30),
                     round(gain*radius*math.sin(omega)*Q30))
    require(mode.a2_q30 > 0, 'Modal decay cannot be represented in Q30')
    achieved_radius = math.sqrt(mode.a2_q30/Q30)
    cosine = mode.a1_q30/Q30/(2*achieved_radius)
    require(-1 < cosine < 1, 'Modal oscillation cannot be represented in Q30')
    return LoweredDampedMode(mode, frequency_hz, t60_seconds, gain,
                            math.acos(cosine)*RATE/(2*math.pi),
                            -math.log(1000)/(RATE*math.log(achieved_radius)))
