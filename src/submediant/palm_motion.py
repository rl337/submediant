"""Offline hand contact. See the palm motion study for Tao grid conventions,
Pajupilli gesture motivation and Darbuka Plugin routing inspiration.
"""
from dataclasses import dataclass
from math import cos, floor, isfinite, sin, tau

import numpy as np
from pyiv import Config
from scipy.linalg import expm
from scipy.ndimage import convolve
from scipy.signal import lfilter

from .component_model import integer, require


class ContactPatch:
    """Extend missing corner readings by their nearest available neighbors."""

    def weights(self, x: float, y: float, available: tuple[bool, ...]):
        require(0 <= x <= 1 and 0 <= y <= 1 and len(available) == 4
                and all(type(b) is bool for b in available) and any(available),
                'Expected local coordinates and at least one active corner')
        raw = np.outer([1-y, y], [1-x, x]).ravel()
        active = np.flatnonzero(available)
        for i in np.flatnonzero(np.logical_not(available)):
            distance = np.array([int(i ^ j).bit_count() for j in active])
            nearest = active[distance == distance.min()]
            raw[nearest] += raw[i]/len(nearest)
            raw[i] = 0.
        return raw

    def sample(self, weights, velocity):
        return np.dot(weights, velocity)

    def distribute(self, weights, force):
        return force*np.asarray(weights)


class VibratingGrid:
    """Free lattice in tick units. A separate spatial kernel can spread a strike."""

    def __init__(self, patch: ContactPatch):
        self.patch = patch

    def strike(self, shape: tuple[int, int], xy: tuple[float, float], mass: float,
               retention: float, force, footprint: np.ndarray):
        rows, columns = shape
        x, y = xy
        drive, kernel = np.asarray(force, float), np.asarray(footprint, float)
        require(0 <= x < columns-1 and 0 <= y < rows-1 and 4 < mass < np.inf
                and 0 <= retention <= 1 and kernel.ndim == 2 and all(n % 2 for n in kernel.shape)
                and np.isfinite(kernel).all() and drive.ndim == 1 and drive.size
                and np.isfinite(drive).all(), 'Invalid grid drive or unstable lattice')
        i, j = floor(y), floor(x)
        src = np.zeros(shape)
        src[i:i+2, j:j+2] = self.patch.weights(x-j, y-i, (True,)*4).reshape(2, 2)
        src = convolve(src, kernel, mode='constant')
        adjacent = np.ones((3, 3))
        adjacent[1, 1] = 0.
        degree = convolve(np.ones(shape), adjacent, mode='constant')
        velocity = np.zeros(shape)
        position = np.zeros(shape)
        result = np.empty((drive.size, rows, columns))
        for tick, value in enumerate(drive):
            load = convolve(position, adjacent, mode='constant')-degree*position+src*value
            velocity = retention*(velocity+load/mass)
            position += velocity
            result[tick] = position
        return result


@dataclass(frozen=True)
class Palm:
    major_m: float
    minor_m: float
    angle_rad: float
    drag_per_s: float

    def __post_init__(self):
        require(0 < self.minor_m <= self.major_m < np.inf and isfinite(self.angle_rad)
                and 0 <= self.drag_per_s < np.inf, 'Invalid palm geometry')


class PalmDamping:
    """Area-mean damping of two linear angular shapes on a centered ellipse."""

    def evolve(self, state, hz: float, loss_per_s: float, radius_m: float,
               duration_s: float, palm: Palm | None):
        require(0 < hz < np.inf and 0 <= loss_per_s < np.inf and 0 < radius_m < np.inf
                and np.shape(state) == (4,) and np.isfinite(state).all()
                and 0 <= duration_s < np.inf, 'Invalid angular pair')
        damping = 2*loss_per_s*np.eye(2)
        if palm is not None:
            require(palm.major_m <= radius_m, 'Palm crosses rim')
            direction = np.array([cos(palm.angle_rad), sin(palm.angle_rad)])
            second = (palm.minor_m**2*np.eye(2) +
                      (palm.major_m**2-palm.minor_m**2)*np.outer(direction, direction))
            damping += palm.drag_per_s*second/(4*radius_m**2)
        flow = np.block([[np.zeros((2, 2)), np.eye(2)], [-(tau*hz)**2*np.eye(2), -damping]])
        return expm(duration_s*flow)@state


class GestureResponse:
    """Discrete impulse train into unit-mass modes with an independent FIR receiver."""

    def render(self, frequencies_hz, loss_per_s: float, rate: int, impulses, taps):
        integer(rate, 1, 768000, 'sample rate')
        hz, drive, kernel = [np.asarray(a, float) for a in (frequencies_hz, impulses, taps)]
        require(all(a.ndim == 1 and a.size and np.isfinite(a).all() for a in (hz, drive, kernel))
                and np.all((0 < hz) & (hz < rate/2)) and 0 <= loss_per_s < np.inf,
                'Invalid head modes, drive or filter')
        dry = np.zeros(len(drive))
        for f in hz:
            transition = expm(np.array([[0., 1.], [-(tau*f)**2, -2*loss_per_s]])/rate)
            # Velocity sampled immediately after each impulse.
            denominator = [1., -np.trace(transition), np.linalg.det(transition)]
            dry += lfilter([1., -transition[0, 0]], denominator, drive)
        return dry, lfilter(kernel, [1.], dry)


class PalmMotionConfig(Config):
    def get_contact_patch_class(self): return ContactPatch
    def get_vibrating_grid_class(self): return VibratingGrid
    def get_palm_damping_class(self): return PalmDamping
    def get_gesture_response_class(self): return GestureResponse

    def configure(self):
        super().configure()
        self.register(ContactPatch, self.get_contact_patch_class(), singleton=True)
        self.register(VibratingGrid, self.get_vibrating_grid_class(), singleton=True)
        self.register(PalmDamping, self.get_palm_damping_class(), singleton=True)
        self.register(GestureResponse, self.get_gesture_response_class(), singleton=True)
