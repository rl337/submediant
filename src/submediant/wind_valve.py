"""Power-normalized parallel routes and sub-bin resonance observations."""
from dataclasses import dataclass
from math import isfinite

import numpy as np
from scipy.signal import find_peaks

from .component_model import require
from .wind_acoustics import BoreSolver, Cylinder


@dataclass(frozen=True)
class ValvePath:
    lead_m: float
    bypass_m: float
    slide_m: float
    tail_m: float
    radius_m: float

    def __post_init__(self):
        require(all(isfinite(v) and v > 0 for v in (self.lead_m, self.bypass_m, self.slide_m,
                                                     self.tail_m, self.radius_m)), "Invalid valve path")


class ValveScattering:
    """Split and merge ideal lossless routes under a prescribed foot reflection."""
    def __init__(self, bore: BoreSolver):
        self.bore = bore

    def junction(self, opening: float) -> np.ndarray:
        """Incoming and outgoing pressure divided by sqrt(characteristic impedance)."""
        require(0 <= opening <= 1, "Invalid slide area fraction")
        weights = np.sqrt([1., 1-opening, opening])
        return np.outer(weights, weights)-np.eye(3)

    def impedance(self, path: ValvePath, opening: float, hz: np.ndarray,
                  foot_reflection: complex) -> np.ndarray:
        require(hz.ndim == 1 and hz.size and np.isfinite(hz).all() and (hz > 0).all()
                and abs(foot_reflection) < 1, "Expected positive frequencies and a dissipative load")
        k = 2*np.pi*hz/self.bore.air.speed_m_s
        z = self.bore.characteristic(Cylinder(path.lead_m, path.radius_m))
        travel = np.exp(-1j*k[:, None]*np.array([path.bypass_m, path.slide_m]))
        foot = foot_reflection*np.exp(-2j*k*path.tail_m)
        if opening in (0., 1.):
            # The disconnected branch can have a singular internal mode.
            returned = foot*travel[:, int(opening)]**2
        else:
            junction = self.junction(opening)
            coupling = junction[1:, 0]
            branches = junction[1:, 1:]
            merge = branches + foot[:, None, None]*np.outer(coupling, coupling)
            loop = travel[:, :, None]*merge*travel[:, None, :]
            incident = np.broadcast_to(coupling, (len(hz), 2))
            waves = np.linalg.solve(np.eye(2)-branches @ loop, incident[..., None])
            returned = (loop @ waves)[..., 0] @ coupling
        reflection = returned*np.exp(-2j*k*path.lead_m)
        return z*(1+reflection)/(1-reflection)


class ResonancePeaks:
    """Interpolate isolated local maxima on a uniform frequency grid."""
    def estimate(self, response: np.ndarray, start_hz: float, spacing_hz: float, count: int):
        magnitude = abs(response)
        require(magnitude.ndim == 1 and np.isfinite(magnitude).all() and isfinite(start_hz)
                and 0 < spacing_hz < np.inf and type(count) is int and count > 0,
                "Invalid peak sweep")
        indices = find_peaks(magnitude)[0][:count]
        require(len(indices) == count, "Missing resonances")
        left, mid, right = magnitude[indices-1], magnitude[indices], magnitude[indices+1]
        curvature = left-2*mid+right
        require((curvature < 0).all(), "Unresolved flat resonance")
        return start_hz+spacing_hz*(indices+.5*(left-right)/curvature)

    def extrema(self, response, start_hz: float, spacing_hz: float, count: int, *, dip: bool):
        """Fit local power minima, or inverse power minima for isolated peaks.

        For a simple pole the reciprocal power is locally quadratic. Scale each
        triplet to avoid overflow and permit exact zeroes at impedance dips.
        """
        magnitude = np.abs(np.asarray(response, complex))
        require(magnitude.ndim == 1 and np.isfinite(magnitude).all() and isfinite(start_hz)
                and 0 < spacing_hz < np.inf and type(count) is int and count > 0
                and type(dip) is bool, 'Invalid extremum sweep')
        indices = find_peaks(-magnitude if dip else magnitude)[0][:count]
        require(len(indices) == count, 'Missing extrema')
        local = magnitude[indices[:, None]+np.arange(-1, 2)]
        if dip:
            scale = local.max(axis=1, keepdims=True)
            require((scale > 0).all(), 'Unresolved zero plateau')
            power = (local/scale)**2
        else:
            scale = local.min(axis=1, keepdims=True)
            require((scale > 0).all(), 'Zero adjacent to inverse power minimum')
            power = (scale/local)**2
        left, mid, right = power.T
        curvature = (left-mid)+(right-mid)
        require((curvature > 0).all(), 'Unresolved flat extremum')
        offset = .5*(left-right)/curvature
        return start_hz+spacing_hz*(indices+offset)
