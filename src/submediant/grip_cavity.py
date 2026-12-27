"""Offline body probes. See luthier2-grip-cavity for Pajupilli and FM1 Fimba."""
from dataclasses import dataclass
from math import exp, pi, sqrt, tan, tau

import numpy as np
from pyiv import Config
from scipy.signal import bilinear, lfilter

from .component_model import require


class MovingGrip:
    """Integrate modal energy loss between signed contact participation samples."""

    def remaining(self, energy, start, end, seconds: float, loss_per_s: float):
        energy, a, b = (np.asarray(x, dtype=float) for x in (energy, start, end))
        require(energy.ndim == 1 and energy.size and energy.shape == a.shape == b.shape
                and np.isfinite(energy).all() and (energy >= 0).all()
                and (abs(a) <= 1).all() and (abs(b) <= 1).all()
                and 0 <= seconds < np.inf and 0 <= loss_per_s < np.inf, 'Invalid grip')
        # Integrate the square of a linear shape, including through a node.
        return energy*np.exp(-2*seconds*loss_per_s*(a*a+a*b+b*b)/3)


@dataclass(frozen=True)
class RoofCavity:
    roof_kg: float
    bare_hz: float
    roof_m2: float
    air_kg: float
    throat_m2: float
    volume_m3: float

    def __post_init__(self):
        require(all(0 < v < np.inf for v in (self.roof_kg, self.bare_hz, self.roof_m2,
                                             self.air_kg, self.throat_m2, self.volume_m3)),
                'Invalid roof or throat')


class VentedBlock:
    def frequencies(self, cavity: RoofCavity, bulk_pa: float):
        require(0 <= bulk_pa < np.inf, 'Invalid bulk modulus')
        if not bulk_pa:
            return np.array([cavity.bare_hz])
        # Mass-normalized energy of compression from signed volume displacement.
        stroke = np.array([cavity.roof_m2/sqrt(cavity.roof_kg),
                           -cavity.throat_m2/sqrt(cavity.air_kg)])
        stiffness = np.outer(stroke, stroke)*(bulk_pa/cavity.volume_m3)
        stiffness[0, 0] += (tau*cavity.bare_hz)**2
        return np.sqrt(np.linalg.eigvalsh(stiffness))/tau


@dataclass(frozen=True)
class TineBody:
    """Air center (zero for solid), structural (Hz, Q, gain), output and tone."""
    air_hz: float
    modes: tuple[tuple[float, float, float], ...]
    gain: float
    tone_hz: float


@dataclass(frozen=True)
class Opening:
    air_hz: float
    quality: float
    peak: float
    numerator: tuple[float, ...]
    denominator: tuple[float, ...]


def _section(rate, hz, quality, gain, *, lowpass=False):
    require(0 < hz < rate/2 and 0 < quality < np.inf and 0 <= gain < np.inf,
            'Invalid body mode or clock')
    w = 2*rate*tan(pi*hz/rate)
    numerator = [gain*w*w] if lowpass else [gain*w/quality, 0.]
    return bilinear(numerator, [1., w/quality, w*w], fs=rate)


class TineResponse:
    """Steady hand cover with independent air and radiation paths, from rest."""

    def opening(self, body: TineBody, cover: float, rate: int):
        require(0 <= cover <= 1 and 0 < rate < np.inf and 0 <= body.air_hz < rate/2,
                'Invalid cover, body or clock')
        if not body.air_hz:
            return Opening(0., 0., 0., (1.,), (1.,))
        # Empirical FM1 Box control law. Use prewarped analog transfer functions.
        area = 1-.9*cover
        cutoff = 400*2**(5.49*(1-cover)**1.5)
        b, a = _section(rate, cutoff, .707+1.5*cover, 1-.5*cover, lowpass=True)
        return Opening(body.air_hz*sqrt(area), 7*(1+.72*cover), 2.6*(.35+.65*area),
                       tuple(b), tuple(a))

    def render(self, body: TineBody, drive, rate: int, cover: float):
        port = self.opening(body, cover, rate)
        x = np.asarray(drive, dtype=float)
        require(x.ndim == 1 and x.size and np.isfinite(x).all() and 0 <= body.gain < np.inf
                and 0 <= body.tone_hz < rate/2, 'Invalid tine or tone')
        pole = exp(-tau*body.tone_hz/rate) if body.tone_hz else 0.
        y = lfilter([1-pole], [1., -pole], x)
        modes = body.modes
        if port.air_hz:
            modes = (*modes, (port.air_hz, port.quality, port.peak))
        for hz, quality, gain in modes:
            y += lfilter(*_section(rate, hz, quality, gain), x)
        return body.gain*lfilter(port.numerator, port.denominator, y)


class GripCavityConfig(Config):
    def get_moving_grip_class(self): return MovingGrip
    def get_vented_block_class(self): return VentedBlock
    def get_tine_response_class(self): return TineResponse

    def configure(self):
        super().configure()
        self.register(MovingGrip, self.get_moving_grip_class(), singleton=True)
        self.register(VentedBlock, self.get_vented_block_class(), singleton=True)
        self.register(TineResponse, self.get_tine_response_class(), singleton=True)
