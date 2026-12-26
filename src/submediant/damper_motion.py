"""Piano action travel and a reduced one-way key to soundboard energy model.

Resonant Grand motivated local pad loss and Pajupilli the undamped treble.
The mechanical assumptions and equations here are local.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import ceil, isfinite

import numpy as np
from pyiv import Config

from .component_model import MAX_FRAMES, RATE, integer, require
from .piano_action import segments


@dataclass(frozen=True)
class KeyCheck:
    bottom: int
    hammer_m_s: float
    reset: int
    span_ok: bool
    continuous: bool
    repeat: bool


class KeyMotion:
    """Integrate an approach from frame zero and test one finger substitution."""
    def check(self, *, release: int, replacement: int, departure: int, repeat: int,
              separation_mm: float, span_mm: float, speed_m_s: float,
              acceleration_m_s2: float | None, return_mm_s: float, reset_mm: float,
              bottom_mm: float, escape_mm: float, hammer_ratio: float) -> KeyCheck:
        for frame in (release, replacement, departure, repeat):
            integer(frame, 0, MAX_FRAMES, 'key frame')
        require(max(replacement, departure) <= release <= repeat and release > 0
                and 0 <= separation_mm < float('inf') and escape_mm <= bottom_mm
                and reset_mm <= bottom_mm and all(0 < x < float('inf') for x in
                    (span_mm, speed_m_s, return_mm_s, reset_mm, bottom_mm, escape_mm, hammer_ratio)),
                'Invalid key travel')
        speed = np.full(release+1, float(speed_m_s))
        if acceleration_m_s2 is not None:
            require(isfinite(acceleration_m_s2) and acceleration_m_s2 > 0, 'Invalid acceleration')
            speed = np.minimum(speed, acceleration_m_s2*np.arange(release+1)/RATE)
        depth = np.cumsum(np.r_[0., speed[:-1]+speed[1:]])*(500/RATE)
        bottom = int(depth.searchsorted(bottom_mm-1e-10))
        escape = int(depth.searchsorted(escape_mm-1e-10))
        require(bottom <= release, 'Key never reached bottom')
        reset = release + ceil(reset_mm*RATE/return_mm_s)
        return KeyCheck(bottom, float(speed[escape])*hammer_ratio, reset,
                        separation_mm <= span_mm, replacement <= departure, repeat >= reset)


@dataclass(frozen=True)
class PedalStroke:
    """Single excursion with equal down and return speeds."""
    start: int
    release: int
    full_frames: int
    depth: float

    def __post_init__(self):
        integer(self.start, 0, MAX_FRAMES, 'pedal press')
        integer(self.release, self.start+1, MAX_FRAMES, 'pedal release')
        integer(self.full_frames, 1, MAX_FRAMES, 'pedal stroke')
        require(type(self.depth) in (int, float) and 0 < self.depth <= 1
                and self.start+self.travel_frames <= self.release,
                'Pedal cannot reach prescribed depth before release')

    @property
    def travel_frames(self) -> Fraction:
        # Preserve authored decimal depths until the final frame rounding.
        return Fraction(str(self.depth))*self.full_frames

    @property
    def available(self):
        return self.release + ceil(self.travel_frames)


class PedalTravel:
    def crossings(self, stroke: PedalStroke) -> tuple[int, int] | None:
        """Half-depth activation inclusive on depression and exclusive on return."""
        if stroke.depth < .5:
            return None
        half = Fraction(stroke.full_frames, 2)
        start = stroke.start + ceil(half)
        stop = stroke.release + ceil(stroke.travel_frames-half)
        return (start, stop) if start < stop else None

    def conflict(self, first: PedalStroke, second: PedalStroke) -> bool:
        return first.start < second.available and second.start < first.available


@dataclass(frozen=True)
class EnergyBalance:
    keys_j: tuple[float, ...]
    board_j: float
    pad_work_j: tuple[float, ...]


class DamperEnergy:
    """Advance constant-contact intervals by powers of a midpoint step matrix."""
    def advance(self, windows: tuple[tuple[tuple[int, int], ...], ...],
                start: int, stop: int, *, substeps: int,
                keys_j: tuple[float, ...], board_j: float, transfer_per_s: float,
                pad_per_s: float, board_per_s: float) -> EnergyBalance:
        integer(start, 0, MAX_FRAMES, 'energy start')
        integer(stop, start+1, MAX_FRAMES, 'energy stop')
        require(type(substeps) is int and substeps > 0 and len(windows) == len(keys_j) > 0
                and all(isfinite(x) and x >= 0 for x in
                        (*keys_j, board_j, transfer_per_s, pad_per_s, board_per_s)),
                'Invalid damper energy inputs')
        dt = 1/(RATE*substeps)
        require(max(transfer_per_s+pad_per_s, board_per_s)*dt <= 2, 'Unresolved decay')
        steps = []
        for pad in (pad_per_s, 0.):
            # Midpoint transfer uses key energy at the middle of each substep.
            # Keep the triangular form valid even for equal key and board rates.
            k = 1/(1+dt*(transfer_per_s+pad)/2)
            b = 1/(1+dt*board_per_s/2)
            steps.append(np.array([[2*k-1, 0., 0.],
                                   [dt*transfer_per_s*k*b, 2*b-1, 0.],
                                   [dt*pad*k, 0., 1.]]))
        keys, work = [], []
        board = 0.
        for energy, opened in zip(keys_j, windows, strict=True):
            state = np.array([energy, board_j/len(keys_j), 0.])
            last = 0
            for a, b in opened:
                require(type(a) is int and type(b) is int and last <= a < b,
                        'Expected ordered disjoint damper windows')
                last = b
            for a, b, free in segments(opened, start, stop):
                state = np.linalg.matrix_power(steps[free], (b-a)*substeps) @ state
            keys.append(float(state[0]))
            board += float(state[1])
            work.append(float(state[2]))
        return EnergyBalance(tuple(keys), board, tuple(work))


class DamperConfig(Config):
    def get_damper_energy_class(self): return DamperEnergy
    def get_key_motion_class(self): return KeyMotion
    def get_pedal_travel_class(self): return PedalTravel

    def configure(self):
        super().configure()
        self.register(DamperEnergy, self.get_damper_energy_class(), singleton=True)
        self.register(KeyMotion, self.get_key_motion_class(), singleton=True)
        self.register(PedalTravel, self.get_pedal_travel_class(), singleton=True)
