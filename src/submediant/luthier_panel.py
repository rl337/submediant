"""Integrate the reinforcement over its physical footprint."""
import math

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
