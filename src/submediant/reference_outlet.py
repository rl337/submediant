"""Separate measured complex responses into contributions at known modal poles.

Inspired by Frédéric Ablitzer's PeakPickingTools. The fit uses partial fractions
rather than polynomial numerators. See docs/inspiration/luthier2-reference-controls.md.
"""
from dataclasses import dataclass

import numpy as np
from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class ModalPeak:
    frequency_hz: float
    residue: complex


class ModalSeparation:
    """Estimate positive-frequency residues on an ascending observation grid."""

    def fit(self, frequencies_hz: np.ndarray, response: np.ndarray,
            poles_rad_s: np.ndarray) -> tuple[ModalPeak, ...]:
        hz = np.asarray(frequencies_hz)
        poles = np.asarray(poles_rad_s, dtype=complex)
        measured = np.asarray(response, dtype=complex)
        require(hz.ndim == 1 and np.isrealobj(hz) and np.isfinite(hz).all()
                and (hz >= 0).all() and (hz[1:] > hz[:-1]).all(), 'Invalid frequency grid')
        require(measured.shape == hz.shape and np.isfinite(measured).all(), 'Invalid response')
        require(poles.ndim == 1 and len(poles) and np.isfinite(poles).all()
                and (poles.real < 0).all() and (poles.imag > 0).all(), 'Invalid modal poles')
        # Fit both members independently, then pair their contributions for peak picking.
        basis = 1/(2j*np.pi*hz[:, None] - np.r_[poles, poles.conj()])
        weights, _, rank, _ = np.linalg.lstsq(basis, measured, rcond=None)
        require(rank == basis.shape[1], 'Unresolved modal poles')
        terms = basis*weights
        count = len(poles)
        peak = np.argmax(abs(terms[:, :count] + terms[:, count:]), axis=0)
        return tuple(ModalPeak(float(hz[index]), complex(weight))
                     for index, weight in zip(peak, weights[:count], strict=True))


class OutletConfig(Config):
    def get_modal_separation_class(self): return ModalSeparation

    def configure(self):
        super().configure()
        self.register(ModalSeparation, self.get_modal_separation_class(), singleton=True)
