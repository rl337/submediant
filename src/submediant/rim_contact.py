"""Elastic point contact between free cymbal rims on a common downward axis.

Separate motion inspired by Pajupilli's hi-hat at 066976b. The force law
and integration are local. No air, suspension or tangential motion.
"""
from dataclasses import dataclass
from math import isfinite
from typing import Iterator

from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class RimPair:
    gap_m: float
    upper_kg: float
    lower_kg: float
    stiffness: float  # N / m**1.5

    def __post_init__(self):
        values = (self.gap_m, self.upper_kg, self.lower_kg, self.stiffness)
        require(all(type(x) in (int, float) and isfinite(x) for x in values)
                and self.gap_m >= 0 and min(values[1:]) > 0, "Invalid rim pair")


@dataclass(frozen=True)
class RimSample:
    upper_m_s: float
    lower_m_s: float
    force_n: float  # Downward on the lower rim, upward on the upper rim.


class RimContact:
    """Sample a free collision by velocity Verlet, including the initial state."""
    implementation_id = "submediant.elastic-rim-contact-v1"

    def motion(self, pair: RimPair, upper_m_s: float, lower_m_s: float,
               rate_hz: int, frames: int) -> Iterator[RimSample]:
        require(type(rate_hz) is int and rate_hz > 0 and type(frames) is int and frames >= 0,
                "Invalid rim sampling interval")
        require(all(type(v) in (int, float) and isfinite(v) for v in (upper_m_s, lower_m_s)),
                "Invalid rim velocity")
        top, bottom = 0., pair.gap_m
        force = 0.
        yield RimSample(upper_m_s, lower_m_s, force)
        for _ in range(frames):
            top += (upper_m_s - .5*force/(rate_hz*pair.upper_kg))/rate_hz
            bottom += (lower_m_s + .5*force/(rate_hz*pair.lower_kg))/rate_hz
            load = pair.stiffness * max(0., top-bottom)**1.5
            impulse = (force+load)/(2*rate_hz)
            upper_m_s -= impulse/pair.upper_kg
            lower_m_s += impulse/pair.lower_kg
            force = load
            yield RimSample(upper_m_s, lower_m_s, force)


class RimContactConfig(Config):
    def get_rim_contact_class(self):
        return RimContact

    def configure(self):
        super().configure()
        self.register(RimContact, self.get_rim_contact_class(), singleton=True)
