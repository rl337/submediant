"""Fixed-end string observations and a work-conserving mechanical discretization.

PMS motivated separate transverse states and endpoint force. Pajupilli
motivated velocity relative to the pickup mount. See luthier2-polarization.md.
"""
from dataclasses import dataclass
from math import isfinite, pi, tau

import numpy as np
from pyiv import Config

from .component_model import RATE, integer, require
from .piano_hammer import PianoHammer
from .luthier_bridge import BridgeStep, MechanicalSystem, frozen


@dataclass(frozen=True)
class Aperture:
    """Rectangular sensor, with center and width in units of speaking length."""
    center: float
    width: float

    def __post_init__(self):
        require(0 < self.width <= 1 and self.width/2 <= self.center <= 1-self.width/2,
                "Aperture exceeds string length")

    def gain(self, harmonic: int) -> float:
        integer(harmonic, 1, 1024, "harmonic")
        return float(np.sin(harmonic*pi*self.center)*np.sinc(harmonic*self.width/2))


@dataclass(frozen=True)
class StringTrace:
    displacement_m: np.ndarray
    velocity_m_s: np.ndarray
    energy_j: np.ndarray


class TransverseString:
    """Independent damped modes, each starting at equilibrium with a signed velocity."""
    def launch(self, hz, initial_m_s, decay_per_s: float, mass_kg: float, frames: int) -> StringTrace:
        frequencies = np.asarray(hz, dtype=float)
        speeds = np.asarray(initial_m_s, dtype=float)
        require(frequencies.ndim == 1 and frequencies.size and speeds.shape == frequencies.shape
                and np.isfinite(speeds).all() and ((0 < frequencies) & (frequencies < RATE/2)).all()
                and 0 <= decay_per_s < float("inf") and 0 < mass_kg < float("inf"),
                "Invalid transverse modes")
        integer(frames, 1, RATE*240, "string duration")
        t = np.arange(frames)/RATE
        omega = tau*frequencies[:, None]
        envelope = speeds[:, None]*np.exp(-decay_per_s*t)
        x = envelope*np.sin(omega*t)/omega
        v = envelope*np.cos(omega*t)-decay_per_s*x
        energy = mass_kg/2*np.sum(v*v+(omega**2+decay_per_s**2)*x*x, axis=0)
        require(np.isfinite(energy).all(), "Nonfinite string energy")
        return StringTrace(x, v, energy)

    def pickup(self, velocity_m_s, aperture: Aperture, harmonic: int,
               translation_m_s=0., mount_m_s=0.):
        """Observe projected velocity relative to an independently moving mount."""
        return aperture.gain(harmonic)*velocity_m_s + translation_m_s - mount_m_s

    def propagate(self, signal, distance_m: float, speed_m_s: float) -> np.ndarray:
        """Point-source proxy with inverse-distance gain and whole-frame flight."""
        require(isfinite(distance_m) and isfinite(speed_m_s) and distance_m > 0 and speed_m_s > 0,
                "Invalid propagation")
        delay = round(RATE*distance_m/speed_m_s)
        return np.pad(np.asarray(signal)/distance_m, (delay, 0))

    def harmonic(self, aperture: Aperture, mode: int, frequency_hz: float, phase_rad):
        """Point displacement per amplitude, normalized endpoint force and aperture speed per amplitude."""
        phase = np.asarray(phase_rad)
        require(isfinite(frequency_hz) and frequency_hz > 0 and np.isfinite(phase).all(),
                "Invalid mode observation")
        velocity = self.pickup(-tau*frequency_hz*np.sin(phase), aperture, mode)
        point = np.sin(mode*pi*aperture.center)*np.cos(phase)
        return point, mode*pi*np.cos(phase), velocity


class MidpointBridge:
    """Implicit midpoint step using the same state and force ports as BridgeSolver."""
    def compile(self, system: MechanicalSystem) -> BridgeStep:
        n = len(system.mass)
        zero = np.zeros_like(system.mass)
        identity = np.eye(n)
        inertia = np.block([[identity, zero], [zero, system.mass]])
        half = np.block([[zero, identity], [-system.stiffness, -system.damping]])/(2*RATE)
        drive = np.vstack((np.zeros_like(system.ports), system.ports))/RATE
        return BridgeStep(frozen(np.linalg.solve(inertia-half, inertia+half)),
                          frozen(np.linalg.solve(inertia-half, drive)))


class ResponseConfig(Config):
    def get_response_hammer(self): return PianoHammer()
    def get_transverse_string_class(self): return TransverseString
    def get_midpoint_bridge_class(self): return MidpointBridge

    def configure(self):
        super().configure()
        self.register_instance(PianoHammer, self.get_response_hammer())
        self.register(TransverseString, self.get_transverse_string_class(), singleton=True)
        self.register(MidpointBridge, self.get_midpoint_bridge_class(), singleton=True)
