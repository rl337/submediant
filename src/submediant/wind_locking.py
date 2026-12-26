"""Opt-in traveling pressure waves in unvented stepped wind bores.

Virtual Trumpet (8695404) motivated a prescribed source. The Raul Pulsar
Ortiz synthesizer (f9734fe) motivated separate player and bore choices.
See docs/inspiration/luthier2-locking.md for credits and scope. This
linear model cannot establish self-sustained oscillation or pitch capture.
"""
from collections import deque
from dataclasses import dataclass
from math import cos, exp, isclose, tau
from typing import Sequence

import numpy as np

from .component_model import RATE, number, require
from .wind_acoustics import BoreSolver, Cylinder


@dataclass(frozen=True)
class MouthResponse:
    """Pressure gain, optionally followed by a damped two-pole resonance.

    Zero gain gives a prescribed source. With zero resonance frequency the
    source responds to the arriving wave instantaneously. Decay is the
    exponential attenuation per radian of oscillation.
    """
    gain: float = 0.
    resonance_hz: float = 0.
    decay_per_radian: float = 0.

    def __post_init__(self):
        number(self.gain, -1., 1., "mouth pressure gain")
        number(self.resonance_hz, 0., RATE/2, "mouth resonance")
        number(self.decay_per_radian, 0., 100., "mouth decay")


class TravelingBore:
    """Lossless junctions and a scalar bell reflection at the engine rate."""
    implementation_id = "submediant.stepped-pressure-waves-v1"

    def __init__(self, solver: BoreSolver):
        self.solver = solver

    def trace(self, tubes: Sequence[Cylinder], reflection: float, drive_pa: np.ndarray,
              mouth: MouthResponse) -> tuple[np.ndarray, np.ndarray]:
        """Return incoming and outgoing pressure at the mouth, starting at rest.

        Each cylinder must span a positive integer number of one-way samples.
        The caller supplies the complete excitation including any trailing rest.
        """
        number(reflection, -1., 1., "bell reflection")
        require(isinstance(mouth, MouthResponse) and len(tubes) > 0, "Missing mouth or bore")
        drive = np.asarray(drive_pa, dtype=float)
        require(drive.ndim == 1 and drive.size and np.isfinite(drive).all(), "Invalid pressure")
        forward, reverse, admittance = [], [], []
        for tube in tubes:
            require(isinstance(tube, Cylinder), "Expected unvented cylinders")
            delay = tube.length_m*RATE/self.solver.air.speed_m_s
            require(delay >= .5 and isclose(delay, round(delay), rel_tol=0., abs_tol=1e-9),
                    "Expected integral sample delay")
            # No sample launched beyond this horizon can return during the trace.
            width = min(round(delay), len(drive))
            forward.append(deque([0.]*width))
            reverse.append(deque([0.]*width))
            admittance.append(1/self.solver.characteristic(tube))

        angle = tau*mouth.resonance_hz/RATE
        radius = exp(-angle*mouth.decay_per_radian) if angle else 0.
        a, b = 2*radius*cos(angle), radius**2
        recent = older = 0.
        incoming, outgoing = np.empty_like(drive), np.empty_like(drive)
        for frame, source in enumerate(drive):
            incoming[frame] = reverse[0].popleft()
            response = mouth.gain*incoming[frame] + a*recent - b*older
            older, recent = recent, response
            outgoing[frame] = source + response
            forward[0].append(outgoing[frame])
            for i in range(len(tubes)-1):
                left, right = forward[i].popleft(), reverse[i+1].popleft()
                y, z = admittance[i], admittance[i+1]
                # Continuous pressure and conservation of volume flow.
                pressure = 2*(y*left+z*right)/(y+z)
                reverse[i].append(pressure-left)
                forward[i+1].append(pressure-right)
            reverse[-1].append(reflection*forward[-1].popleft())
        require(np.isfinite(incoming).all() and np.isfinite(outgoing).all(), "Nonfinite pressure")
        return incoming, outgoing
