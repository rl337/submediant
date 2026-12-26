"""Opt-in contact mechanics for plucked strings.

GuitarPhys motivated fret impulses. Pajupilli motivated pick compliance
and geometric pitch change. These models use local string and contact data.
"""
from dataclasses import dataclass
from math import copysign, exp, expm1, isfinite, log2, pi, sqrt

import numpy as np
from pyiv import Config
from scipy.optimize import brentq

from .component_model import RATE, require
from .guitar_scale import CourseFit, StringCourse


@dataclass(frozen=True)
class CourseContact:
    frame: int
    length_m: float
    tension_n: float

    def __post_init__(self):
        require(type(self.frame) is int and self.frame >= 0
                and all(0 < x < float("inf") for x in (self.length_m, self.tension_n)),
                "Invalid course contact")


class PickMotion:
    """Place a pick on the speaking segment and carry its bend across contacts."""
    def position(self, distance_m: float, length_m: float) -> float:
        require(0 < distance_m < length_m < float("inf"), "Pick outside speaking segment")
        return distance_m/length_m

    def displacement(self, shape, stiffness_n_m, work_j: float) -> np.ndarray:
        """Scale signed modal displacements at zero velocity to a specified work."""
        x = np.asarray(shape, dtype=float)
        k = np.asarray(stiffness_n_m, dtype=float)
        require(x.ndim == 1 and x.shape == k.shape and np.isfinite(x).all()
                and np.isfinite(k).all() and (k > 0).all() and 0 <= work_j < float("inf"),
                "Invalid displacement data")
        energy = (x*k)@x/2
        require(0 < energy < float("inf"), "Unresolved pluck energy")
        return x*sqrt(work_j/energy)

    def sweep(self, contacts: tuple[CourseContact, ...], position: float, speed_m_s: float,
              frames: int, spring_n_m: float, drag_ns_m: float) -> tuple[float, ...]:
        """Impulses in N s for successive ramp contacts with instantaneous release."""
        require(0 < position < 1 and type(frames) is int and frames > 0 and
                all(0 < x < float("inf") for x in (speed_m_s, spring_n_m, drag_ns_m)),
                "Invalid pick motion")
        duration = frames/RATE
        recovery = spring_n_m/drag_ns_m
        end, bend = 0, 0.
        impulses = []
        for contact in contacts:
            require(contact.frame >= end, "Overlapping contacts")
            bend *= exp(-recovery*(contact.frame-end)/RATE)
            touch = brentq(lambda t: speed_m_s*t-bend*exp(-t*recovery), 0., duration, xtol=1e-15)
            stiffness = contact.tension_n/(contact.length_m*position*(1-position))
            total = stiffness+spring_n_m
            tau = drag_ns_m/total
            slope = speed_m_s*spring_n_m/total
            transient = slope*touch + speed_m_s*stiffness*tau/total
            span = duration-touch
            response = -expm1(-span/tau)
            # After touch, compression is slope*t plus the decaying transient's rise.
            bend = speed_m_s*duration - slope*span - transient*response
            impulses.append(stiffness*(slope*span**2/2 + transient*(span-tau*response)))
            end = contact.frame+frames
        return tuple(impulses)


@dataclass(frozen=True)
class FretSegment:
    frames: int
    start: float
    end: float
    moving: bool

    def __post_init__(self):
        require(type(self.frames) is int and self.frames > 1 and type(self.moving) is bool
                and isfinite(self.start) and isfinite(self.end)
                and abs(self.end-self.start) <= self.frames-1, "Invalid fret trajectory")


@dataclass(frozen=True)
class FretTrace:
    crossings: tuple[int, ...]
    command: tuple[float, ...]
    integral_s: tuple[float, ...]

    def gain(self, frame: int, harmonic: int, decay_per_s: float) -> float:
        """Envelope multiplier given the additional decay rate at the fundamental."""
        require(0 <= frame < len(self.integral_s) and harmonic > 0
                and 0 <= decay_per_s < float("inf"), "Invalid envelope probe")
        return exp(-self.integral_s[frame]*decay_per_s*harmonic**2)


