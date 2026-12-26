"""Low-order bore identification, calibrated probes and lip stability."""
from dataclasses import dataclass
from math import cos, pi, sin

import numpy as np
from scipy.integrate import quad, solve_ivp
from scipy.linalg import expm
from scipy.optimize import brentq
from pyiv import Config

from .component_model import require
from .reference_outlet import ModalSeparation
from .wind_feedback import InterfaceWaves, WaveSeparator


class CurvatureSeparator:
    """Correct the local plane wave average on a uniform lossless staggered grid."""
    def __init__(self, projection: WaveSeparator):
        self.projection = projection

    def separate(self, pressure_pa, flow_m3_s, impedance_pa_s_m3, courant=.975):
        waves = self.projection.separate(pressure_pa, flow_m3_s, impedance_pa_s_m3)
        require(0 < courant <= 1, 'Invalid Courant number')
        # Rest before the first pair. Extrapolate curvature half a tick forward.
        mean = np.asarray(pressure_pa).mean(axis=1)
        second = np.diff(np.pad(mean, (2, 0)), n=2)
        bias = (1+courant**-2)*(1.5*second[1:]-.5*second[:-1])/16
        return InterfaceWaves(waves.outgoing_pa-bias, waves.incoming_pa-bias)


@dataclass(frozen=True)
class Resonance:
    pole: complex
    residue: complex

    def response(self, frequencies_hz):
        s = 2j*pi*np.asarray(frequencies_hz)
        return self.residue/(s-self.pole) + self.residue.conjugate()/(s-self.pole.conjugate())


class BoreIdentifier:
    """Fit a strictly proper, real rational function of known order."""
    def __init__(self, separation: ModalSeparation):
        self.separation = separation

    def fit(self, frequencies_hz, response, pairs: int) -> tuple[Resonance, ...]:
        hz = np.asarray(frequencies_hz, float)
        y = np.asarray(response, complex)
        require(type(pairs) is int and pairs > 0 and hz.ndim == 1 and y.shape == hz.shape
                and len(hz) >= 2*pairs and np.all(hz > 0) and np.isfinite(hz).all()
                and np.isfinite(y).all(), 'Invalid bore spectrum')
        order = 2*pairs
        s = 1j*hz/hz.mean()
        powers = s[:, None]**np.arange(order)
        system = np.column_stack((powers, -y[:, None]*powers))
        rhs = y*s**order
        solution, _, rank, _ = np.linalg.lstsq(np.vstack((system.real, system.imag)),
                                               np.r_[rhs.real, rhs.imag], rcond=None)
        require(rank == 2*order, 'Unresolved rational fit')
        roots = np.roots(np.r_[1., solution[order:][::-1]])*(2*pi*hz.mean())
        poles = sorted(roots[roots.imag > 0], key=lambda p: p.imag)
        require(len(poles) == pairs, 'Expected oscillatory pairs')
        modes = self.separation.fit(hz, y, poles)
        return tuple(Resonance(complex(p), m.residue) for p, m in zip(poles, modes))


@dataclass(frozen=True)
class ProbeCalibration:
    inverse: np.ndarray
    sensitivity: float
    characteristic: float

    def estimate(self, channels, channel_error_pa: float):
        """Return impedance and an absolute error bound, assuming exact calibration."""
        values = np.asarray(channels, complex)
        require(values.ndim == 2 and values.shape[1] == self.inverse.shape[1]
                and np.isfinite(values).all() and channel_error_pa >= 0, 'Invalid observations')
        pressure, scaled_flow = self.inverse @ values.T
        error = np.sqrt(values.shape[1])*channel_error_pa/self.sensitivity
        require(np.all(abs(scaled_flow) > error), 'Unresolved flow')
        ratio = pressure/scaled_flow
        bound = error*(1+abs(ratio))/(abs(scaled_flow)-error)
        return self.characteristic*ratio, self.characteristic*bound


class PressureProbe:
    def calibrate(self, states_pa, channels_pa, characteristic: float) -> ProbeCalibration:
        states, values = (np.asarray(x, complex) for x in (states_pa, channels_pa))
        require(states.ndim == values.ndim == 2 and states.shape[1] == 2
                and len(states) == len(values) >= 2 and values.shape[1] >= 2
                and np.isfinite(states).all() and np.isfinite(values).all()
                and np.isfinite(characteristic) and characteristic > 0, 'Invalid calibration')
        gains, _, rank, _ = np.linalg.lstsq(states, values, rcond=None)
        require(rank == 2 and np.linalg.matrix_rank(gains) == 2, 'Deficient calibration')
        return ProbeCalibration(np.linalg.pinv(gains.T), np.linalg.svd(gains, compute_uv=False)[-1],
                                characteristic)


