"""Isolated plucked-string mechanics and controls for independently tuned courses.

See docs/inspiration/luthier2-course-motion.md for PMS, Pajupilli and
GayageumSynth source credit and reduced-model assumptions.
"""
from dataclasses import dataclass
from math import hypot, isfinite, pi, tau

import numpy as np
from pyiv import Config

from .component_model import RATE, require
from .harp_motion import HarpCourse


class DiscContact:
    """Instantaneous retuning, followed by conservative unilateral contact."""

    def release(self, course: HarpCourse, target_hz: float, peak_m: float,
                clearance_m: float, spring_n_m: float, engaged: bool, frames: int):
        require(0 < target_hz < RATE/2 and 0 <= peak_m < np.inf and 0 <= clearance_m < np.inf
                and 0 < spring_n_m < np.inf and type(engaged) is bool
                and type(frames) is int and frames > 0, 'Invalid disc contact')
        mass = course.mass_kg
        stiffness = mass*(tau*target_hz)**2
        work = .5*(stiffness-mass*(tau*course.hz)**2)*peak_m**2
        k = spring_n_m if course.discs and engaged else 0.

        def contact(x):
            return k*max(x-clearance_m, 0.)

        def acceleration(x):
            return -(stiffness*x+contact(x))/mass

        # Kick-drift-kick with a resolution bound on the stiffest segment.
        steps = max(4, int(np.ceil(80*np.sqrt((stiffness+k)/mass)/RATE)))
        dt = 1/(RATE*steps)
        x, v = peak_m, 0.
        reaction, energy = np.empty((2, frames))
        for i in range(frames):
            reaction[i] = contact(x)
            energy[i] = .5*(mass*v*v+stiffness*x*x+reaction[i]*max(x-clearance_m, 0.))
            for _ in range(steps):
                v += .5*dt*acceleration(x)
                x += dt*v
                v += .5*dt*acceleration(x)
        return work, reaction, energy


class PairedPartial:
    """Unit analytic motion of two selected partials, starting at second release."""

    def sum_at_release(self, first_hz: float, second_hz: float, offset: int, frames: int):
        require(0 < first_hz < RATE/2 and 0 < second_hz < RATE/2
                and type(offset) is int and offset >= 0 and type(frames) is int and frames > 0,
                'Invalid partial or release time')
        t = np.arange(frames)
        return np.exp(1j*tau*first_hz*(t+offset)/RATE)+np.exp(1j*tau*second_hz*t/RATE)


@dataclass(frozen=True)
class SplitLength:
    speaking_m: float
    after_m: float
    density_kg_m: float
    tension_n: float

    def __post_init__(self):
        require(all(0 < v < np.inf for v in (self.speaking_m, self.after_m,
                                              self.density_kg_m, self.tension_n)),
                'Invalid segment lengths or material')

    @property
    def pitch_hz(self):
        return (self.tension_n/self.density_kg_m)**.5/(2*self.speaking_m)

    def pressed(self, depth_m: float, axial_n_m: float):
        require(0 <= depth_m < np.inf and 0 < axial_n_m < np.inf, 'Invalid afterlength press')
        path = hypot(self.after_m, 2*depth_m)
        return SplitLength(self.speaking_m, path, self.density_kg_m,
                           self.tension_n+axial_n_m*(path-self.after_m))

    def shortened(self, travel_m: float, *, move_bridge: bool):
        require(type(move_bridge) is bool and isfinite(travel_m), 'Invalid stop')
        return SplitLength(self.speaking_m-travel_m, self.after_m+(travel_m if move_bridge else 0.),
                           self.density_kg_m, self.tension_n)


class SegmentMotion:
    """Two mass-normalized modes coupled by a shared spring."""

    def energy(self, line: SplitLength, force_n, coupling_n_m: float):
        force = np.asarray(force_n, dtype=float)
        require(force.ndim == 1 and force.size and np.isfinite(force).all()
                and 0 <= coupling_n_m < np.inf, 'Invalid plectrum force or coupling')
        length = np.array([line.speaking_m, line.after_m])
        root_mass = np.sqrt(line.density_kg_m*length/2)
        free = pi*np.sqrt(line.tension_n/line.density_kg_m)/length
        gradient = np.array([1., -1.])/root_mass
        omega2, axes = np.linalg.eigh(np.diag(free**2)+coupling_n_m*np.outer(gradient, gradient))
        omega = np.sqrt(omega2)
        c, s = np.cos(omega/RATE), np.sin(omega/RATE)
        static = axes[0]/(root_mass[0]*omega2)
        x, v = np.zeros((2, 2))
        energy = np.empty((2, len(force)))
        for i, f in enumerate(force):
            rest = static*f
            x, v = rest+c*(x-rest)+s*v/omega, c*v-s*omega*(x-rest)
            energy[:, i] = .5*((axes@v)**2+(free*(axes@x))**2)
        return energy


@dataclass(frozen=True)
class BridgeMove:
    initial_m: float
    target_m: float
    slope_m_s: float
    start_frame: int


class BridgeBank:
    """Preserve each string's length-to-frequency slope across a bridge change."""

    def delays(self, moves: tuple[BridgeMove, ...], frames: int, rate_hz: float):
        require(moves and 0 < rate_hz < np.inf and type(frames) is int and frames > 0,
                'Invalid bridge bank or clock')
        result = np.empty((len(moves), frames))
        for i, move in enumerate(moves):
            require(type(move.start_frame) is int and 0 <= move.start_frame < frames
                    and all(0 < v < np.inf for v in (move.initial_m, move.target_m, move.slope_m_s)),
                    'Invalid bridge movement')
            result[i, :move.start_frame] = rate_hz*move.initial_m/move.slope_m_s
            result[i, move.start_frame:] = rate_hz*move.target_m/move.slope_m_s
        return result


class CourseMotionConfig(Config):
    def get_disc_contact_class(self): return DiscContact
    def get_paired_partial_class(self): return PairedPartial
    def get_segment_motion_class(self): return SegmentMotion
    def get_bridge_bank_class(self): return BridgeBank

    def configure(self):
        super().configure()
        self.register(DiscContact, self.get_disc_contact_class(), singleton=True)
        self.register(PairedPartial, self.get_paired_partial_class(), singleton=True)
        self.register(SegmentMotion, self.get_segment_motion_class(), singleton=True)
        self.register(BridgeBank, self.get_bridge_bank_class(), singleton=True)
