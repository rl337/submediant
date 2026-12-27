"""Offline pressure interpolation and time-aligned sensor measurements."""
from dataclasses import dataclass

import numpy as np

from .component_model import require
from .piano_ports import PianoPortsConfig


class AngularField:
    """Second-order angular interpolation at one frequency and common radius."""

    @staticmethod
    def _basis(points):
        a = np.asarray(points, float)
        require(a.ndim == 2 and a.shape[1] == 3 and len(a)
                and np.allclose(np.linalg.norm(a, axis=1), 1., rtol=0, atol=1e-8),
                'Expected unit directions')
        x, y, z = a.T
        # z² is redundant on the sphere. Use independent trace-free quadratics.
        return np.column_stack((np.ones(len(x)), x, y, z, x*y, x*z, y*z, x*x-y*y, 3*z*z-1))

    def predict(self, directions, pressure, targets):
        basis = self._basis(directions)
        p = np.asarray(pressure, complex)
        require(p.shape == (len(basis),) and np.isfinite(p).all(), 'Invalid pressure')
        coefficients, _, rank, _ = np.linalg.lstsq(basis, p, rcond=1e-10)
        require(rank == basis.shape[1], 'Insufficient angular coverage')
        return self._basis(targets) @ coefficients


@dataclass(frozen=True)
class StrikeReading:
    frame: int
    velocity_db: float
    left_db: float
    right_db: float


class StrikePower:
    """Compare channel powers at one force landmark, given motion from rest."""

    def measure(self, force_n, acceleration_m_s2, left_pa, right_pa, rate_hz: int,
                width_frames: int, late_frames: int) -> StrikeReading:
        taps = np.asarray((force_n, acceleration_m_s2, left_pa, right_pa), float)
        require(taps.ndim == 2 and taps.size and np.isfinite(taps).all()
                and all(type(x) is int and x > 0 for x in (rate_hz, width_frames, late_frames))
                and late_frames >= width_frames, 'Invalid strike or windows')
        force, acceleration, left, right = taps
        frame = int(np.argmax(force))
        require(force[frame] > 0 and np.count_nonzero(force == force[frame]) == 1
                and frame+late_frames+width_frames <= len(force), 'Missing unique strike or tail')
        velocity = np.cumsum(acceleration)/rate_hz

        def delta(channel):
            power = [np.mean(channel[i:i+width_frames]**2) for i in (frame, frame+late_frames)]
            require(np.isfinite(power).all() and min(power) > 0, 'Unresolved power')
            return float(10*(np.log10(power[1])-np.log10(power[0])))

        return StrikeReading(frame, delta(velocity), delta(left), delta(right))


class ArrayPortsConfig(PianoPortsConfig):
    def get_angular_field_class(self): return AngularField
    def get_strike_power_class(self): return StrikePower

    def configure(self):
        super().configure()
        self.register(AngularField, self.get_angular_field_class(), singleton=True)
        self.register(StrikePower, self.get_strike_power_class(), singleton=True)
