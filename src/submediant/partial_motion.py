"""First-partial anchored string motion and matched-band residual diagnostics."""
from dataclasses import dataclass
from math import pi

import numpy as np
from pyiv import Config
from scipy.signal.windows import blackmanharris

from .component_model import require


@dataclass(frozen=True)
class PartialTrack:
    initial_hz: float
    cents_per_second: float
    decay_per_second: float


class StretchedPartials:
    """Convert between measured first partial and a flexible-string frequency."""
    def frequencies(self, first_hz: float, stiffness: float, count: int):
        require(np.isfinite([first_hz, stiffness]).all() and first_hz > 0
                and stiffness >= 0 and type(count) is int and count > 0, 'Invalid stiff string')
        n = np.arange(1, count+1, dtype=float)
        return first_hz*n*np.sqrt((1+stiffness*n*n)/(1+stiffness))

    def estimate(self, measured_hz):
        f = np.asarray(measured_hz, float)
        require(f.ndim == 1 and f.size >= 2 and np.isfinite(f).all()
                and f[0] > 0 and np.all(np.diff(f) > 0), 'Expected ordered partials')
        n = np.arange(2, f.size+1, dtype=float)
        x = n*n-1
        # Squared normalized detuning is linear in B/(1+B).
        slope = x @ ((f[1:]/(f[0]*n))**2-1)/(x @ x)
        require(0 <= slope < 1, 'Not a nonnegative finite stretch')
        return float(slope/(1-slope))


class PartialBank:
    def __init__(self, tuning: StretchedPartials):
        self.tuning = tuning

    def render(self, first_hz: float, stiffness: float, drift_cents_s: float,
               amplitudes, rate_hz: int):
        """Cosine bank with phase accumulated through each local sample."""
        amp = np.asarray(amplitudes, float)
        require(amp.ndim == 2 and amp.size and np.isfinite(amp).all()
                and np.isfinite(drift_cents_s) and type(rate_hz) is int and rate_hz > 0,
                'Invalid amplitude grid or rate')
        frequencies = self.tuning.frequencies(first_hz, stiffness, amp.shape[1])
        t = np.arange(len(amp))/rate_hz
        grid = np.exp2(t[:, None]*drift_cents_s/1200)*frequencies
        require(np.isfinite(grid).all() and np.all(grid > 0), 'Invalid drift')
        phase = np.cumsum(grid*(2*pi/rate_hz), axis=0)
        return (np.where(grid < rate_hz/2, amp, 0.)*np.cos(phase)).sum(axis=1)


class PartialTracker:
    """Local slow exponential decay and linear-in-Hz chirp approximation."""
    def measure(self, signal, rate_hz: int, nominal_hz: float, count: int,
                centers_s, width_s: float) -> tuple[PartialTrack, ...]:
        y = np.asarray(signal, float)
        centers = np.asarray(centers_s, float)
        require(y.ndim == 1 and y.size and np.isfinite(y).all() and type(rate_hz) is int
                and rate_hz > 0 and type(count) is int and count > 0
                and 0 < nominal_hz*count < rate_hz/2 and 0 < width_s <= len(y)/rate_hz
                and centers.ndim == 1 and len(centers) >= 3 and np.isfinite(centers).all()
                and centers[0] >= width_s/2 and centers[-1]+width_s/2 <= len(y)/rate_hz,
                'Invalid partial analysis grid')
        mid = np.rint(centers*rate_hz).astype(int)
        radius = round(width_s*rate_hz/2)
        require(radius >= 4 and np.all(np.diff(mid) > 0) and mid[0] >= radius
                and mid[-1]+radius < len(y), 'Incomplete phase windows')
        time = mid/rate_hz
        x = time-time.mean()
        offsets = np.arange(-radius, radius+1)
        frames = y[mid[:, None]+offsets]*blackmanharris(len(offsets))
        magnitude = abs(np.fft.rfft(y*np.hanning(len(y))))
        bins = np.fft.rfftfreq(len(y), 1/rate_hz)
        tracks = []
        for n in range(1, count+1):
            # Non-overlapping search neighborhoods use only the nominal pitch.
            candidates = np.flatnonzero(abs(bins-n*nominal_hz) < .45*nominal_hz)
            require(candidates.size, 'Unresolved band')
            carrier = bins[candidates[np.argmax(magnitude[candidates])]]
            values = frames @ np.exp(-2j*pi*carrier*offsets/rate_hz)
            values *= np.exp(-2j*pi*carrier*time)
            require(np.min(abs(values)) > 1e-12, 'Silent phase window')
            phase = np.unwrap(np.angle(values))/(2*pi)
            quadratic, linear, _ = np.polyfit(x, phase, 2)
            center_hz = carrier+linear
            rate = 2*quadratic
            require(center_hz > 0 and max(abs(linear+rate*x))*max(np.diff(time)) < .5,
                    'Unresolved phase advance')
            decay = -np.polyfit(x, np.log(abs(values)), 1)[0]
            tracks.append(PartialTrack(float(center_hz-rate*time.mean()),
                                       float(1200*rate/(center_hz*np.log(2))), float(decay)))
        return tuple(tracks)


class ResidualFit:
    """Least squares against aligned basis signals with no intercept or time shift."""
    def project(self, target, candidate, components):
        y, x, basis = (np.asarray(v, float) for v in (target, candidate, components))
        require(y.ndim == 1 and y.shape == x.shape and basis.ndim == 2
                and basis.shape[1] == y.size and 0 < len(basis) < y.size
                and all(np.isfinite(v).all() for v in (y, x, basis)), 'Mismatched observations')
        gains, _, rank, _ = np.linalg.lstsq(basis.T, y-x, rcond=None)
        require(rank == len(basis), 'Dependent residual basis')
        return gains, x+gains @ basis


class BridgePickup:
    def force(self, vertical_n, sideways_n, axial_n, sideways_gain: float):
        forces = np.asarray((vertical_n, sideways_n, axial_n), float)
        require(forces.ndim == 2 and forces.shape[1] and np.isfinite(forces).all()
                and 0 <= sideways_gain <= 1, 'Invalid bridge force or sensitivity')
        return forces[0]+forces[2]+sideways_gain*forces[1]


class PartialMotionConfig(Config):
    def get_stretched_partials_class(self): return StretchedPartials
    def get_partial_bank_class(self): return PartialBank
    def get_partial_tracker_class(self): return PartialTracker
    def get_residual_fit_class(self): return ResidualFit
    def get_bridge_pickup_class(self): return BridgePickup

    def configure(self):
        super().configure()
        self.register(StretchedPartials, self.get_stretched_partials_class(), singleton=True)
        self.register(PartialBank, self.get_partial_bank_class(), singleton=True)
        self.register(PartialTracker, self.get_partial_tracker_class(), singleton=True)
        self.register(ResidualFit, self.get_residual_fit_class(), singleton=True)
        self.register(BridgePickup, self.get_bridge_pickup_class(), singleton=True)
