"""Prescribed work on a wire and synchronized mechanical and acoustic ratios."""
from dataclasses import dataclass

import numpy as np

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
    """Ratios at one frequency with a common window and phase reference."""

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
