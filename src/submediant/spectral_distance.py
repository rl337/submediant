"""Aligned transient and tail diagnostics inspired by Magenta DDSP's SpectralLoss."""
from dataclasses import dataclass

import numpy as np
from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class SpectralDifference:
    frames: int
    linear: float
    logarithmic: float


class SpectralDistance:
    """Mean absolute bin differences at one resolution on equal signed intervals.

    Compare unnormalized, one-sided magnitudes with equal bin weights. Periodic
    Hann windows start at zero, advance by a quarter window and pad on the right.
    The natural log substitutes 1e−5 only for zero, preserving quiet positive bins.
    """
    implementation_id = 'submediant.hann-magnitude-distance-v1'

    def compare(self, reference: np.ndarray, candidate: np.ndarray, size: int) -> SpectralDifference:
        require(type(size) is int and size >= 4 and size & (size-1) == 0, 'Expected power of two')
        require(reference.ndim == 1 and reference.size and reference.shape == candidate.shape
                and all(np.isrealobj(x) and np.isfinite(x).all() for x in (reference, candidate)),
                'Expected finite aligned mono observations')
        hop = size//4
        taper = np.hanning(size+1)[:-1]

        def magnitude(samples):
            padded = np.pad(samples, (0, size-1))
            frames = np.lib.stride_tricks.sliding_window_view(padded, size)[::hop]
            return np.abs(np.fft.rfft(frames*taper))

        def logarithm(values):
            return np.log(np.where(values == 0., 1e-5, values))

        a, b = magnitude(reference), magnitude(candidate)
        return SpectralDifference(len(a), float(np.mean(abs(a-b))),
                                  float(np.mean(abs(logarithm(a)-logarithm(b)))))


class SpectralDistanceConfig(Config):
    def get_spectral_distance_class(self): return SpectralDistance

    def configure(self):
        super().configure()
        self.register(SpectralDistance, self.get_spectral_distance_class(), singleton=True)
