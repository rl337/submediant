"""Observed impulse responses and independent event channels on one common clock."""
import numpy as np
from scipy.signal import fftconvolve

from .component_model import require
from .string_release import StringReleaseConfig


class BridgeTransfer:
    """A causal linear receiver with one measured kernel per force component."""

    def response(self, kernels, drive):
        h, x = (np.asarray(a, float) for a in (kernels, drive))
        require(h.ndim == x.ndim == 2 and len(h) == len(x) and h.size and x.size
                and np.isfinite(h).all() and np.isfinite(x).all(),
                'Expected a finite impulse response for each input')
        return fftconvolve(h, x, axes=1).sum(axis=0)[:x.shape[1]]

    def events(self, markers):
        """First asserted sample of each dedicated marker, with no audio alignment."""
        x = np.asarray(markers, float)
        require(x.ndim == 2 and x.size and np.isfinite(x).all()
                and ((x == 0) | (x == 1)).all() and (x == 1).any(axis=1).all(),
                'Missing or invalid event channel')
        return tuple(map(int, x.argmax(axis=1)))


class StringPortsConfig(StringReleaseConfig):
    def get_bridge_transfer_class(self): return BridgeTransfer

    def configure(self):
        super().configure()
        self.register(BridgeTransfer, self.get_bridge_transfer_class(), singleton=True)
