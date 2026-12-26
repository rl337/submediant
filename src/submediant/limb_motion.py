"""Diagnostic player contacts and the local response of heads and bars."""
from dataclasses import dataclass, replace
from math import exp, isfinite

import numpy as np

from .component_model import RATE, require
from .player_reach import LimbDemand, PlayerReachConfig, StraightReach


class ContactClock:
    def __init__(self, reach: StraightReach):
        self.reach = reach

    def reserve(self, demand: LimbDemand, hold_frames: int, recovery_frames: int,
                offset_mm: tuple[int, int, int], speed_mm_s: int) -> LimbDemand:
        require(type(hold_frames) is int and hold_frames > 0 and
                type(recovery_frames) is int and recovery_frames >= 0, 'Invalid hold or recovery')
        duration = self.reach.duration(offset_mm, RATE, speed_mm_s, hold_frames + recovery_frames)
        return replace(demand, occupied_frames=duration)

    def predict(self, demand: LimbDemand, clock_frames: int, delays: dict[str, int]) -> LimbDemand:
        delay = delays.get(demand.required)
        require(type(clock_frames) is int and type(delay) is int, 'Missing or invalid limb timing')
        frame = demand.event.frame + clock_frames + delay
        require(frame >= 0, 'Contact precedes timeline')
        return replace(demand, event=replace(demand.event, frame=frame))


class ContactDamping:
    def energies(self, drive: np.ndarray, touch: np.ndarray, frames: int, pressure: float,
                 intrinsic_per_s: float, loss_per_s: float) -> np.ndarray:
        require(type(frames) is int and frames >= 0 and 0 <= pressure <= 1 and
                all(isfinite(v) and v >= 0 for v in (intrinsic_per_s, loss_per_s)), 'Invalid decay')
        require(drive.ndim == 1 and drive.size and drive.shape == touch.shape and
                np.isfinite(drive).all() and np.isfinite(touch).all(), 'Invalid modal projections')
        state = drive.astype(float)
        multiplier = np.exp(-(intrinsic_per_s + loss_per_s * pressure * touch**2) / RATE)
        for _ in range(frames):
            state *= multiplier
        return state**2


@dataclass(frozen=True)
class GripLimits:
    center_mm: int
    clearance_mm: int
    travel_mm_s: int
    opening_mm_s: int
    recovery_frames: int
    damping_frames: int
    energy_loss_per_s: float

    def __post_init__(self):
        require(all(type(n) is int and n > 0 for n in (
            self.center_mm, self.clearance_mm, self.travel_mm_s, self.opening_mm_s,
            self.recovery_frames, self.damping_frames)) and
            isfinite(self.energy_loss_per_s) and self.energy_loss_per_s >= 0, 'Invalid grip limits')


@dataclass(frozen=True)
class Landing:
    ready_frames: int
    collision: bool
    accepted: bool
    remaining_energy: float


class GripMotion:
    """Symmetric starting grips. Left inner tip strikes first, one hand moves linearly."""
    def __init__(self, reach: StraightReach):
        self.reach = reach

    def land(self, limits: GripLimits, initial_mm: int, span_mm: int, target_mm: int,
             alternate: bool, gap_frames: int) -> Landing:
        require(all(type(n) is int for n in (initial_mm, span_mm, target_mm, gap_frames))
                and min(initial_mm, span_mm, gap_frames) >= 0 and type(alternate) is bool
                and 2*limits.center_mm - initial_mm >= limits.clearance_mm, 'Invalid grip geometry')
        side = 1 if alternate else -1
        # Double distances and speeds to keep half-millimetre positions exact.
        travel = 2*target_mm + side*(span_mm - 2*limits.center_mm)
        ready = max(self.reach.duration((d, 0, 0), RATE, speed, limits.recovery_frames)
                    for d, speed in ((travel, 2*limits.travel_mm_s),
                                     (span_mm-initial_mm, limits.opening_mm_s)))
        if alternate:
            ready -= limits.recovery_frames
        # Inner tips bound the gap at each instant. Initial clearance was checked above.
        first = initial_mm - 2*limits.center_mm
        collision = 2*side*target_mm - first < 2*limits.clearance_mm
        accepted = not collision and ready <= gap_frames
        damp = accepted and span_mm and 2*(target_mm + side*span_mm) == first
        energy = exp(-limits.energy_loss_per_s*limits.damping_frames/RATE) if damp else 1.
        return Landing(ready, collision, accepted, energy)


@dataclass(frozen=True)
class BarSection:
    mass_kg: float
    radius_m: float
    bending_hz: float
    torsion_hz: float

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in (
            self.mass_kg, self.radius_m, self.bending_hz, self.torsion_hz)), 'Invalid section')


class SectionMotion:
    def velocity(self, section: BarSection, strike_m: float, pickup_m: float,
                 impulse_ns: float, frames: int) -> np.ndarray:
        require(type(frames) is int and frames > 0 and isfinite(impulse_ns)
                and max(abs(strike_m), abs(pickup_m)) <= section.radius_m
                and isfinite(pickup_m), 'Invalid section observation')
        phase = 2*np.pi*np.arange(frames)/RATE
        spin = impulse_ns*strike_m/(section.mass_kg*section.radius_m**2)
        return (impulse_ns/section.mass_kg*np.cos(section.bending_hz*phase)
                + spin*pickup_m*np.cos(section.torsion_hz*phase))


class LimbMotionConfig(PlayerReachConfig):
    def get_contact_clock_class(self): return ContactClock
    def get_contact_damping_class(self): return ContactDamping
    def get_grip_motion_class(self): return GripMotion
    def get_section_motion_class(self): return SectionMotion

    def configure(self):
        super().configure()
        self.register(ContactClock, self.get_contact_clock_class(), singleton=True)
        self.register(ContactDamping, self.get_contact_damping_class(), singleton=True)
        self.register(GripMotion, self.get_grip_motion_class(), singleton=True)
        self.register(SectionMotion, self.get_section_motion_class(), singleton=True)
