"""Offline bow junctions in physical units or normalized controller units.

PMS motivated the two surface motions. The separate table junction follows
knoguchi's violino and STK. See the bow return study for source pins.
"""
from dataclasses import dataclass
from math import copysign
from typing import Sequence

import numpy as np
from pyiv import Config

from .bow_motion import BowContact
from .component_model import RATE, integer, number, require
from .luthier_acoustic_models import BowProbe


@dataclass(frozen=True)
class Reflection:
    """Round-trip times from the bow, with signed end reflections."""
    bridge_ticks: int
    nut_ticks: int
    bridge_gain: float = -1.
    nut_gain: float = -1.

    def __post_init__(self):
        integer(self.bridge_ticks, 1, RATE, 'bridge travel')
        integer(self.nut_ticks, 1, RATE, 'nut travel')
        number(self.bridge_gain, -1., 1., 'bridge reflection')
        number(self.nut_gain, -1., 1., 'nut reflection')


@dataclass(frozen=True)
class Twist:
    """Surface speed per newton, with optional torsional wave returns."""
    mobility_m_ns: float
    path: Reflection | None = None

    def __post_init__(self):
        number(self.mobility_m_ns, 0., 1e6, 'torsional mobility')


@dataclass(frozen=True)
class SurfaceMotion:
    force_n: np.ndarray
    slip_m_s: np.ndarray
    transverse_m_s: np.ndarray
    torsional_m_s: np.ndarray


class SurfaceBow:
    """At each tick solve for the common force on both wave fields."""
    def trace(self, contact: BowContact, transverse: Reflection, twist: Twist,
              speed_m_s: Sequence[float], normal_n: Sequence[float]) -> SurfaceMotion:
        speed, normal = np.asarray(speed_m_s), np.asarray(normal_n)
        require(speed.ndim == 1 and speed.size and speed.shape == normal.shape
                and np.isfinite(speed).all() and np.isfinite(normal).all()
                and normal.min() >= 0, 'Invalid bow drive')
        mobility = (.5/contact.impedance_ns_m, twist.mobility_m_ns)
        paths = (transverse, twist.path)
        # Forward scheduling gives each path a separate incoming pair.
        waves = np.zeros((2, 2, speed.size))
        force, slip, lateral, surface = np.empty((4, speed.size))
        for t, (v, load) in enumerate(zip(speed, normal)):
            free = waves[:, :, t].sum(axis=1)
            difference = v-sum(free)
            required = difference/sum(mobility)
            force[t] = (required if abs(required) <= contact.static*load
                        else copysign(contact.sliding*load, difference))
            for j, (motion, path) in enumerate(zip((lateral, surface), paths)):
                launch = force[t]*mobility[j]
                motion[t] = free[j]+launch
                if path is None:
                    continue
                near, far = t+path.bridge_ticks, t+path.nut_ticks
                if near < speed.size:
                    waves[j, 0, near] = path.bridge_gain*(waves[j, 1, t]+launch)
                if far < speed.size:
                    waves[j, 1, far] = path.nut_gain*(waves[j, 0, t]+launch)
            slip[t] = v-lateral[t]-surface[t]
        return SurfaceMotion(force, slip, lateral, surface)


@dataclass(frozen=True)
class PressureTrace:
    bridge: np.ndarray
    sticking: np.ndarray


class PressureBow:
    """Fourth-power table and lossy reflections on integral delay splits."""
    def trace(self, event: BowProbe, frames: int) -> PressureTrace:
        integer(frames, 1, RATE*60, 'bow duration')
        period = RATE/event.frequency_hz-4
        split = period*event.position
        require(period.is_integer() and split.is_integer() and 2 <= split <= period-2,
                'Expected interior whole sample delays')
        near, far = int(split), int(period-split)
        # Preserve single precision at the friction threshold.
        f = np.float32
        pole = f(.6)
        gain = (f(1)-pole)*f(.95)
        slope = f(5-event.pressure_cc/32)
        speed = f(event.speed)
        bridge, neck = np.zeros((2, frames), dtype=f)
        sticking = np.empty(frames, dtype=bool)
        filtered = f(0)
        for t in range(frames):
            if t:
                filtered = pole*filtered+gain*bridge[t-1]
            nut = -neck[t-1] if t else f(0)
            mismatch = speed-(nut-filtered)
            factor = f(.75)+abs(mismatch*slope)
            squared = factor*factor
            coefficient = min(f(1), f(1)/(squared*squared))
            sticking[t] = coefficient == 1
            launch = mismatch*coefficient
            if t+near < frames:
                bridge[t+near] = nut+launch
            if t+far < frames:
                neck[t+far] = launch-filtered
        return PressureTrace(bridge, sticking)


@dataclass(frozen=True)
class BowCoupling:
    command_error: float
    ratio_error: float
    pressure_leak: float
    load_change: tuple[float, ...]


class BowIsolation:
    """Check two positive travel speeds at each of two or more pressure settings."""

    def measure(self, commands, velocity, load) -> BowCoupling:
        """Compare simultaneous window means. Rows are pressures, columns are speeds."""
        target, v, force = (np.asarray(x, float) for x in (commands, velocity, load))
        require(target.shape == (2,) and target[1] > target[0] and v.ndim == 2
                and v.shape[0] >= 2 and v.shape[1] == 2 and force.shape == v.shape
                and all(np.isfinite(x).all() and (x > 0).all() for x in (target, v, force)),
                'Expected paired positive speed and load observations')
        relative = v/target
        return BowCoupling(float(abs(relative-1).max()),
                           float(abs(relative[:, 1]/relative[:, 0]-1).max()),
                           float((v.max(axis=0)/v.min(axis=0)-1).max()),
                           tuple(map(float, force[:, 1]/force[:, 0]-1)))


class BowReturnConfig(Config):
    def get_bow_isolation_class(self): return BowIsolation
    def get_surface_bow_class(self): return SurfaceBow
    def get_pressure_bow_class(self): return PressureBow

    def configure(self):
        super().configure()
        self.register(BowIsolation, self.get_bow_isolation_class(), singleton=True)
        self.register(SurfaceBow, self.get_surface_bow_class(), singleton=True)
        self.register(PressureBow, self.get_pressure_bow_class(), singleton=True)
