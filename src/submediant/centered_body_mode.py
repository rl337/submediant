"""Shared centered biquad for bowed-body amplitude responses."""
from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np

from .component_model import RATE


@dataclass(frozen=True)
class CenteredBodyMode(ABC):
    """Frequency in Hz, amplitude T60 in seconds and linear center gain."""

    frequency: float
    t60: float
    gain: float

    @abstractmethod
    def __post_init__(self):
        """Enforce the application-specific parameter bounds."""

    def coefficients(self):
        theta = 2*np.pi*self.frequency/RATE
        rho = 10**(-3/(RATE*self.t60))
        a = np.array([1., -2*rho*np.cos(theta), rho*rho])
        b = np.array([1., 0., -1.])
        z = np.exp(-1j*theta*np.arange(3))
        b *= self.gain/abs(np.dot(b,z)/np.dot(a,z))
        return b,a
