"""XK04, XK05 and P02c. Independent pinned-wire and axial support references."""
from dataclasses import dataclass
from hashlib import sha256
import json
from math import log, pi, sqrt
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from .component_model import require
from .luthier_damper_trial import DamperTrial
from .piano_string_scale import PianoStringScale, PianoWire


PROTOCOL = dict(id='XK04-v1', radii_mm=[.45, .60, .75], length_m=1.65, density_kg_m=.025,
                fundamental_hz=55., young_pa=200e9, support_hz=125., loss_tangent=.002,
                t60_s=8., slope=.001, velocity_m_s=[.15, .30, .60], cycles=4, samples_per_cycle=128,
                hypothesis='Core bending increases stretch and bending loss. Reciprocal axial force '
                'takes transverse energy. Isolated HIT05 pad position selects fourth-mode decay.',
                scope='Local synthetic pinned wire, lossless axial support and separate HIT05 fixture.',
                pitch_limit_cents=.0001, rate_limit_per_s=1e-5, trajectory_limit=1e-5,
                refinement_limit=1e-7, energy_limit=1e-7, minimum_transfer=1e-6, minimum_peak_n=1e-5)


@dataclass(frozen=True)
class Wire:
    radius_mm: float

    @property
    def rigidity(self):
        return PROTOCOL['young_pa']*pi*(self.radius_mm*.001)**4/4

    @property
    def stiffness(self):
        return PROTOCOL['young_pa']*pi*(self.radius_mm*.001)**2/PROTOCOL['length_m']


def wire_reference(wire, cells):
    p = PROTOCOL
    n = np.arange(1, 9)
    k2 = (2*cells*np.sin(n*pi/(2*cells))/p['length_m'])**2
    tension = p['density_kg_m']*(2*pi*p['fundamental_hz'])**2/k2[0]-wire.rigidity*k2[0]
    bend = wire.rigidity*k2**2
    omega = np.sqrt((tension*k2+bend)/p['density_kg_m'])
    loss = p['loss_tangent']*bend/(2*p['density_kg_m']*omega)
    return omega/(2*pi), loss


def wire_row(wire):
    p = PROTOCOL
    length, hz = p['length_m'], p['fundamental_hz']
    tension = p['density_kg_m']*(2*length*hz)**2-wire.rigidity*(pi/length)**2
    scale = PianoStringScale(tuple(PianoWire(k, length, tension, .002*wire.radius_mm)
                                   for k in (33, 34)), False)
    _, _, b, density = scale.properties(33, hz)
    partials = [n*hz*sqrt((1+b*n*n)/(1+b)) for n in range(1, 9)]
    free = np.array([log(1000)*(1+p['slope']*(n*n-1))/p['t60_s'] for n in range(1, 9)])
    (coarse, old_loss), (fine, loss) = [wire_reference(wire, n) for n in (65536, 131072)]
    pitch_grid = float(max(abs(1200*np.log2(coarse/fine))))
    rate_grid = float(max(abs(old_loss-loss)))
    require(pitch_grid<p['pitch_limit_cents'] and rate_grid<p['rate_limit_per_s'],
            'Unresolved wire reference')
    return dict(radius_mm=wire.radius_mm, density_kg_m=density, tension_n=tension, stiffness_ratio=b,
                partials_hz=partials, free_per_s=free.tolist(), reference_hz=fine.tolist(),
                reference_per_s=(free+loss).tolist(), grid_cents=pitch_grid, grid_per_s=rate_grid)


P = PROTOCOL
TIME = np.arange(P['cycles']*P['samples_per_cycle'])/(P['samples_per_cycle']*P['fundamental_hz'])
OMEGA = 2*pi*P['fundamental_hz']
MASS = P['density_kg_m']*P['length_m']/2
SPRING = Wire(P['radii_mm'][1]).stiffness
SUPPORT = SPRING/(2*pi*P['support_hz'])**2
SHORTENING = pi**2/(4*P['length_m'])


def doubled_n(signal):
    return float(2*abs(np.mean(signal*np.exp(-2j*OMEGA*TIME))))


def errors(force, energy, target_force, target_energy):
    return dict(force_relative=float(np.linalg.norm(force-target_force)/np.linalg.norm(target_force)),
                transverse_relative=float(max(abs(energy-target_energy))/target_energy[0]))


def axial_reference(speed, tol):
    def derivative(t, y):
        q, v, z, u = y
        force = SPRING*(z+SHORTENING*q*q)
        return v, -OMEGA**2*q-2*SHORTENING*q*force/MASS, u, -force/SUPPORT

    solution = solve_ivp(derivative, (0., TIME[-1]), (0., speed, 0., 0.), method='DOP853',
                         rtol=tol, atol=tol*1e-5, t_eval=TIME)
    require(solution.success, 'Incomplete axial motion')
    q, v, z, _ = solution.y
    return SPRING*(z+SHORTENING*q*q), .5*MASS*(v*v+(OMEGA*q)**2)


def axial_row(speed):
    force, energy = axial_reference(speed, 1e-12)
    resolution = errors(*axial_reference(speed, 1e-10), force, energy)
    require(max(resolution.values())<P['refinement_limit'], 'Unresolved axial reference')
    free = speed*np.sin(OMEGA*TIME)/OMEGA
    quadratic = SPRING*SHORTENING*free**2
    before = errors(np.zeros_like(force), np.full_like(energy, .5*MASS*speed**2), force, energy)
    return dict(velocity_m_s=speed, before=before, quadratic_peak_n=doubled_n(quadratic),
                reference_force_n=force.tolist(), reference_transverse_j=energy.tolist(),
                refinement=resolution)


class PianoScaleMeasurement:
    def __init__(self, damper: DamperTrial):
        self.damper = damper

    def baseline(self):
        evidence = json.dumps(self.damper.measurement.baseline(), allow_nan=False).encode()
        return dict(protocol=P, wires=[wire_row(Wire(r)) for r in P['radii_mm']],
                    axial=[axial_row(v) for v in P['velocity_m_s']],
                    damper=json.loads(evidence), measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class PianoScaleStudyConfig:
    def get_piano_scale_measurement_class(self):
        return PianoScaleMeasurement

    def get_piano_scale_solver_class(self):
        from .luthier_piano_scale_trial import PianoScaleSolver
        return PianoScaleSolver

    def get_piano_scale_trial_class(self):
        from .luthier_piano_scale_trial import PianoScaleTrial
        return PianoScaleTrial

    def configure_piano_scale(self):
        from .luthier_piano_scale_trial import PianoScaleSolver, PianoScaleTrial
        self.register(PianoScaleMeasurement, self.get_piano_scale_measurement_class(), singleton=True)
        self.register(PianoScaleSolver, self.get_piano_scale_solver_class(), singleton=True)
        self.register(PianoScaleTrial, self.get_piano_scale_trial_class(), singleton=True)