@dataclass(frozen=True)
class LipSystem:
    bore_hz: float
    lip_hz: float
    cup_ml: float
    phase_rad: float

    def __post_init__(self):
        require(self.bore_hz > 0 and self.lip_hz > 0 and self.cup_ml >= 0 and
                np.isfinite([self.bore_hz, self.lip_hz, self.cup_ml, self.phase_rad]).all(),
                'Invalid lip system')

    @property
    def aperture(self):
        return np.array([cos(self.phase_rad), self.lip_hz/self.bore_hz*sin(self.phase_rad)])

    def matrix(self, pressure_pa):
        w, lip = 2*pi*self.bore_hz, 2*pi*self.lip_hz
        matrix = np.array([[-40, w, *(pressure_pa/30*self.aperture)], [-w, 0, 0, 0],
                           [0, 0, 0, lip], [-lip, 0, -lip, -.24*lip]])
        matrix[0] /= 1+self.cup_ml/50
        return matrix

    def leading(self, pressure_pa):
        roots, vectors = np.linalg.eig(self.matrix(pressure_pa))
        index = np.argmax(roots.real)
        return roots[index], vectors[:, index]/vectors[0, index]


class LipStability:
    """Single bore mode with an outward lip and optional isotropic saturation."""
    def threshold(self, system: LipSystem, ceiling_pa: float):
        pressure = brentq(lambda p: system.leading(p)[0].real, 0, ceiling_pa)
        return pressure, system.leading(pressure)[0].imag/(2*pi)

    def forced(self, system: LipSystem, rate: int, frames: int):
        matrix = system.matrix(0)
        matrix[0, 0] = 0
        matrix[0, 1] = 2*pi*system.bore_hz
        step = expm(matrix/rate)
        state = np.array([1., 0., 0., 0.])
        aperture = system.aperture
        output = np.empty(frames)
        for i in range(frames):
            output[i] = aperture @ state[2:]
            state = step @ state
        return output

    def cycle(self, system: LipSystem, pressure_pa: float, saturation: float):
        root, mode = system.leading(pressure_pa)
        require(root.real > 0 and root.imag > 0 and saturation > 0, 'No stable cycle')
        period = 2*pi/root.imag

        # The reciprocal squared amplitude obeys a scalar linear equation.
        def source(t):
            direction = (mode*np.exp(1j*root.imag*t)).real
            return np.exp(-2*root.real*(period-t))*(direction @ direction)

        inverse = 2*saturation*quad(source, 0, period)[0]/(-np.expm1(-2*root.real*period))
        return period, mode.real/np.sqrt(inverse)

    def attack(self, system: LipSystem, start_pa: float, end_pa: float, ramp_s: float,
               hold_s: float, seed_pa: float, crossing_pa: float, saturation: float):
        require(ramp_s > 0 and hold_s >= 0 and 0 < seed_pa < crossing_pa and saturation >= 0,
                'Invalid attack')
        base = system.matrix(start_pa)
        change = system.matrix(end_pa)-base
        initial = seed_pa*system.leading(start_pa)[1].real

        def rhs(t, state):
            matrix = base + min(1., t/ramp_s)*change
            return matrix @ state - saturation*(state @ state)*state

        def crossing(t, state):
            return abs(state[0])-crossing_pa

        crossing.terminal = True
        result = solve_ivp(rhs, (0, ramp_s+hold_s), initial, events=crossing, method='DOP853',
                           rtol=1e-9, atol=1e-13, max_step=1/(16*max(system.bore_hz, system.lip_hz)))
        require(result.success, 'Attack integration failed')
        return float(result.t_events[0][0]) if result.t_events[0].size else None


class PressureConfig(Config):
    def get_carrier_pressure_class(self): return CarrierPressure
    def get_curvature_separator_class(self): return CurvatureSeparator
    def get_pressure_probe_class(self): return PressureProbe
    def get_bore_identifier_class(self): return BoreIdentifier
    def get_lip_stability_class(self): return LipStability

    def configure(self):
        super().configure()
        self.register(CarrierPressure, self.get_carrier_pressure_class(), singleton=True)
        self.register(CurvatureSeparator, self.get_curvature_separator_class(), singleton=True)
        self.register(PressureProbe, self.get_pressure_probe_class(), singleton=True)
        self.register(BoreIdentifier, self.get_bore_identifier_class(), singleton=True)
        self.register(LipStability, self.get_lip_stability_class(), singleton=True)


class CarrierPressure:
    """Estimate pressure on the flow clock for a narrowband traveling wave."""
    def align(self, pairs_pa, frequency_hz: float, rate_hz: int, courant: float):
        p = np.asarray(pairs_pa, dtype=float)
        require(p.ndim == 2 and p.shape[1] == 2 and len(p) > 1 and np.isfinite(p).all()
                and 0 < courant <= 1 and 0 < frequency_hz < rate_hz*courant/2,
                'Invalid carrier or pressure grid')
        half = pi*frequency_hz/rate_hz
        attenuation = cos(half)*cos(half/courant)
        require(attenuation > 1e-6, 'Unresolved carrier')
        mean = p.mean(axis=1)
        return (mean[1:]+mean[:-1])/(2*attenuation)
