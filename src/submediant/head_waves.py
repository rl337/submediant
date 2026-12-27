"""Isolated head modes, ringing pitch trajectories and rectangular surfaces.

See the head waves study for Pajupilli, PMS, STK, NESS and PercPhysicalModel
attribution. No gain envelope is applied to the spatial spectrum.
"""
from dataclasses import dataclass
from math import ceil, isfinite, pi, sqrt, tau

import numpy as np
from pyiv import Config

from .component_model import integer, require


@dataclass(frozen=True)
class HeadPair:
    mass_kg: float
    piston_hz: float
    directional_hz: float
    cavity_n_m: float
    contrast: float
    orientation_rad: float

    def __post_init__(self):
        require(all(0 < f < np.inf for f in (self.mass_kg, self.piston_hz, self.directional_hz))
                and 0 <= self.cavity_n_m < np.inf and 0 <= self.contrast < 1
                and isfinite(self.orientation_rad), 'Invalid head pair')


class HeadResponse:
    def frequencies(self, pair: HeadPair, added_kg: float):
        """Cavity compression affects only modes with nonzero mean displacement."""
        require(0 <= added_kg < np.inf, 'Invalid entrained mass')
        piston = np.eye(2)*pair.mass_kg*(tau*pair.piston_hz)**2
        piston += pair.cavity_n_m*np.array([[1., -1.], [-1., 1.]])
        axis = np.array([np.cos(pair.orientation_rad), np.sin(pair.orientation_rad)])
        anisotropy = 2*np.outer(axis, axis)-np.eye(2)
        directional = pair.mass_kg*(tau*pair.directional_hz)**2*(
            np.eye(2)+pair.contrast*anisotropy)
        squared = np.linalg.eigvalsh(np.stack((piston, directional)))/(pair.mass_kg+added_kg)
        return np.sqrt(squared)/tau

    def ring(self, mass_kg: float, stiffness_n_m: float, cubic_n_m3: float,
             loss_per_s: float, energy_j: float, rate_hz: int, frames: int):
        """Free displacement from a velocity launch. Energy is per coordinate."""
        integer(rate_hz, 1, 768000, 'head sample rate')
        integer(frames, 1, 10000000, 'head frames')
        require(0 < mass_kg < np.inf and 0 < stiffness_n_m < np.inf and
                all(0 <= x < np.inf for x in (cubic_n_m3, loss_per_s, energy_j)),
                'Invalid head stiffness, mass, damping or launch')
        dt = 1/rate_hz
        q, v = 0., sqrt(2*energy_j/mass_kg)
        trace = np.empty(frames)

        def acceleration(x, speed):
            return -x*(stiffness_n_m+cubic_n_m3*x*x)/mass_kg-2*loss_per_s*speed

        for i in range(frames):
            trace[i] = q
            a = acceleration(q, v)
            v2 = v+dt*a/2
            b = acceleration(q+dt*v/2, v2)
            v3 = v+dt*b/2
            c = acceleration(q+dt*v2/2, v3)
            v4 = v+dt*c
            d = acceleration(q+dt*v3, v4)
            q += dt*(v+2*v2+2*v3+v4)/6
            v += dt*(a+2*b+2*c+d)/6
        require(np.isfinite(trace).all(), 'Unresolved head integration')
        return trace


class RingingModes:
    def advance(self, initial, frequencies_hz, rate_hz: int):
        """Complex modal coordinates at each left edge plus state at the final edge."""
        integer(rate_hz, 1, 768000, 'modal clock')
        state, f = np.asarray(initial, complex), np.asarray(frequencies_hz, float)
        require(f.ndim == 2 and state.shape == (f.shape[1],) and len(f) >= 2
                and state.size and np.isfinite(state).all() and ((f > 0) & (f < rate_hz/2)).all(),
                'Invalid mode states or frequency edges')
        increments = np.exp((1j*pi/rate_hz)*(f[1:]+f[:-1]))
        values = np.cumprod(np.vstack((state, increments)), axis=0)
        return values[:-1], values[-1]


