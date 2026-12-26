"""Vertical tip flights and nominal contact geometry for percussion planning."""
from dataclasses import dataclass
from math import atan2, dist, hypot, isfinite

import numpy as np
from pyiv import Config
from scipy.optimize import lsq_linear

from .component_model import RATE, require


@dataclass(frozen=True)
class Tip:
    mass_kg: float
    restitution: float
    drive_m_s2: float
    drag_per_s: float

    def __post_init__(self):
        require(all(map(isfinite, (self.mass_kg, self.restitution, self.drive_m_s2, self.drag_per_s)))
                and self.mass_kg > 0 and self.drive_m_s2 > 0 and 0 < self.restitution <= 1
                and 0 <= self.drag_per_s < 2*RATE, "Invalid tip or unresolved drag")


@dataclass(frozen=True)
class Flight:
    duration_s: float
    apex_m: float
    first_ns: float
    second_ns: float
    grip_ns: float
    return_m_s: float


class TipFlight:
    """Implicit midpoint integration from impact until return to a fixed plane."""
    def solve(self, tip: Tip, incoming_m_s: float) -> Flight:
        require(isfinite(incoming_m_s) and incoming_m_s > 0, "Expected a descending tip")
        velocity = incoming_m_s*tip.restitution
        first = tip.mass_kg*(velocity+incoming_m_s)
        height = apex = 0.
        for frame in range(RATE):
            change = -(tip.drive_m_s2 + tip.drag_per_s*velocity)/(RATE + tip.drag_per_s/2)
            end = height + (velocity + change/2)/RATE
            if velocity > 0:
                fraction = min(1., -velocity/change)
                apex = height + fraction*(velocity + fraction*change/2)/RATE
            if end <= 0:
                require(frame > 0, "Unresolved subframe rebound")
                fraction = height/(height-end)
                speed = -(velocity + fraction*change)
                return Flight((frame+fraction)/RATE, apex, first,
                              tip.mass_kg*(1+tip.restitution)*speed,
                              tip.mass_kg*tip.drag_per_s*apex, speed)
            height, velocity = end, velocity+change
        raise ValueError("No return within one second")


@dataclass(frozen=True)
class Stroke:
    hand: str
    frame: int
    speed_m_s: float
    drive_frames: int

    def __post_init__(self):
        require(self.hand and type(self.frame) is int and self.frame >= 0
                and type(self.drive_frames) is int and self.drive_frames > 0
                and isfinite(self.speed_m_s) and self.speed_m_s > 0, "Invalid stroke")


@dataclass(frozen=True, order=True)
class Impact:
    frame: int
    source: int
    impulse_ns: float


class StickContacts:
    def __init__(self, flight: TipFlight):
        self.flight = flight

    @staticmethod
    def intervals(hits: tuple[Impact, ...], window_frames: int):
        """Gaps and shared frames between successive equal observation windows."""
        require(type(window_frames) is int and window_frames >= 0, "Invalid observation window")
        for earlier, later in zip(hits, hits[1:]):
            gap = later.frame-earlier.frame
            require(gap >= 0, "Out-of-order contact")
            yield gap, max(0, window_frames-gap)

    def blocks(self, tip: Tip, strokes: tuple[Stroke, ...], width: int):
        """Carry unrounded flight times between blocks. Stop at the exclusive drive cutoff."""
        require(type(width) is int and width > 0 and strokes, "Expected strokes and block size")
        states = [(0., stroke.speed_m_s) for stroke in strokes]
        for start in range(0, max(s.frame+s.drive_frames for s in strokes), width):
            hits = []
            for index, stroke in enumerate(strokes):
                elapsed, speed = states[index]
                while round(elapsed) < stroke.drive_frames and stroke.frame+round(elapsed) < start+width:
                    flight = self.flight.solve(tip, speed)
                    hits.append(Impact(stroke.frame+round(elapsed), index, flight.first_ns))
                    require(flight.duration_s*RATE > 1, "Unresolved contact spacing")
                    elapsed += flight.duration_s*RATE
                    speed = flight.return_m_s
                states[index] = elapsed, speed
            yield tuple(sorted(hits))


@dataclass(frozen=True)
class Shaft:
    """Horizontal segment in plan with linearly changing height, in metres."""
    grip: tuple[float, float]
    tip: tuple[float, float]
    radius: float
    start: float
    end: float

    def __post_init__(self):
        require(len(self.grip) == len(self.tip) == 2 and dist(self.grip, self.tip) > 0
                and self.radius > 0 and all(map(isfinite, (*self.grip, *self.tip, self.radius,
                                                           self.start, self.end))), "Invalid shaft")

    @property
    def travel(self):
        return abs(self.start-self.end)

    @property
    def bearing(self):
        return atan2(self.tip[0]-self.grip[0], self.tip[1]-self.grip[1])


@dataclass(frozen=True)
class RimContactTime:
    frame: int
    stick_count: int


class StickGeometry:
    def clearance(self, first: Shaft, second: Shaft) -> float:
        """Minimum surface gap over a synchronized stroke, negative for penetration."""
        directions = [np.subtract(first.tip, first.grip), np.subtract(second.grip, second.tip)]
        offset = np.subtract(second.grip, first.grip)
        result = lsq_linear(np.column_stack(directions), offset, bounds=(0., 1.), method="bvls")
        require(result.success, "Unresolved shaft distance")
        start, end = first.start-second.start, first.end-second.end
        vertical = 0. if start*end <= 0 else min(abs(start), abs(end))
        return hypot(np.linalg.norm(result.fun), vertical) - (first.radius+second.radius)

    def rim_delay(self, head_m: float, distance: float, slope: float, rim_m: float,
                  speed_m_s: float, second_stick_frame: int | None = None) -> RimContactTime:
        """Signed frames from head to rim for one radial shaft, ignoring reaction forces."""
        require(all(map(isfinite, (head_m, distance, slope, rim_m, speed_m_s))) and head_m > 0
                and 0 <= distance <= 1 and speed_m_s > 0, "Invalid rim approach")
        if second_stick_frame is not None:
            require(type(second_stick_frame) is int, "Expected a frame for the independent rim hit")
            return RimContactTime(second_stick_frame, 2)
        return RimContactTime(round((slope*head_m*(1-distance)-rim_m)*RATE/speed_m_s), 1)


class StickMotionConfig(Config):
    def get_tip_flight_class(self): return TipFlight
    def get_stick_contacts_class(self): return StickContacts
    def get_stick_geometry_class(self): return StickGeometry

    def configure(self):
        super().configure()
        self.register(TipFlight, self.get_tip_flight_class(), singleton=True)
        self.register(StickContacts, self.get_stick_contacts_class(), singleton=True)
        self.register(StickGeometry, self.get_stick_geometry_class(), singleton=True)
