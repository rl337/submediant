"""AIR06. Stability of free tongues in a shared inertive air path."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from math import asinh, hypot, sqrt, tau
from pathlib import Path

import numpy as np

from .component_model import require


@dataclass(frozen=True)
class Slot:
    clearance_um: float
    active_hz: int
    passive_hz: int
    sign: int
    offset_um: float = 250

    def displacement(self, pressure):
        return -self.offset_um*1e-6 + pressure*S/K


W, L, S, K, Q, M = .0024, .015, 12e-6, 100., 40., 2400.
CASES = tuple(Slot(g, *order) for order in ((280, 335, 1), (335, 280, -1))
              for g in (25, 50, 100))
RAMP = np.arange(1., 1002., 10.)
LOADS = np.linspace(0., 1., 11)
PROTOCOL = dict(
    id='AIR06-v1', source='Local synthetic characteristic polynomial and integrated slot geometry',
    width_m=W, length_m=L, swept_m2=S, stiffness_n_m=K, quality=Q, air_kg_m4=M,
    density_kg_m3=1.2, pressure_grid_pa=[1, 1001, 10], bend_pressure_pa=600,
    hypothesis='Side leakage reduces threshold error. Passive tongue reduces bend-span error.',
    rule='Every quasistatic ramp crosses once. Reduce onset error vs tip-only, absolute <=1 Pa. '
    'Reduce bend-span error vs isolated tongue to <=0.001 cent without moving isolated pitch '
    'by over 0.001 cent. Static signed flow relative error <=1e-8 at all offsets. '
    'Silence at zero displacement refutes leakage. Missing target crossings are inconclusive.')


def area(g, z, sides):
    """Perimeter opening and slope for a straight tilted tongue, zero-thickness plate."""
    r = hypot(g, z)
    if not sides:
        return W*r, W*z/r
    if z == 0:
        return (W+2*L)*g, 0.
    q = g*g*asinh(z/g)/z
    return W*r + L*(r+q), W*z/r + L*(r-q)/z


def characteristic(slot, pressure, load, sides):
    a, slope = area(slot.clearance_um*1e-6, slot.displacement(pressure), sides)
    speed = sqrt(2*pressure/1.2)
    conductance, derivative = a/(1.2*speed), slope*speed
    w, other = tau*slot.active_hz, tau*slot.passive_hz
    primary = np.array([1., w/Q, w*w])
    secondary = np.array([1., other/Q, other*other])
    # Flow = Gp + Dx + Sx' + load Sy'. Pressure = -M times flow derivative.
    poly = np.polyadd(np.polymul([M*conductance, 1], primary),
                      [M*S*w*w*S/K, M*S*w*w*derivative/K, 0.])
    if load:
        poly = np.polyadd(np.polymul(poly, secondary),
                          np.polymul(primary, [M*(load*S*other)**2/K, 0., 0.]))
    return active_mode(np.roots(poly), slot)


def active_mode(poles, slot):
    oscillating = [p for p in poles if p.imag > 0]
    require(oscillating, 'Missing oscillatory mode')
    pole = min(oscillating, key=lambda p: abs(p.imag/tau-slot.active_hz))
    return float(pole.real), float(pole.imag/tau)


def observe(slot, mode, paired):
    slopes = np.array([mode(slot, p, 0.)[0] for p in RAMP])
    starts = np.flatnonzero(np.diff(np.signbit(slopes)))
    require(len(starts) == 1 and slopes[0] < 0, 'Missing unique crossing')
    i = int(starts[0])
    onset = RAMP[i] - 10*slopes[i]/(slopes[i+1]-slopes[i])
    poles = [mode(slot, 600., coupling if paired else 0.) for coupling in LOADS]
    require(all(row[0] > 0 for row in poles), 'Bend requires growing mode')
    hz = np.array([row[1] for row in poles])
    return dict(onset_pa=float(onset)*slot.sign, bracket_pa=(slot.sign*RAMP[i:i+2]).tolist(),
                growth_per_s=slopes.tolist(), hz=hz.tolist(),
                span_cents=float(1200*np.log2(max(hz)/min(hz))))


def static_cases():
    rows = []
    for g in (25, 50, 100):
        for z in (-100, -10, 0, 10, 100):
            for p in (-600., 600.):
                speed = np.sign(p)*sqrt(2*abs(p)/1.2)
                values = [float(speed*area(g*1e-6, z*1e-6, sides)[0]) for sides in (False, True)]
                rows.append(dict(clearance_um=g, offset_um=z, pressure_pa=p,
                                 tip_m3_s=values[0], target_m3_s=values[1]))
    return rows


class ClearanceMeasurement:
    def baseline(self):
        rows = []
        for slot in CASES:
            target = observe(slot, lambda s, p, l: characteristic(s, p, l, True), True)
            tip = observe(slot, lambda s, p, l: characteristic(s, p, l, False), False)
            rows.append(dict(slot=asdict(slot), target=target, tip=tip))
        return dict(protocol=PROTOCOL, cases=rows, static=static_cases(),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ClearanceStudyConfig:
    def get_clearance_measurement_class(self): return ClearanceMeasurement

    def get_clearance_solver_class(self):
        from .luthier_clearance_trial import ClearanceSolver
        return ClearanceSolver

    def get_clearance_trial_class(self):
        from .luthier_clearance_trial import ClearanceTrial
        return ClearanceTrial

    def configure_clearance(self):
        from .luthier_clearance_trial import ClearanceSolver, ClearanceTrial
        self.register(ClearanceMeasurement, self.get_clearance_measurement_class(), singleton=True)
        self.register(ClearanceSolver, self.get_clearance_solver_class(), singleton=True)
        self.register(ClearanceTrial, self.get_clearance_trial_class(), singleton=True)
