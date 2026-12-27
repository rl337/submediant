"""Evaluate fixed observation filters without retaining recordings or fitted taps."""
from dataclasses import dataclass
from math import isfinite, sqrt

import numpy as np

from .component_model import require
from .equipment_dsp import CabinetToneFilter
from .luthier_acoustic_models import AcousticModelConfig, StationaryEnvelope


@dataclass(frozen=True)
class SpectrumPair:
    """Total powers and the inner product of two aligned magnitude spectra."""
    reference: float
    candidate: float
    overlap: float

    def __post_init__(self):
        require(all(isfinite(p) and p > 0 for p in (self.reference, self.candidate))
                and isfinite(self.overlap) and 0 <= self.overlap <= self.scale*(1+1e-14),
                'Invalid spectral moments')

    @property
    def scale(self):
        return sqrt(self.reference)*sqrt(self.candidate)

    @classmethod
    def measure(cls, reference: np.ndarray, candidate: np.ndarray):
        require(reference.ndim == 1 and reference.shape == candidate.shape
                and np.all(reference >= 0) and np.all(candidate >= 0), 'Invalid spectral powers')
        return cls(float(reference.sum()), float(candidate.sum()),
                   float(np.sqrt(reference) @ np.sqrt(candidate)))


class FilterTransfer:
    def __init__(self, envelope: StationaryEnvelope):
        self.envelope = envelope

    def errors(self, pair: SpectrumPair) -> tuple[float, float]:
        """Normalized shape and full magnitude errors in percent of reference."""
        shape = sqrt(max(0., 1.-pair.overlap/pair.scale))
        relative_level = sqrt(pair.candidate)/sqrt(pair.reference)
        magnitude = sqrt((relative_level-1.)**2 + 2*relative_level*shape**2)
        return 100*shape, 100*magnitude

    def apply(self, samples: np.ndarray, taps: np.ndarray) -> np.ndarray:
        """Compensate the center delay and preserve the input support."""
        self._check_taps(taps)
        require(samples.ndim == 1 and samples.size and np.isfinite(samples).all(), 'Invalid signal')
        delay = taps.size//2
        device = CabinetToneFilter(taps)
        signal = device.process((), {'in': samples}, samples.size + 2*delay).outputs['out']
        return signal[delay:delay+samples.size]

    def smooth(self, taps: np.ndarray, fft_size: int) -> np.ndarray:
        """Estimate a broad log magnitude and reconstruct a centered impulse response."""
        self._check_taps(taps)
        require(type(fft_size) is int and fft_size >= taps.size and fft_size % 2 == 0,
                'Expected an even transform covering all taps')
        gain = np.maximum(abs(np.fft.rfft(taps, n=fft_size)), 1e-8)
        db = self.envelope.estimate(20*np.log10(gain))
        response = np.fft.irfft(10**(db/20), n=fft_size)
        return np.roll(response, taps.size//2)[:taps.size]

    @staticmethod
    def _check_taps(taps):
        require(taps.ndim == 1 and taps.size % 2 and np.isfinite(taps).all(), 'Invalid FIR taps')


class ListeningPair:
    """RMS match aligned signals, retaining polarity, duration and relative timing."""

    def match(self, first, second):
        a, b = (np.asarray(x, float) for x in (first, second))
        require(a.ndim == 1 and a.shape == b.shape and a.size, 'Expected equal mono support')
        signals = np.stack((a, b))
        levels = np.linalg.norm(signals, axis=1)
        require(np.isfinite(levels).all() and (levels > 0).all(), 'Invalid listening levels')
        signals /= levels[:, None]
        pair = (signals*(.5/np.abs(signals).max())).astype(np.float32)
        require(not np.array_equal(*pair), 'Identical listening alternatives')
        return pair


class FilterTransferConfig(AcousticModelConfig):
    def get_listening_pair_class(self): return ListeningPair
    def get_filter_transfer_class(self): return FilterTransfer

    def configure(self):
        super().configure()
        self.register(ListeningPair, self.get_listening_pair_class(), singleton=True)
        self.register(FilterTransfer, self.get_filter_transfer_class(), singleton=True)
