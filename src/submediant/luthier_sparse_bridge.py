"""Sparse bridge attachment inspired by Resonant Grand's physical pins."""

import numpy as np

from .component_model import require
from .luthier_bridge import BridgeAssembler, frozen


class MomentBridge(BridgeAssembler):
    """Fit nonnegative nodal masses to the 64-pin moments, interpolate each axis."""
    implementation_id = 'submediant.cubic-bridge-moments-v1'

    def pin_masses(self, board):
        if board.pins == 64:
            return super().pin_masses(board)
        x = np.linspace(-1.,1.,board.pins)
        dense = np.linspace(-1.,1.,64)
        degree = min(6,board.pins-1)
        target = np.vander(dense,degree+1).mean(axis=0)
        weights = np.linalg.lstsq(np.vander(x,degree+1).T,target,rcond=None)[0]
        require(min(weights)>=0, 'Negative bridge quadrature mass')
        return weights*board.bridge_kg

    def attachment(self, pins, position):
        if len(pins)<4:
            return super().attachment(pins,position)
        t = position*(len(pins)-1)
        start = min(max(0,int(t)-1),len(pins)-4)
        x = t-start
        # Four-point Lagrange basis on the chosen local stencil.
        weights = [-(x-1)*(x-2)*(x-3)/6, x*(x-2)*(x-3)/2,
                   -x*(x-1)*(x-3)/2, x*(x-1)*(x-2)/6]
        return np.tensordot(weights,pins[start:start+4],axes=1)


class PreparedMomentBridge(MomentBridge):
    """Reuse one immutable pin layout and mass quadrature within this assembler."""
    implementation_id = 'submediant.prepared-bridge-moments-v1'

    def __init__(self):
        self._prepared = None

    def _pin_factors(self, board, indices, size):
        key = board, indices, size
        previous = self._prepared
        if previous is not None and previous[0] == key:
            return previous[1]
        pins, masses = super()._pin_factors(board, indices, size)
        factors = frozen(pins), frozen(masses)
        self._prepared = key, factors
        return factors
