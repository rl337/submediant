"""Parallel short-bore returns. See the apex motion study for credits and limits."""
from dataclasses import dataclass
from math import atan, cos, exp, isfinite, pi, sin, sqrt, tan, tau

import numpy as np
from pyiv import Config
from scipy.optimize import brentq

from .component_model import require


@dataclass(frozen=True)
class ApexBore:
    main_m: float
    tip_m: float
    vent_position_m: float
    effective_vent_m: float
    speed_m_s: float

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in vars(self).values())
                and self.vent_position_m < self.main_m, 'Invalid branch geometry')


class ApexModes:
    """Pressure release at both ends with a lumped vent to atmosphere."""

    def phase(self, distance_m: float, wave_number: float, *, lumped: bool):
        x = wave_number*distance_m
        return atan(x) if lumped else x

    def pole(self, bore: ApexBore, low_hz: float, high_hz: float, *, lumped: bool):
        require(0 < low_hz < high_hz < np.inf, 'Invalid pole bracket')

        def pressure(hz):
            k = tau*hz/bore.speed_m_s
            # Advance a unit flow from the virtual open end to the vent.
            left = k*bore.vent_position_m+self.phase(bore.tip_m, k, lumped=lumped)
            right = k*(bore.main_m-bore.vent_position_m)
            added = sin(left)/(k*bore.effective_vent_m)
            return sin(left+right)+added*sin(right)

        return brentq(pressure, low_hz, high_hz)


@dataclass(frozen=True)
class ReedJunction:
    frequency_hz: float
    quality: float
    tip_m: float
    speed_m_s: float
    reed_hz: float
    end_lowpass_hz: float
    end_highpass_hz: float
    tip_lowpass_hz: float
    end_return: float
    tip_return: float

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in vars(self).values())
                and max(self.end_return, self.tip_return) <= 1., 'Invalid reed junction')


def _kernel(samples, stages):
    """Collapse repeated cubic interpolators for identical, stationary legs."""
    require(isfinite(samples) and samples >= 2., 'Invalid delay')
    u = samples % 1
    weights = np.array([-.5*u*(1-u)**2, 1+u*u*(1.5*u-2.5),
                        .5*u*(1+4*u-3*u*u), -.5*u*u*(1-u)])
    kernel = np.ones(1)
    for _ in range(stages):
        kernel = np.convolve(kernel, weights)
    # On the main bore two of the four legs read after writing.
    offset = stages*(int(samples)-1)-stages//2
    return offset, kernel[::-1]


class ParallelReed:
    """First-register reed pressure with prescribed normalized mouth and opening."""

    def pressure(self, neck: ReedJunction, mouth, aperture, rate_hz: int):
        source, inlet = np.asarray(mouth, float), np.asarray(aperture, float)
        require(source.ndim == 1 and source.size and source.shape == inlet.shape
                and np.isfinite(source).all() and ((inlet >= 0) & np.isfinite(inlet)).all()
                and type(rate_hz) is int and rate_hz > 2*max(
                    neck.frequency_hz, neck.end_lowpass_hz, neck.end_highpass_hz,
                    neck.tip_lowpass_hz, neck.reed_hz), 'Invalid junction input')
        w = tau*neck.frequency_hz/rate_hz
        lp, hp, tip = [exp(-tau*f/rate_hz) for f in
                       (neck.end_lowpass_hz, neck.end_highpass_hz, neck.tip_lowpass_hz)]
        phase = pi/2-w/2-sum(atan(a*sin(w)/(1-a*cos(w))) for a in (lp, hp, tip))
        apex = 2*neck.tip_m*rate_hz/neck.speed_m_s
        delay_a, kernel_a = _kernel(apex, 1)
        delay_b, kernel_b = _kernel((rate_hz/neck.frequency_hz+phase/w-apex)/4, 4)
        # Bilinear transform of a damped oscillator. The input pressure
        # difference from the preceding tick sets the blade displacement.
        t = tan(pi*neck.reed_hz/rate_hz)
        scale = 1/(1+t/neck.quality+t*t)
        gain, a, b = t*t*scale, 2*(1-t*t)*scale, (t/neck.quality-1-t*t)*scale
        pressure = np.empty_like(source)
        delay_a, delay_b = min(len(source), delay_a), min(len(source), delay_b)
        pad = max(len(kernel_a)+delay_a, len(kernel_b)+delay_b)
        short = np.zeros(len(source)+pad)
        long = np.zeros_like(short)
        y = z = u = v = h = l = r = 0.
        for i, breath in enumerate(source):
            end_a, end_b = i+pad-delay_a+1, i+pad-delay_b+1
            h = h*tip+(1-tip)*(kernel_a @ short[end_a-len(kernel_a):end_a])
            low = l*lp+(1-lp)*(kernel_b @ long[end_b-len(kernel_b):end_b])
            r = r*hp+.5*(1+hp)*(low-l)
            l = low
            incoming_a, incoming_b = -neck.tip_return*h, -neck.end_return*r
            conductance = inlet[i]*max(0., 1-y)
            difference = breath-incoming_a-incoming_b
            # Solve for the square root of the pressure drop across the slit.
            quarter = conductance/4
            root = sqrt(abs(difference)+quarter**2)-quarter
            drop = root*root if difference >= 0 else -root*root
            pressure[i] = breath-drop
            short[i+pad] = pressure[i]-incoming_a
            long[i+pad] = pressure[i]-incoming_b
            y, z = gain*(drop+2*u+v)+a*y+b*z, y
            u, v = drop, u
        require(np.isfinite(pressure).all(), 'Unresolved junction pressure')
        return pressure


class ApexMotionConfig(Config):
    def get_apex_modes_class(self): return ApexModes
    def get_parallel_reed_class(self): return ParallelReed

    def configure(self):
        super().configure()
        self.register(ApexModes, self.get_apex_modes_class(), singleton=True)
        self.register(ParallelReed, self.get_parallel_reed_class(), singleton=True)
