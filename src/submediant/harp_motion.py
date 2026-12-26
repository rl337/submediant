"""Retune a ringing, lossless string by moving a letter pedal.

Disc eligibility follows the distinction in Pajupilli (066976b) and PMS
(e788369). Each string retains its own displacement and velocity.
"""
from dataclasses import dataclass
from math import cos, isfinite, sin, sqrt, tau

import numpy as np
from pyiv import Config

from .component_model import RATE, require


@dataclass(frozen=True)
class HarpCourse:
    index: int
    hz: float
    mass_kg: float
    discs: bool

    def __post_init__(self):
        require(type(self.index) is int and self.index >= 0 and type(self.discs) is bool
                and 0 < self.hz < RATE/2 and isfinite(self.mass_kg) and self.mass_kg > 0,
                "Invalid harp course")


class HarpMotion:
    """Hold the midpoint stiffness for each sample of a linear stiffness ramp."""
    def trajectory(self, course: HarpCourse, initial: tuple[float, float], frames: int, *,
                   letter: int, cents: float, start: int, travel: int) -> tuple[np.ndarray, float]:
        require(all(type(v) is int for v in (frames, letter, start, travel)) and 0 <= letter < 7
                and start >= 0 and travel > 0 and start+travel <= frames
                and -1200 <= cents <= 1200 and len(initial) == 2 and all(map(isfinite, initial)),
                "Invalid pedal gesture or initial state")
        selected = course.discs and course.index % 7 == letter
        target = course.hz * 2**(cents/1200) if selected else course.hz
        require(target < RATE/2, "Retuned course above Nyquist")
        original = previous = (tau*course.hz)**2
        final = (tau*target)**2
        states = np.empty((frames+1, 2))
        states[0] = initial
        x, v = initial
        work = 0.
        for i in range(frames):
            if i < start:
                current = original
            elif i >= start+travel:
                current = final
            else:
                current = original+(final-original)*(i-start+.5)/travel
            work += .5*course.mass_kg*(current-previous)*x*x
            previous = current
            w = sqrt(current)
            c, s = cos(w/RATE), sin(w/RATE)
            x, v = c*x+s*v/w, c*v-s*w*x
            states[i+1] = x, v
        work += .5*course.mass_kg*(final-previous)*x*x
        return states, work


class HarpConfig(Config):
    def get_harp_motion_class(self): return HarpMotion

    def configure(self):
        super().configure()
        self.register(HarpMotion, self.get_harp_motion_class(), singleton=True)
