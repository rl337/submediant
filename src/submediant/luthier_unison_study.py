"""HIT04. Two passive wires. Compare energy transfer and finite-window decay."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import RATE, require


@dataclass(frozen=True)
class WirePair:
    detune_hz: float
    bridge_ns_m: float
    mass_kg: float = .003
    free_per_s: float = 1.5
    fundamental_hz: float = 220.

    @property
    def omega(self):
        return 2*np.pi*np.array([self.fundamental_hz, self.fundamental_hz+self.detune_hz])


PROTOCOL = dict(
    id='HIT04-v1', rate_hz=RATE, frames=3600,
    hypothesis='A common resistive bridge loads common motion, spares differential motion '
               'at unison and transfers energy to the idle wire.',
    rule='Match receiver fraction within .01 and both effective rates within 5%. '
         'Improve connected receiver fractions and match bridge work within .001 of input. '
         'No growth over 1e-10 of input, receiver exactly silent when detached.',
    reference='Local mass-normalized continuous eigensolution. Velocity impulses, no forcing after start.')


def launches():
    return np.array([[1., 1., 1.], [1., -1., 0.]]) / np.sqrt([2., 2., 1.])


def energy(pair, state):
    return .5*pair.mass_kg*(state[2:]**2 + (pair.omega[:,None]*state[:2])**2)


def summary(pair, state, work):
    residual = energy(pair,state)
    fraction = residual.sum(axis=0)/(.5*pair.mass_kg)
    rates = -np.log(fraction[:2])*RATE/(2*PROTOCOL['frames'])
    return dict(receiver_fraction=float(residual[1,2]/residual[:,2].sum()),
                decay_per_s=rates.tolist(), bridge_j=work.tolist())


def target(pair):
    w = pair.omega
    f = np.diag(w)
    d = -2*pair.free_per_s*np.eye(2)-pair.bridge_ns_m/pair.mass_kg
    generator = np.block([[np.zeros((2,2)), f],[-f,d]])
    roots, basis = np.linalg.eig(generator)
    require(max(roots.real)<0, 'Unstable passive reference')
    coeff = np.linalg.solve(basis,np.vstack((np.zeros((2,3)), launches())))
    duration = PROTOCOL['frames']/RATE
    end = (basis @ (np.exp(roots[:,None]*duration)*coeff)).real
    end[:2] /= w[:,None]
    # Integrate the square of the summed velocity analytically over all mode pairs.
    terms = basis[2:].sum(axis=0)[:,None]*coeff
    sums = roots[:,None]+roots[None,:]
    work = pair.bridge_ns_m*np.diag(terms.T @ (np.expm1(sums*duration)/sums) @ terms).real
    return summary(pair,end,work)


class UnisonMeasurement:
    def baseline(self):
        cases = []
        for detune in (0.,.7):
            for resistance in (0.,.024):
                pair = WirePair(detune,resistance)
                reference = target(pair)
                if not detune:
                    expected = [pair.free_per_s+resistance/pair.mass_kg, pair.free_per_s]
                    require(np.allclose(reference['decay_per_s'],expected,rtol=.001), 'Rate check')
                cases.append(dict(pair=asdict(pair), target=reference,
                                  independent=target(WirePair(detune,0.))))
        return dict(protocol=PROTOCOL, cases=cases,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class UnisonStudyConfig:
    def get_unison_measurement_class(self): return UnisonMeasurement

    def get_unison_solver_class(self):
        from .luthier_unison_trial import UnisonSolver
        return UnisonSolver

    def get_unison_trial_class(self):
        from .luthier_unison_trial import UnisonTrial
        return UnisonTrial

    def configure_unison(self):
        from .luthier_unison_trial import UnisonSolver, UnisonTrial
        self.register(UnisonMeasurement, self.get_unison_measurement_class(), singleton=True)
        self.register(UnisonSolver, self.get_unison_solver_class(), singleton=True)
        self.register(UnisonTrial, self.get_unison_trial_class(), singleton=True)
