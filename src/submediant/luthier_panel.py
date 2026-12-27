"""Integrate the reinforcement over its physical footprint."""
import math

import numpy as np
from scipy.linalg import subspace_angles
from scipy.optimize import linear_sum_assignment

from .component_model import require
from .luthier_bridge import BridgeAssembler, Soundboard


class FiniteWidthBridge(BridgeAssembler):
    """Exact transverse sine-product integral for a uniform longitudinal rib."""
    implementation_id = 'submediant.finite-width-bridge-v1'

    def rib_weight(self, board: Soundboard, n, k):
        if board.rib_height_m == 0:
            return 0.
        radius = board.rib_width_m/(2*board.width_m)
        require(radius <= board.rib_station <= 1-radius, 'Rib extends outside panel')

        def average_cosine(order):
            if not order:
                return 1.
            arg = math.pi*order*radius
            return math.cos(math.pi*order*board.rib_station)*math.sin(arg)/arg

        # Longitudinal sine squared integrates to L/2. Across the width,
        # 2 sin(n x) sin(k x) = cos((n-k)x) - cos((n+k)x).
        return (board.length_m*board.rib_width_m/4
                * (average_cosine(abs(n-k))-average_cosine(n+k)))


class ModalAlignment:
    """Track a fixed number of real modes in the mass metric of the new structure."""
    @staticmethod
    def _weighted(previous, current, mass):
        require(previous.ndim == 2 and previous.shape == current.shape and previous.size
                and np.isfinite(previous).all() and np.isfinite(current).all(),
                'Expected matching mode bases')
        if mass is None:
            # Uniform samples need no dense identity matrix or factorization.
            a, b = previous, current
        else:
            require(mass.shape == (len(previous), len(previous)) and np.isfinite(mass).all()
                    and np.allclose(mass, mass.T), 'Expected a symmetric mass matrix')
            root = np.linalg.cholesky(mass).T
            a, b = root @ previous, root @ current
        require(all(np.linalg.matrix_rank(x) == x.shape[1] for x in (a, b)),
                'Expected independent mode shapes')
        return a, b

    def match(self, previous, current, mass):
        """Maximize summed modal assurance and orient each vector toward its predecessor."""
        a, b = self._weighted(previous, current, mass)
        overlap = (a/np.linalg.norm(a, axis=0)).T @ (b/np.linalg.norm(b, axis=0))
        rows, order = linear_sum_assignment(-overlap**2)
        aligned = overlap[rows, order]
        require(np.all(aligned != 0), 'Unresolved mode orientation')
        return order, current[:, order]*np.sign(aligned)

    def span_angle(self, previous, current, mass):
        """Largest principal angle in radians, allowing arbitrary rotations within a cluster."""
        a, b = self._weighted(previous, current, mass)
        return float(np.max(subspace_angles(a, b)))


class AlignmentBindings:
    """Shared modal assignment provider for family and offline grid comparisons."""
    def get_modal_alignment_class(self): return ModalAlignment

    def configure(self):
        super().configure()
        self.register(ModalAlignment, self.get_modal_alignment_class(), singleton=True)