@dataclass(frozen=True)
class SurfaceSheet:
    width_m: float
    height_m: float
    areal_kg_m2: float
    tension_n_m: float
    bending_nm: float

    def __post_init__(self):
        require(all(0 < x < np.inf for x in (self.width_m, self.height_m, self.areal_kg_m2))
                and 0 <= self.tension_n_m < np.inf and 0 <= self.bending_nm < np.inf
                and self.tension_n_m+self.bending_nm > 0, 'Invalid supported surface')


class SurfaceSpectrum:
    def frequency(self, sheet: SurfaceSheet, m: int, n: int, fluid_kg_m3: float = 0.):
        """Simply supported mode with incompressible half spaces on both sides."""
        require(type(m) is type(n) is int and min(m, n) > 0 and 0 <= fluid_kg_m3 < np.inf,
                'Invalid mode or exterior density')
        k = pi*sqrt((m/sheet.width_m)**2+(n/sheet.height_m)**2)
        mass = sheet.areal_kg_m2+2*fluid_kg_m3/k
        return k*sqrt((sheet.tension_n_m+sheet.bending_nm*k*k)/mass)/tau

    def retained(self, sheet: SurfaceSheet, limit_hz: float):
        """Dry spatial cutoff. Solve for squared wavenumber without cancellation."""
        require(0 < limit_hz < np.inf, 'Invalid mode cutoff')
        force = sheet.areal_kg_m2*(tau*limit_hz)**2
        t = sheet.tension_n_m
        square = 2*force/(t+sqrt(t*t+4*sheet.bending_nm*force))
        radius = sqrt(square)/pi
        result = {}
        for m in range(1, ceil(sheet.width_m*radius)+1):
            bound = sheet.height_m*sqrt(max(0., radius**2-(m/sheet.width_m)**2))
            for n in range(1, ceil(bound)+1):
                hz = self.frequency(sheet, m, n)
                if hz < limit_hz:
                    result[m, n] = hz
        return result


class PhaseReadout:
    """Observe complex motion through a known, time-varying phase offset."""

    def __init__(self, modes: RingingModes):
        self.modes = modes

    def observe(self, carrier_hz, modulator_hz, depth_rad, rate_hz: int):
        """Frequencies are sampled at edges, depth at the left of each interval."""
        carrier, modulator, depth = (np.asarray(a, float)
                                     for a in (carrier_hz, modulator_hz, depth_rad))
        require(carrier.ndim == 1 and carrier.shape == modulator.shape
                and depth.shape == (carrier.size-1,) and np.isfinite(depth).all(),
                'Unaligned phase controls')
        motion, _ = self.modes.advance([1, 1], np.column_stack((carrier, modulator)), rate_hz)
        offset = depth*motion[:, 1].imag
        return motion[:, 0]*np.exp(1j*offset), offset

    def frequency(self, observed, offset_rad, rate_hz: int):
        """Recover interval Hz with known offsets and sub-Nyquist carrier."""
        integer(rate_hz, 1, 768000, 'phase clock')
        signal, offset = np.asarray(observed, complex), np.asarray(offset_rad, float)
        require(signal.ndim == 1 and signal.size >= 2 and signal.shape == offset.shape
                and np.isfinite(signal).all() and signal.all() and np.isfinite(offset).all(),
                'Expected nonzero complex samples and aligned phase offsets')
        dry = signal*np.exp(-1j*offset)
        return np.angle(dry[1:]*dry[:-1].conj())*(rate_hz/(2*pi))


class HeadWaveConfig(Config):
    def get_phase_readout_class(self): return PhaseReadout
    def get_head_response_class(self): return HeadResponse
    def get_ringing_modes_class(self): return RingingModes
    def get_surface_spectrum_class(self): return SurfaceSpectrum

    def configure(self):
        super().configure()
        self.register(HeadResponse, self.get_head_response_class(), singleton=True)
        self.register(RingingModes, self.get_ringing_modes_class(), singleton=True)
        self.register(SurfaceSpectrum, self.get_surface_spectrum_class(), singleton=True)
        self.register(PhaseReadout, self.get_phase_readout_class(), singleton=True)
