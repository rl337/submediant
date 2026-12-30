"""Numerical controls for mechanical and scattering ports.

Spatial footprint and delay loss studies credit jaxdiffmodal and flamo in
docs/inspiration/luthier2-ports.md. Implementations use native SI units.
"""
from dataclasses import dataclass

import numpy as np
from pyiv import Config

from .component_model import RATE, integer, require
from .luthier_bridge import BridgeStep, MechanicalSystem, PANEL_ORDERS, Soundboard, frozen
from .piano_panel_radiation import AIR_DENSITY, SOUND_SPEED, sine_integral


class HeldMidpoint:
    """Compose midpoint substeps without changing the external force clock."""
    def compile(self, system: MechanicalSystem, subdivisions: int) -> BridgeStep:
        integer(subdivisions, 1, 128, 'midpoint subdivisions')
        n, ports = system.ports.shape
        half = np.zeros((2*n+ports, 2*n+ports))
        half[:n, n:2*n] = np.eye(n)
        loads = np.column_stack((-system.stiffness, -system.damping, system.ports))
        half[n:2*n] = np.linalg.solve(system.mass, loads)
        half /= 2*RATE*subdivisions
        eye = np.eye(len(half))
        step = np.linalg.matrix_power(np.linalg.solve(eye-half, eye+half), subdivisions)
        return BridgeStep(frozen(step[:2*n, :2*n]), frozen(step[:2*n, 2*n:]))


@dataclass(frozen=True)
class ModalLoad:
    force_n: np.ndarray
    slope_n_m: np.ndarray
    resultant_n: float


class PlateContact:
    """Project a circular cosine patch onto peak-normalized simply supported modes."""
    def project(self, intervals: tuple[int, int], spacing_m: float, center_m: tuple[float, float],
                diameter_m: float, force_n: float, modes: tuple[tuple[int, int], ...]) -> ModalLoad:
        nx, ny = intervals
        integer(nx, 1, 2048, 'plate columns')
        integer(ny, 1, 2048, 'plate rows')
        cx, cy = center_m
        require(np.isfinite([cx, cy, diameter_m, spacing_m, force_n]).all()
                and diameter_m > 0 and spacing_m > 0 and modes
                and 0 <= cx <= nx*spacing_m and 0 <= cy <= ny*spacing_m,
                'Invalid contact geometry or force')
        x, y = np.ogrid[:nx+1, :ny+1]
        dx = x*spacing_m-cx
        r = np.hypot(dx, y*spacing_m-cy)
        k = 2*np.pi/diameter_m
        inside = r < diameter_m/2
        weights = np.where(inside, np.cos(.5*k*r)**2, 0.)
        total = weights.sum()
        require(total > 0, 'Unresolved contact')
        # d cos²(kr/2)/d cx including the removable singularity at the center.
        derivative = np.where(inside, .5*k*k*dx*np.sinc(k*r/np.pi), 0.)
        weights /= total
        slope = (derivative - weights*derivative.sum())/total
        forces, slopes = [], []
        for m, n in modes:
            integer(m, 1, nx-1, 'mode x')
            integer(n, 1, ny-1, 'mode y')
            shape = np.sin(np.pi*m*x/nx)*np.sin(np.pi*n*y/ny)
            forces.append(force_n*np.sum(weights*shape))
            slopes.append(force_n*np.sum(slope*shape))
        return ModalLoad(frozen(forces), frozen(slopes), float(force_n*weights.sum()))


@dataclass(frozen=True)
class WaveTrace:
    outgoing: np.ndarray
    stored_energy: np.ndarray


class DelayLattice:
    """Circulate power-normalized waves with uniform loss per second."""
    def impulse(self, delays: tuple[int, ...], scattering: np.ndarray, source: np.ndarray,
                decay_db_s: float, frames: int) -> WaveTrace:
        n = len(delays)
        integer(n, 1, 64, 'wave channels')
        integer(frames, 1, 10_000_000, 'wave frames')
        for lag in delays:
            integer(lag, 1, 1_000_000, 'propagation delay')
        require(scattering.shape == (n, n) and np.isrealobj(scattering)
                and np.allclose(scattering.T @ scattering, np.eye(n), rtol=0., atol=1e-12),
                'Expected orthogonal scattering')
        require(source.shape == (n,) and np.isrealobj(source) and np.isfinite(source).all()
                and np.isfinite(decay_db_s) and decay_db_s >= 0, 'Invalid source or loss')
        gain = 10**(-decay_db_s/(20*RATE))
        waves = [np.zeros(lag) for lag in delays]
        outgoing = np.zeros((frames, n))
        energy = np.zeros(frames)
        for t in range(frames):
            incoming = np.empty(n)
            for i, wave in enumerate(waves):
                wave *= gain
                incoming[i] = wave[t % len(wave)]
            outgoing[t] = scattering @ incoming if t else source
            for i, wave in enumerate(waves):
                wave[t % len(wave)] = outgoing[t, i]
                energy[t] += wave @ wave
        return WaveTrace(frozen(outgoing), frozen(energy))


class BaffledPanelReceiver:
    """Far-field pressure from a baffled flat plate with sine mode shapes."""

    def coefficients(self, board: Soundboard, frequencies_hz, view_xy: tuple[float, float],
                     distance_m: float):
        """Return complex Pa per m/s in the assembled panel coordinate order.

        Positive harmonic time convention, distance from the (0, 0) corner.
        Apply to panel velocities only, after backprojecting any reduced basis.
        The caller chooses a distance in the far field of the aperture.
        """
        hz = np.asarray(frequencies_hz, float)
        view = np.asarray(view_xy, float)
        require(type(board) is Soundboard and hz.ndim == 1 and hz.size > 0
                and np.all((hz > 0) & (hz <= RATE/2))
                and view.shape == (2,) and view @ view <= 1.
                and type(distance_m) in (int, float) and np.isfinite(distance_m) and distance_m > 0,
                'Invalid panel observation')
        wave = 2*np.pi*hz/SOUND_SPEED
        m, n = np.asarray(PANEL_ORDERS).T
        area = (sine_integral(m, board.length_m, wave*view[0])
                * sine_integral(n, board.width_m, wave*view[1]))
        propagation = 1j*AIR_DENSITY*hz*np.exp(-1j*wave*distance_m)/distance_m
        return propagation[:, None]*area


class ModalPortsConfig(Config):
    def get_panel_receiver_class(self): return BaffledPanelReceiver
    def get_held_midpoint_class(self): return HeldMidpoint
    def get_plate_contact_class(self): return PlateContact
    def get_delay_lattice_class(self): return DelayLattice

    def configure(self):
        super().configure()
        self.register(BaffledPanelReceiver, self.get_panel_receiver_class(), singleton=True)
        self.register(HeldMidpoint, self.get_held_midpoint_class(), singleton=True)
        self.register(PlateContact, self.get_plate_contact_class(), singleton=True)
        self.register(DelayLattice, self.get_delay_lattice_class(), singleton=True)
