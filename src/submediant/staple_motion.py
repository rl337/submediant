"""Dynamic closing reed driving a static stepped bore. See the staple motion study."""
from dataclasses import dataclass
from math import cos, exp, isfinite, pi, sin, sqrt, tanh, tau

import numpy as np
from pyiv import Config
from scipy.signal import lfilter

from .component_model import integer, require
from .wind_acoustics import Cylinder


@dataclass(frozen=True)
class BellPipe:
    segments: tuple[Cylinder, ...]
    speed_m_s: float
    wall_scale: float
    reference_hz: float

    def __post_init__(self):
        require(self.segments and all(isinstance(t, Cylinder) for t in self.segments)
                and 0 < self.speed_m_s < np.inf and 0 <= self.wall_scale < np.inf
                and 0 < self.reference_hz < 4000, 'Invalid stepped pipe')


@dataclass(frozen=True)
class Blade:
    frequency_hz: float
    quality: float
    closure_start: float
    inlet_radius_m: float
    missing_tip_m: float
    loss: float

    def __post_init__(self):
        require(all(isfinite(v) for v in vars(self).values())
                and min(self.frequency_hz, self.quality, self.inlet_radius_m) > 0
                and 0 <= self.closure_start < 1 and self.missing_tip_m >= 0
                and self.loss >= 0, 'Invalid reed geometry or staple loss')


def _shelf(z, clock, low, high, a, b):
    """Stable causal one-pole filter interpolating two magnitude constraints."""
    x, y = sin(pi*low/clock)**2, sin(pi*high/clock)**2
    require(b*b*y > a*a*x, 'Unrealizable one-pole constraints')
    tilt = (a*a-b*b)/(a*a*x-b*b*y)
    require(tilt <= 0, 'Expected low-pass response')
    pole = (sqrt(1-tilt)-1)/(sqrt(1-tilt)+1)
    return a*abs(1-pole*np.exp(-1j*tau*low/clock))/(1-pole*z)


class BellTransfer:
    """Eliminate the junction pressures in the frequency domain."""

    def impulses(self, pipe: BellPipe, clock: int, size: int):
        integer(clock, 8001, 768000, 'pipe clock')
        integer(size, 1, 16384, 'impulse length')
        # Resolve the passive tail on a longer grid even for short attacks.
        n = max(32768, 1 << (4*size-1).bit_length())
        z = np.exp(-1j*tau*np.arange(n//2+1)/n)
        mouth = pipe.segments[-1].radius_m
        scale = pipe.speed_m_s/(tau*mouth)
        require(.7*scale < clock/2, 'Unresolved bell load')
        back = -_shelf(z, clock, .25*scale, .7*scale, 1-.25**2/2, 1-.7**2/2)
        flow = 1-back
        previous = None
        for section in reversed(pipe.segments):
            r = section.radius_m
            length = section.length_m
            if previous is None:
                length += .6133*r
            else:
                reflection = (r*r-previous**2)/(r*r+previous**2)
                denominator = 1+reflection*back
                flow *= (1+reflection)/denominator
                back = (reflection+back)/denominator
            delay = length*clock/pipe.speed_m_s
            require(delay >= 2 and delay < n/2, 'Unresolved segment delay')
            frames = int(delay)
            f = delay-frames
            # Four Lagrange taps about the nominal propagation time.
            weights = (-f*(1-f)*(2-f)/6, (1+f)*(1-f)*(2-f)/2,
                       (1+f)*f*(2-f)/2, -(1+f)*f*(1-f)/6)
            path = z**(frames-1)*np.polynomial.polynomial.polyval(z, weights)
            loss = -3e-5*length*pipe.wall_scale/r
            path *= _shelf(z, clock, pipe.reference_hz, 4000.,
                           exp(loss*sqrt(pipe.reference_hz)), exp(loss*sqrt(4000)))
            flow *= path
            back *= path**2
            previous = r
        return np.fft.irfft(back)[:size], np.fft.irfft(flow)[:size]


class StapleMotion:
    def __init__(self, transfer: BellTransfer):
        self.transfer = transfer

    def radiated(self, pipe: BellPipe, blade: Blade, clock: int, breath, width, reference_width: float):
        """Dimensionless pressure drive and opening. Return differentiated outlet flow."""
        gamma, opening = np.asarray(breath, float), np.asarray(width, float)
        require(gamma.ndim == 1 and gamma.shape == opening.shape and np.isfinite(gamma).all()
                and ((opening >= 0) & np.isfinite(opening)).all()
                and 0 < reference_width < np.inf and blade.frequency_hz < .45*clock,
                'Invalid pressure or opening history')
        back, outlet = self.transfer.impulses(pipe, clock, len(gamma))
        area = (pipe.segments[0].radius_m/blade.inlet_radius_m)**2
        storage = 2*clock*blade.missing_tip_m/(3*pipe.speed_m_s)
        conductance = storage+area
        w = tau*blade.frequency_hz/clock
        damping = sin(w)/(2*blade.quality)
        gain = (.5-.5*cos(w))/(1+damping)
        feedback = 2*cos(w)/(1+damping)
        memory = (damping-1)/(1+damping)
        launched = np.zeros_like(gamma)
        a = b = motion = pressure = capacitor = 0.
        for i, supply in enumerate(gamma):
            wave = back[1:i+1]@launched[:i][::-1]
            travel = motion
            if travel > blade.closure_start:
                span = 1-blade.closure_start
                travel = blade.closure_start+span*tanh((travel-blade.closure_start)/span)
            aperture = opening[i]*(1-travel)
            aperture /= sqrt(1+blade.loss*aperture**2)
            source = 2*area*wave+storage*pressure+capacitor
            available = supply*conductance-source
            # Rationalized root of the pressure-flow quadratic.
            flow = 0. if aperture == 0 else 2*aperture*available/(
                aperture+sqrt(aperture**2+4*conductance*abs(available)))
            next_pressure = (source+flow)/conductance
            capacitor = storage*(next_pressure-pressure)-capacitor
            pressure = next_pressure
            launched[i] = pressure-wave
            # Transposed biquad driven by the current pressure drop for the next frame.
            x = gain*(supply-pressure)
            motion = x+a
            a, b = 2*x+feedback*motion+b, x+memory*motion
        bell = np.convolve(launched, outlet)[:len(gamma)]*(pipe.segments[-1].radius_m/blade.inlet_radius_m)**2
        velocity = np.diff(bell, prepend=0.)*(opening/reference_width)**2
        require(np.isfinite(velocity).all(), 'Divergent pressure response')
        return lfilter([1., -1.], [1., -exp(-tau*20/clock)], velocity)


class StapleMotionConfig(Config):
    def get_bell_transfer_class(self): return BellTransfer
    def get_staple_motion_class(self): return StapleMotion

    def configure(self):
        super().configure()
        self.register(BellTransfer, self.get_bell_transfer_class(), singleton=True)
        self.register(StapleMotion, self.get_staple_motion_class(), singleton=True)
