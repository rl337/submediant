"""Prescribed work on a wire and synchronized mechanical and acoustic ratios."""
from dataclasses import dataclass

import numpy as np
from scipy.signal import fftconvolve

from .component_model import require
from .felt_contact import FeltContactConfig, WirePatch


class PatchWork:
    """Energy per undamped mode after piecewise constant loading from rest."""

    def energies(self, wire: WirePatch, force_n, rate_hz: int):
        force = np.asarray(force_n, float)
        require(force.ndim == 1 and force.size and np.isfinite(force).all()
                and type(rate_hz) is int and rate_hz > 2*max(wire.mode_hz), 'Invalid patch drive')
        cycles = np.asarray(wire.mode_hz)/rate_hz
        # Integrate each rectangular hold exactly. A common half-frame shift
        # only rotates the complex impulse and does not change its energy.
        impulses = np.polynomial.polynomial.polyval(np.exp(-2j*np.pi*cycles), force)
        impulses *= np.sinc(cycles)*wire.weights()/rate_hz
        return abs(impulses)**2/(2*wire.modal_mass_kg)


@dataclass(frozen=True)
class PortRatios:
    mobility: complex
    pressure_per_velocity: complex
    output_per_pressure: complex


class PortTransfer:
    """Measurements at synchronized bridge and receiver ports."""

    def radiate(self, force_n, rate_hz: int, *, impulse_ns: float, pressure_pa):
        """Predict a linear receiver's pressure including the recorded tail.

        Each drive sample represents a constant force over one frame.
        The signed calibration impulse was applied in frame zero on the
        same clock. Preserve propagation delay and polarity at the receiver.
        """
        force = np.asarray(force_n, float)
        response = np.asarray(pressure_pa, float)
        require(type(rate_hz) is int and rate_hz > 0 and
                isinstance(impulse_ns, (int, float)) and not isinstance(impulse_ns, bool)
                and np.isfinite(impulse_ns) and impulse_ns != 0, 'Invalid impulse calibration')
        require(all(v.ndim == 1 and v.size and np.isfinite(v).all() for v in (force, response))
                and response.any(), 'Invalid board observation')
        pressure = fftconvolve(force/rate_hz, response/impulse_ns)
        require(np.isfinite(pressure).all(), 'Nonfinite radiated pressure')
        return pressure

    def separate(self, force, velocity, pressure, output, *, floor: float):
        taps = np.asarray([force, velocity, pressure, output], complex)
        require(taps.shape == (4,) and np.isfinite(taps).all() and 0 <= floor < np.inf
                and (abs(taps) > floor).all(), 'Unresolved observation')
        return PortRatios(*(taps[1:]/taps[:-1]))


class PianoPortsConfig(FeltContactConfig):
    def get_patch_work_class(self): return PatchWork
    def get_port_transfer_class(self): return PortTransfer

    def configure(self):
        super().configure()
        self.register(PatchWork, self.get_patch_work_class(), singleton=True)
        self.register(PortTransfer, self.get_port_transfer_class(), singleton=True)