class FretMotion:
    def trace(self, segments: tuple[FretSegment, ...], pulse_frames: int,
              smoothing_s: float, block: int) -> FretTrace:
        """Follow whole or linked slides, skipping pitch-only bends."""
        require(segments and type(block) is int and block > 0
                and type(pulse_frames) is int and pulse_frames > 0
                and 0 < smoothing_s < float("inf"), "Invalid pulse or block")
        alpha = exp(-1/(RATE*smoothing_s))
        frames = sum(s.frames for s in segments)
        crossings, command, integral = [], [], []
        level = seconds = 0.
        index = start = stop = 0
        segment = segments[0]
        fret = segment.start
        for left in range(0, frames, block):
            for i in range(left, min(left+block, frames)):
                if i == start+segment.frames:
                    index += 1
                    start = i
                    segment = segments[index]
                    if not segments[index-1].moving:
                        fret = segment.start
                    require(abs(fret-segment.start) <= .5, "Discontinuous fret path")
                pitch = segment.start+(segment.end-segment.start)*(i-start)/(segment.frames-1)
                if segment.moving and abs(pitch-fret) >= .5:
                    fret += copysign(1., pitch-fret)
                    crossings.append(i)
                    stop = i+pulse_frames
                level = alpha*level + (1-alpha)*(i < stop)
                seconds += level/RATE
                command.append(level)
                integral.append(seconds)
        return FretTrace(tuple(crossings), tuple(command), tuple(integral))


@dataclass(frozen=True)
class FingerResponse:
    launch_j: float
    remaining_j: float
    travel_m: float
    landed: bool
    lifted: bool


class FingerMotion:
    """Propagate a post-transition string with a single local point damper."""
    def release(self, mass_kg: float, frequencies_hz, frames: int, initial_j: float,
                position: float, impulse_ns: float, release_m: float, mute: float,
                drag_ns_m: float, open_length_m: float, travel: tuple[FretSegment, ...]) -> FingerResponse:
        omega = 2*pi*np.asarray(frequencies_hz)
        require(omega.ndim == 1 and len(omega) and (omega > 0).all()
                and (omega < RATE/2).all() and type(frames) is int and frames >= 0
                and 0 < mass_kg < float("inf") and 0 < open_length_m < float("inf")
                and 0 < position < 1 and 0 <= mute <= 1
                and all(0 <= x < float("inf") for x in (initial_j, impulse_ns, release_m, drag_ns_m)),
                "Invalid string action")
        k = pi*np.arange(1, len(omega)+1)
        shape = np.sin(k*position)
        x = 2*release_m*shape/(k**2*position*(1-position))
        v = impulse_ns*shape/mass_kg
        v[0] += sqrt(2*initial_j/mass_kg)
        contact = np.sin(k*mute)
        damping = drag_ns_m/mass_kg*np.outer(contact, contact)
        require(max(omega)/RATE + np.trace(damping)/RATE < 2.78, "Unresolved string dynamics")
        matrix = np.block([[np.zeros_like(damping), np.eye(len(k))],
                           [-np.diag(omega**2), -damping]])/RATE
        # One RK4 update for the linear state. Compose in the fixed contact interval.
        step = np.eye(len(matrix))
        for n in (4, 3, 2, 1):
            step = np.eye(len(matrix)) + (matrix@step)/n

        def energy(q, speed):
            return float(mass_kg*(speed@speed + (omega*q)@(omega*q))/2)

        final = np.linalg.matrix_power(step, frames) @ np.r_[x, v]
        distance = sum(open_length_m*abs(2**(-s.start/12)-2**(-s.end/12))
                       for s in travel if s.moving)
        return FingerResponse(energy(x, v), energy(*np.split(final, 2)), distance,
                              impulse_ns > 0, release_m > 0)

    def excursion(self, course: StringCourse, open_hz: float, fret: int, amplitude_m: float) -> float:
        """Initial fundamental shift in cents from leading sinusoidal strain."""
        require(type(fret) is int and 0 <= fret <= 127 and 0 < open_hz < float("inf")
                and 0 <= amplitude_m < float("inf"), "Invalid stretch")
        wave_number = pi*2**(fret/12)/course.length_m
        restoring = course.tension_n(open_hz)+course.rigidity_nm2*wave_number**2
        extra = course.young_pa*pi*(course.core_diameter_m/2)**2*(wave_number*amplitude_m)**2/4
        return 600*log2(1+extra/restoring)


class PluckConfig(Config):
    def get_course_fit_class(self): return CourseFit
    def get_pick_motion_class(self): return PickMotion
    def get_fret_motion_class(self): return FretMotion
    def get_finger_motion_class(self): return FingerMotion

    def configure(self):
        super().configure()
        self.register(CourseFit, self.get_course_fit_class(), singleton=True)
        self.register(PickMotion, self.get_pick_motion_class(), singleton=True)
        self.register(FretMotion, self.get_fret_motion_class(), singleton=True)
        self.register(FingerMotion, self.get_finger_motion_class(), singleton=True)
