"""Reduced unison contact with distributed reciprocal bridge attachments."""
from dataclasses import dataclass
from math import pi, tau

import numpy as np
from pyiv import Config

from .component_model import RATE, integer, number, require
from .luthier_bridge import BridgeSolver, MechanicalSystem, frozen
from .piano_hammer import PianoHammer
from .winding_scale import WindingSolver


@dataclass(frozen=True)
class WireBank:
    """Parallel modal layer. Each coordinate meets the board through a spring."""
    frequencies_hz: tuple[float, ...]
    mass_kg: float
    loss_per_s: float
    spring_n_m: float

    def __post_init__(self):
        require(type(self.frequencies_hz) is tuple and len(self.frequencies_hz) > 0,
                'Expected wire frequencies')
        for hz in self.frequencies_hz:
            number(hz, 10., 5000., 'wire frequency')
        number(self.mass_kg, .0001, .2, 'modal mass')
        number(self.loss_per_s, 0., 1000., 'free loss')
        number(self.spring_n_m, 0., 10000., 'attachment stiffness')


@dataclass(frozen=True)
class UnisonBody:
    system: MechanicalSystem
    springs: np.ndarray
    speaking: WireBank

    def receiver_power(self, state):
        """Net bridge power into each speaking mode, positive toward the wire."""
        q, v = np.split(state, 2, axis=-1)
        return -(q @ self.springs.T)*v[..., :len(self.springs)]

    def speaking_energy(self, state):
        q, v = np.split(state, 2, axis=-1)
        w = tau*np.array(self.speaking.frequencies_hz)
        return self.speaking.mass_kg/2*((w*q[..., :len(w)])**2+v[..., :len(w)]**2)


class UnisonMount:
    def assemble(self, speaking: WireBank, positions: tuple[float, ...],
                 support: WireBank, *, layers: tuple[WireBank, ...] = (), intervals: int = 0,
                 support_losses: tuple[float, ...] | None = None):
        """Use continuous sine shapes or interpolate the same modes on a pin grid."""
        integer(intervals, 0, 4096, 'pin intervals')
        n = len(positions)
        banks = (speaking, *layers)
        require(type(positions) is tuple and all(len(b.frequencies_hz) == n for b in banks)
                and support.spring_n_m == 0, 'Expected one position per wire and a free support')
        for x in positions:
            number(x, 0., 1., 'normalized position')
        order = np.arange(1, len(support.frequencies_hz)+1)
        if intervals:
            pins = np.linspace(0., 1., intervals+1)
            shape = np.column_stack([np.interp(positions, pins, np.sin(k*pi*pins)) for k in order])
        else:
            shape = np.sin(pi*np.outer(positions, order))
        modes = (*banks, support)
        size = sum(len(b.frequencies_hz) for b in modes)
        mass = np.repeat([b.mass_kg for b in modes], [len(b.frequencies_hz) for b in modes])
        decay = np.repeat([b.loss_per_s for b in modes], [len(b.frequencies_hz) for b in modes])
        if support_losses is not None:
            require(type(support_losses) is tuple and len(support_losses) == len(order),
                    "Expected one loss per support mode")
            for loss in support_losses:
                number(loss, 0., 1000., "support loss")
            decay[-len(order):] = support_losses
        w = tau*np.concatenate([b.frequencies_hz for b in modes])
        # Each spring stores k/2 times the squared difference in local displacements.
        difference = np.column_stack((np.eye(n*len(banks)), -np.tile(shape, (len(banks), 1))))
        k = np.repeat([b.spring_n_m for b in banks], n)
        spring = difference.T @ (k[:, None]*difference)
        system = MechanicalSystem(np.diag(mass), np.diag(mass*w*w)+spring,
                                  np.diag(mass*decay), np.eye(size, n))
        return UnisonBody(system, frozen(spring[:n]), speaking)


@dataclass(frozen=True)
class HammerFace:
    """Gap to each wire in metres. An absent contact leaves that wire free."""
    gaps_m: tuple[float | None, ...]
    velocity_m_s: float

    def __post_init__(self):
        require(type(self.gaps_m) is tuple and any(g is not None for g in self.gaps_m),
                'At least one contact required')
        for gap in self.gaps_m:
            if gap is not None:
                number(gap, 0., .1, 'hammer gap')
        number(self.velocity_m_s, .01, 20., 'hammer speed')


@dataclass(frozen=True)
class UnisonImpact:
    state: np.ndarray
    impulse_ns: np.ndarray
    support_j: np.ndarray
    lost_j: np.ndarray
    exit_m_s: float


class UnisonContact:
    """Integrate the common hammer and wire states on one clock."""
    def __init__(self, bridge: BridgeSolver):
        self.bridge = bridge

    def release(self, body: UnisonBody, state, frames: int):
        integer(frames, 0, RATE*60, 'release duration')
        step = self.bridge.compile(body.system)
        return np.linalg.matrix_power(step.transition, frames) @ state

    def strike(self, body: UnisonBody, state, hammer: PianoHammer, hz: float, face: HammerFace,
               frames: int, *, substeps=4, pitch=None):
        integer(frames, 1, RATE, 'contact window')
        integer(substeps, 1, 64, 'contact resolution')
        number(hz, 10., 5000., 'hammer register')
        mass, stiffness = hammer.effective_parameters(hz, pitch)
        system = body.system
        d, n = system.ports.shape
        require(np.shape(state) == (2*d,) and np.isfinite(state).all() and len(face.gaps_m) == n,
                'Mismatched wire state or hammer')
        gaps = np.array([np.inf if gap is None else gap for gap in face.gaps_m])
        inverse = np.linalg.inv(system.mass)
        loss = body.speaking.mass_kg*body.speaking.loss_per_s
        h = 1/(RATE*substeps)
        y = np.zeros(2*d+2+3*n)
        y[:2*d] = state
        y[2*d+1] = face.velocity_m_s

        def derivative(y):
            q, v = y[:d], y[d:2*d]
            x, speed = y[2*d:2*d+2]
            forces = stiffness/n*np.maximum(x-gaps-q[:n], 0.)**hammer.felt_exponent
            out = np.empty_like(y)
            out[:d] = v
            out[d:2*d] = inverse @ (system.ports @ forces-system.stiffness @ q-system.damping @ v)
            out[2*d:2*d+2] = speed, -forces.sum()/mass
            out[-3*n:-2*n] = forces
            out[-2*n:-n] = -(body.springs @ q)*v[:n]
            out[-n:] = loss*v[:n]**2
            return out

        for _ in range(frames*substeps):
            a = derivative(y)
            b = derivative(y+h/2*a)
            c = derivative(y+h/2*b)
            e = derivative(y+h*c)
            y += (h/6)*(a+2*b+2*c+e)
        require(y[2*d+1] < 0 and np.all(y[2*d]-gaps <= y[:n]), 'Unfinished hammer contact')
        return UnisonImpact(frozen(y[:2*d]), frozen(y[-3*n:-2*n]), frozen(y[-2*n:-n]),
                            frozen(y[-n:]), float(y[2*d+1]))


class UnisonWorkConfig(Config):
    def get_winding_solver_class(self): return WindingSolver
    def get_unison_mount_class(self): return UnisonMount
    def get_unison_contact_class(self): return UnisonContact

    def configure(self):
        super().configure()
        self.register(WindingSolver, self.get_winding_solver_class(), singleton=True)
        self.register(UnisonMount, self.get_unison_mount_class(), singleton=True)
        self.register(UnisonContact, self.get_unison_contact_class(), singleton=True)
