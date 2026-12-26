"""Tangential shear under imposed monotone travel across a bow ribbon.

PMS contact and Pajupilli hair bands motivated this local spring model.
See docs/inspiration/luthier2-shear.md for assumptions and source links.
"""
from dataclasses import dataclass
from math import isfinite

import numpy as np
from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class RibbonSprings:
    width_m: float
    axial_n_m: float
    shear_length_m: float
    friction: float

    def __post_init__(self):
        require(all(map(isfinite, vars(self).values())) and self.width_m > 0
                and self.axial_n_m > 0 and self.shear_length_m >= 0 and self.friction > 0,
                "Invalid ribbon springs")


@dataclass(frozen=True)
class BandMotion:
    normal_n: np.ndarray
    force_n: np.ndarray
    extension_m: np.ndarray
    first_slip: np.ndarray


class RibbonShear:
    """Elastic bands with adjacent shear springs and a fixed sliding traction cap."""

    def travel(self, springs: RibbonSprings, load_n: float, speeds_m_s: np.ndarray,
               frames: int, rate: int) -> BandMotion:
        speeds = np.asarray(speeds_m_s, dtype=float)
        require(isfinite(load_n) and load_n > 0 and type(frames) is int and frames > 0
                and type(rate) is int and rate > 0 and speeds.ndim == 1 and speeds.size > 0
                and np.isfinite(speeds).all() and (speeds >= 0).all(), "Invalid imposed stroke")
        n = len(speeds)
        spacing = springs.width_m/n
        differences = np.diff(np.eye(n), axis=0)
        stiffness = springs.axial_n_m/n * (np.eye(n) +
            (springs.shear_length_m/spacing)**2 * (differences.T @ differences))
        normal = np.full(n, load_n/n)
        limit = normal*springs.friction
        displacement = speeds/rate
        release = np.zeros(n, dtype=int)
        extensions = np.zeros((frames, n))
        forces = np.empty_like(extensions)
        previous = np.zeros(n)
        for frame in range(frames):
            # Unreleased bands follow the imposed motion. Solve the remaining
            # extensions at the friction limit, enlarging the active set as needed.
            bound = previous+displacement
            extension = bound.copy()
            sliding = np.zeros(n, dtype=bool)
            while True:
                traction = stiffness @ extension
                added = (~sliding) & (traction > limit+1e-14)
                if not added.any():
                    break
                sliding |= added
                rhs = limit[sliding]-stiffness[np.ix_(sliding, ~sliding)] @ bound[~sliding]
                extension[sliding] = np.linalg.solve(stiffness[np.ix_(sliding, sliding)], rhs)
            require((extension <= bound+1e-14).all() and (traction >= -1e-14).all()
                    and (traction <= limit+1e-13).all(), "Stroke exceeds monotone traction model")
            release[sliding & (release == 0)] = frame+1
            extensions[frame], forces[frame] = extension, traction
            previous = extension
        return BandMotion(normal, forces, extensions, release)


class ShearConfig(Config):
    def get_ribbon_shear_class(self): return RibbonShear

    def configure(self):
        super().configure()
        self.register(RibbonShear, self.get_ribbon_shear_class(), singleton=True)
