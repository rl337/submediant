"""Opt-in point contact, bow travel and free vibration in physical units.

PMS's bowed string motivated separate bridge and nut returns. The local
friction law and propagation assumptions are documented in luthier2-slip.md.
"""
from cmath import exp
from dataclasses import dataclass
from math import copysign, isfinite, sqrt, tau
from typing import Sequence

import numpy as np
from pyiv import Config

from .bowed_continuity import ContinuousBowedOptions
from .bowed_physics import PhysicsHarmonicFactory
from .component_model import RATE, integer, require
from .luthier_ribbon import FlexibleRibbon


@dataclass(frozen=True)
class BowContact:
    impedance_ns_m: float
    static: float
    sliding: float

    def __post_init__(self):
        require(all(map(isfinite, (self.impedance_ns_m, self.static, self.sliding)))
                and self.impedance_ns_m > 0 and self.static >= self.sliding >= 0,
                'Invalid string impedance or friction coefficients')


@dataclass(frozen=True)
class BowTrace:
    bridge_n: np.ndarray
    relative_m_s: np.ndarray
    tangential_n: np.ndarray


class ReturningBow:
    """Lossless fixed string with an integral delay from contact to each end."""

    def trace(self, contact: BowContact, period: int, bridge_fraction: float,
              speed_m_s: Sequence[float], normal_n: Sequence[float]) -> BowTrace:
        integer(period, 4, RATE, 'samples per period')
        delay = period * bridge_fraction / 2
        require(period % 2 == 0 and 0 < delay < period / 2 and delay.is_integer(),
                'Expected a grid-aligned interior contact')
        require(len(speed_m_s) == len(normal_n) > 0 and np.isfinite(speed_m_s).all()
                and np.isfinite(normal_n).all() and min(normal_n) >= 0, 'Invalid bow drive')
        near = 2 * int(delay)
        far = period - near
        left, right = [0.] * near, [0.] * far
        bridge, slip, force = np.empty((3, len(normal_n)))
        resistance = 2 * contact.impedance_ns_m
        for i, (speed, normal) in enumerate(zip(speed_m_s, normal_n, strict=True)):
            bridge[i] = resistance * left[(i - near // 2) % near]
            from_bridge, from_nut = -left[i % near], -right[i % far]
            mismatch = speed - from_bridge - from_nut
            launch = mismatch
            if abs(mismatch) * resistance > contact.static * normal:
                launch = copysign(contact.sliding * normal / resistance, mismatch)
            left[i % near], right[i % far] = from_nut + launch, from_bridge + launch
            slip[i], force[i] = mismatch - launch, resistance * launch
        return BowTrace(bridge, slip, force)


@dataclass(frozen=True)
class BowPosition:
    """Signed distance from frog in mm times sample rate, with a one-based overrun."""
    scaled_mm: int
    elapsed: int = 0
    direction: int = 0
    turns: int = 0
    first_overrun: int | None = None


@dataclass(frozen=True)
class BowCoordination:
    angle_rad: float
    lead_frames: int
    loads_n: tuple[float, ...]
    conflicts: tuple[str, ...]


class BowMotion:
    def __init__(self, ribbon: FlexibleRibbon):
        self.ribbon = ribbon

    def move(self, position: BowPosition, speed_mm_s: int, hair_mm: int, frames: int) -> BowPosition:
        """Advance one constant-speed segment without clamping the requested path."""
        integer(frames, 1, RATE * 3600, 'motion duration')
        require(type(speed_mm_s) is int and type(hair_mm) is int and hair_mm > 0,
                'Expected integral bow speed and positive hair length')
        direction = (speed_mm_s > 0) - (speed_mm_s < 0)
        turn = position.direction * direction < 0
        end = position.scaled_mm + frames * speed_mm_s
        overrun = position.first_overrun
        if overrun is None:
            require(0 <= position.scaled_mm <= RATE * hair_mm, 'Invalid initial bow position')
            if not 0 <= end <= RATE * hair_mm:
                remaining = position.scaled_mm if direction < 0 else RATE * hair_mm - position.scaled_mm
                overrun = position.elapsed + remaining // abs(speed_mm_s) + 1
        return BowPosition(end, position.elapsed + frames, direction or position.direction,
                           position.turns + turn, overrun)

    def coordinate(self, *, string_gap: int, chord: bool, fingers: tuple[int, int],
                   handoff_frames: int, start_frame: int, landing_frame: int,
                   angle_per_string_rad: float, max_rate_rad_s: float, minimum_lead_frames: int,
                   normal_n: float, support_n_m: float) -> BowCoordination:
        require(string_gap >= 0 and handoff_frames >= 0 and minimum_lead_frames >= 0
                and isfinite(angle_per_string_rad) and angle_per_string_rad >= 0
                and isfinite(max_rate_rad_s) and max_rate_rad_s >= 0, 'Invalid crossing controls')
        angle = string_gap * angle_per_string_rad
        lead = start_frame - landing_frame
        conflicts = []
        if chord and fingers[0] == fingers[1]:
            conflicts.append('finger')
        if not chord and angle * RATE > max_rate_rad_s * handoff_frames:
            conflicts.append('angle')
        if lead < minimum_lead_frames:
            conflicts.append('landing')
        count = 2 if chord else 1
        loads = self.ribbon.distribute(normal_n, [0.] * count, [support_n_m] * count)
        return BowCoordination(angle, lead, tuple(map(float, loads)), tuple(conflicts))

    def flight(self, height_m: float, gravity_m_s2: float, limit_frames: int) -> int:
        """First return to the string after a ballistic launch."""
        require(isfinite(height_m) and height_m > 0 and isfinite(gravity_m_s2)
                and gravity_m_s2 > 0, 'Invalid flight parameters')
        integer(limit_frames, 1, RATE * 60, 'flight limit')
        velocity = sqrt(2 * height_m * gravity_m_s2)
        height = 0.
        for frame in range(1, limit_frames + 1):
            height += (velocity - .5 * gravity_m_s2 / RATE) / RATE
            velocity -= gravity_m_s2 / RATE
            if height <= 1e-12:
                return frame
        raise ValueError('No return within flight limit')

    def advance(self, state: complex, frames: int, frequency_hz: float, decay_per_s: float) -> complex:
        """Advance the displacement and quadrature of an unforced damped mode."""
        integer(frames, 0, RATE * 3600, 'free duration')
        require(0 < frequency_hz < RATE / 2 and isfinite(decay_per_s) and decay_per_s >= 0,
                'Invalid free mode')
        step = exp(complex(-decay_per_s, tau * frequency_hz) / RATE)
        for _ in range(frames):
            state *= step
        return state


class BowMotionConfig(Config):
    """Compose with PerformanceRoomConfig for the ribbon compliance."""

    def get_bow_drive_factory_class(self): return PhysicsHarmonicFactory
    def get_bow_drive_options(self): return ContinuousBowedOptions(portamento_frames=288)
    def get_returning_bow_class(self): return ReturningBow
    def get_motion_ribbon_class(self): return FlexibleRibbon
    def get_bow_motion_class(self): return BowMotion

    def configure(self):
        super().configure()
        self.register(ReturningBow, self.get_returning_bow_class(), singleton=True)
        self.register(FlexibleRibbon, self.get_motion_ribbon_class(), singleton=True)
        self.register(BowMotion, self.get_bow_motion_class(), singleton=True)
        self.register(PhysicsHarmonicFactory, self.get_bow_drive_factory_class(), singleton=True)
        self.register_instance(ContinuousBowedOptions, self.get_bow_drive_options())
