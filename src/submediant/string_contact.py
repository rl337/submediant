"""Single-mode string contact and declared fretting-hand mechanics.

PMS (e788369) distinguishes touch from pull and release. Pajupilli
(066976b) motivates a compliant pick that follows string displacement.
"""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from math import dist, isfinite, sin, pi

import numpy as np
from pyiv import Config

from .component_model import RATE, require


@dataclass(frozen=True)
class StringMode:
    mass_kg: float
    hz: float
    gamma_s: float

    def __post_init__(self):
        require(all(isfinite(x) for x in (self.mass_kg, self.hz, self.gamma_s))
                and min(self.mass_kg, self.hz) > 0 and self.gamma_s >= 0, "Invalid mode")

    @property
    def stiffness(self):
        return self.mass_kg*((2*pi*self.hz)**2+self.gamma_s**2)


@dataclass(frozen=True)
class PickRelease:
    time_s: float
    work_j: float


def _step(rhs, t, y, dt):
    k1 = rhs(t, y)
    k2 = rhs(t+dt/2, y+k1*dt/2)
    k3 = rhs(t+dt/2, y+k2*dt/2)
    k4 = rhs(t+dt, y+k3*dt)
    return y+dt/6*(k1+2*k2+2*k3+k4)


class PartialContact:
    def land(self, mode: StringMode, x_m: float, v_m_s: float, harmonic: int,
             position: float, resistance_ns_m: float, rate: int, steps: int) -> np.ndarray:
        """Displacement and speed from the instant a point damper lands."""
        require(0 <= position <= 1 and harmonic > 0 and 0 <= resistance_ns_m < float("inf")
                and rate > 0 and steps > 0, "Invalid landing")
        shape = sin(pi*harmonic*position)

        def rhs(t, y):
            x, v = y
            force = -resistance_ns_m*(v*shape)
            return np.array((v, (force*shape-mode.stiffness*x)/mode.mass_kg-2*mode.gamma_s*v))

        state = np.empty((steps+1, 2))
        state[0] = x_m, v_m_s
        for i in range(steps):
            state[i+1] = _step(rhs, i/rate, state[i], 1/rate)
        return state

    def pick(self, mode: StringMode, speed_m_s: float, spring_n_m: float,
             extension_m: float, coupled: bool, rate: int, steps: int) -> PickRelease:
        """Pull at the mode peak from rest. Integrate string work until first release."""
        require(all(0 < n < float("inf") for n in (speed_m_s, spring_n_m, extension_m, rate, steps)),
                "Invalid pick drive")

        def extension(t, y):
            return speed_m_s*t-(y[0] if coupled else 0.)

        def rhs(t, y):
            x, v, _ = y
            force = spring_n_m*extension(t, y)
            return np.array((v, (force-mode.stiffness*x)/mode.mass_kg-2*mode.gamma_s*v, force*v))

        state = np.zeros(3)
        for i in range(steps):
            t = i/rate
            after = _step(rhs, t, state, 1/rate)
            if extension(t+1/rate, after) >= extension_m:
                lo, hi = 0., 1/rate
                for _ in range(45):
                    mid = (lo+hi)/2
                    if extension(t+mid, _step(rhs, t, state, mid)) >= extension_m:
                        hi = mid
                    else:
                        lo = mid
                return PickRelease(t+hi, float(_step(rhs, t, state, hi)[2]))
            state = after
        raise ValueError("Pick did not release within the requested interval")


@dataclass(frozen=True)
class Stop:
    string: int
    fret: int
    start: int
    end: int

    def __post_init__(self):
        require(self.string > 0 and self.fret >= 0 and 0 <= self.start < self.end, "Invalid stop")


@dataclass(frozen=True)
class Touch(Stop):
    finger: int
    force_n: float

    def __post_init__(self):
        super().__post_init__()
        require(self.finger > 0 and 0 <= self.force_n < float("inf"), "Invalid touch")


@dataclass(frozen=True)
class HandLimits:
    scale_m: float
    spacing_m: float
    span_m: float
    barre_m: float
    area_m2: float
    pressure_pa: float
    speed_m_s: float

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in vars(self).values()), "Invalid hand limits")


@dataclass(frozen=True)
class Fingering:
    conflicts: frozenset[str]
    peak_fingers: int
    overlap_frames: int
    minimum_pa: float
    max_span_m: float
    max_shift_m: float


class FrettingHand:
    def measure(self, gates: tuple[Stop, ...], contacts: tuple[Touch, ...],
                limits: HandLimits, block: int) -> Fingering:
        """Check half-open stops. Each finger shares its force across its strings."""
        require(gates and block > 0, "Expected stops and positive block size")

        def point(stop):
            return limits.scale_m*(1-2**(-stop.fret/12)), (stop.string-1)*limits.spacing_m

        edges = {t for s in gates+contacts for t in (s.start, s.end)}
        edges.update(range(0, max(edges), block))
        edges = sorted(edges)
        problems, last = set(), {}
        span = travel = 0.
        peak = overlap = 0
        pressure = float("inf")
        for start, end in zip(edges, edges[1:]):
            active = [c for c in contacts if c.start <= start < c.end]
            groups = defaultdict(list)
            for c in active:
                groups[c.finger].append(c)
            peak = max(peak, len(groups))
            for a, b in combinations(active, 2):
                distance = dist(point(a), point(b))
                span = max(span, distance)
                if distance > limits.span_m:
                    problems.add("span")
                if a.finger == b.finger:
                    require(a.force_n == b.force_n, "Inconsistent finger load")
                    if a.fret != b.fret or distance > limits.barre_m:
                        problems.add("barre")
            # A translating single finger has one known location at each end.
            for finger, group in groups.items():
                if len(group) != 1:
                    last.pop(finger, None)
                    continue
                current = group[0]
                previous = last.get(finger)
                if previous and previous != current:
                    shift = dist(point(previous), point(current))
                    travel = max(travel, shift)
                    if shift*RATE > (current.start-previous.end)*limits.speed_m_s:
                        problems.add("shift")
                last[finger] = current
            for gate in gates:
                if gate.start <= start < gate.end:
                    touching = [c for c in active if (c.string, c.fret) == (gate.string, gate.fret)]
                    if len(touching) > 1:
                        overlap += end-start
                    pa = sum(c.force_n/len(groups[c.finger]) for c in touching)/limits.area_m2
                    pressure = min(pressure, pa)
                    if not touching:
                        problems.add("gap")
                    elif pa < limits.pressure_pa:
                        problems.add("pressure")
        return Fingering(frozenset(problems), peak, overlap, pressure, span, travel)


class StringContactConfig(Config):
    def get_partial_contact_class(self): return PartialContact
    def get_fretting_hand_class(self): return FrettingHand

    def configure(self):
        super().configure()
        self.register(PartialContact, self.get_partial_contact_class(), singleton=True)
        self.register(FrettingHand, self.get_fretting_hand_class(), singleton=True)
