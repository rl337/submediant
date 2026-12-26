"""Observe binned piano contact, passive modal systems and synthetic wire scales."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from math import log, log2, pi, sin, sqrt, tau

import numpy as np
from pyiv import get_injector
from scipy.integrate import solve_ivp
from scipy.signal import freqz

from submediant.component_model import RATE, require
from submediant.luthier_bridge import BridgeSolver, MechanicalSystem
from submediant.luthier_contact import ContactResolution, HammerContact
from submediant.luthier_decimation import EquirippleContact
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.piano_hammer import PianoHammer
from submediant.piano_physical_observation import string_bridge_force
from submediant.piano_string_scale import PianoStringScale, PianoWire


OBSERVATIONS = {
    "wire_crossing": ("relative_error", "error_ratio", "reference_change_ns", "rest_parity"),
    "wire_work": ("rate_error", "receiver_error", "improved", "peak_receiver_j",
                  "work_error", "peak_gain"),
    "pad_decay": ("reference_change", "rate_error", "improvement", "free_error"),
    "hammer_bins": ("clock_hz", "baseline_error", "force_ratio", "impulse_error",
                    "reference_delta"),
    "hammer_reset": ("fresh_error_ns", "opposing_error", "following_error"),
    "contact_spectrum": ("factor", "linear_phase", "delay_frames", "baseline_delay_frames",
                         "improvement_db", "pass_error_db"),
    "contact_tail": ("extra_bins", "impulse_error", "delayed_difference", "windowed_difference"),
    "modal_release": ("rate_milli_per_s", "receiver_fraction_bp", "peak_gain", "initial_mj", "receiver_rate_milli_per_s"),
    "wire_stretch": ("mass_error_kg_m", "pitch_error_cents", "stretch_millicents"),
}


class HammerSessions:
    """Resolve both filters through the same contact bindings as the candidate."""

    def resolve(self, factor, lowpass, equiripple):
        class Workshop(FamilyCandidateConfig):
            def get_contact_resolution(self):
                return ContactResolution(factor, lowpass)

            def get_hammer_contact_class(self):
                return EquirippleContact if equiripple else super().get_hammer_contact_class()

        return get_injector(Workshop()).inject(HammerContact)


def _reference(edges, mass, impedance, velocity, tolerance):
    # Continuous SI momentum oracle for the default unshifted felt.
    def rates(_, state):
        compression, impulse = state
        force = 2e9 * max(compression, 0.)**2.3
        return .25 + 3.7 * velocity - impulse / mass - force / (2 * impedance), force

    solution = solve_ivp(rates, (0., edges[-1]), (0., 0.), t_eval=edges,
                         method="DOP853", rtol=tolerance, atol=tolerance * 1.e-4)
    require(solution.success, "Unresolved contact reference")
    return RATE * np.diff(solution.y[1])


class HammerActions:
    def __init__(self, contact: HammerContact, sessions: HammerSessions, solver: BridgeSolver):
        self.contact, self.sessions, self.solver = contact, sessions, solver

    def hammer_bins(self, *, hz: float, velocity: float, bins: int,
                    mass_kg: float, impedance_kg_s: float):
        edges = np.arange(bins + 1) / RATE
        ref, finer = [_reference(edges, mass_kg, impedance_kg_s, velocity, tol)
                      for tol in (1.e-11, 1.e-12)]

        def errors(trace):
            values = np.pad(trace[:bins], (0, max(0, bins-len(trace))))
            return np.linalg.norm(values-ref) / np.linalg.norm(ref), abs(values.sum()/ref.sum()-1)

        hammer = PianoHammer()
        baseline, _ = errors(hammer.contact_force_newtons(hz, velocity, False))
        force, impulse = errors(self.contact.force(hammer, hz, velocity))
        return dict(clock_hz=self.contact.resolution.factor * RATE, baseline_error=baseline,
                    force_ratio=force / baseline, impulse_error=impulse,
                    reference_delta=max(errors(finer)))

    def hammer_reset(self, *, hz: float, velocity: float, fresh_ns: float,
                     opposing_ns: float, following_ns: float):
        impulse = self.contact.force(PianoHammer(), hz, velocity).sum() / RATE
        return dict(fresh_error_ns=abs(impulse - fresh_ns), opposing_error=abs(impulse / opposing_ns - 1),
                    following_error=abs(impulse / following_ns - 1))

    def contact_spectrum(self, *, factor: int, step_hz: int, pass_hz: int, stop_hz: int):
        rate = RATE * factor
        hz = np.arange(0, rate // 2 + 1, step_hz)
        averaging = np.sinc(hz / RATE) / np.sinc(hz / rate)
        base, trial = [self.sessions.resolve(factor, True, use_alt) for use_alt in (False, True)]
        taps = [np.asarray(model.coefficients()) for model in (base, trial)]
        control, candidate = [abs(freqz(t, worN=hz, fs=rate)[1]) for t in taps]

        def worst(response):
            mask = hz >= stop_hz
            return max(abs(response[mask] * averaging[mask]))

        return dict(factor=trial.resolution.factor,
                    linear_phase=all(np.allclose(t, t[::-1], rtol=0., atol=1.e-13) for t in taps),
                    delay_frames=(len(taps[1])-1)/(2*factor),
                    baseline_delay_frames=(len(taps[0])-1)/(2*factor),
                    improvement_db=20*np.log10(worst(control)/worst(candidate)),
                    pass_error_db=max(abs(20*np.log10(candidate[hz <= pass_hz]))))

    def contact_tail(self, *, factor: int, hz: float, velocity: float):
        def force(lowpass, alternate):
            solver = self.sessions.resolve(factor, lowpass, alternate)
            return solver.force(PianoHammer(), hz, velocity)

        unfiltered = force(False, False)
        windowed = force(True, False)
        filtered = force(True, True)
        delayed = np.pad(unfiltered, 8)

        def difference(control):
            return np.linalg.norm(filtered-control) / np.linalg.norm(control)

        return dict(extra_bins=len(filtered)-len(unfiltered),
                    impulse_error=abs(filtered.sum()/unfiltered.sum()-1),
                    delayed_difference=difference(delayed), windowed_difference=difference(windowed))

    def modal_release(self, *, frequencies_hz: list, mass_kg: float, free_rates: list,
                      weights: list, resistance: float, launch: list, frames: int, receiver: int):
        """Measure energy in one coordinate and in the full passive system after release."""
        n = len(launch)
        masses = mass_kg * np.eye(n)
        stiffness = mass_kg * np.diag(np.square(tau * np.asarray(frequencies_hz)))
        damping = 2 * mass_kg * np.diag(free_rates) + resistance * np.outer(weights, weights)
        system = MechanicalSystem(masses, stiffness, damping, np.eye(n))
        step = self.solver.compile(system)
        state = np.r_[np.zeros(n), launch]
        initial = system.energy(state)
        trajectory = np.empty((frames + 1, n * 2))
        trajectory[0] = state
        for i in range(frames):
            trajectory[i+1] = step.transition @ trajectory[i]
        q, v = np.hsplit(trajectory, 2)
        energy = .5 * (q**2 * np.diag(stiffness) + mass_kg * v**2)
        totals = energy.sum(axis=1)
        return dict(rate_milli_per_s=round(-500*RATE/frames*log(totals[-1]/initial)),
                    receiver_fraction_bp=round(10000*energy[-1, receiver]/totals[-1]),
                    peak_gain=max(np.diff(totals))/initial, initial_mj=1000*initial,
                    receiver_rate_milli_per_s=round(-500*RATE/frames*log(energy[-1, receiver]/initial))
                    if energy[-1, receiver] > 0 else "silent")

    def wire_stretch(self, *, pitch: int, hz: float, length_m: float, mass_kg_m: float,
                     core_m: float, tension_n: float, partial: int, cells: int):
        wire = PianoWire(pitch, length_m, tension_n, core_m)
        scale = PianoStringScale((wire, replace(wire, pitch=pitch+1)), False)
        length, tension, b, density = scale.properties(pitch, hz)
        # Recover the upper frequency from an isolated, undamped partial's first two samples.
        def response(limit):
            return string_bridge_force(PianoHammer(), np.array([1.]), hz, b, .083, float("inf"),
                                       0., 3, limit, length=length, tension=tension)
        isolated = response(partial) - response(partial - 1)
        measured = RATE / tau * np.arccos(isolated[2] / (2 * isolated[1]))
        # Pinned second-difference operator at the authored spatial resolution.
        k = 2 * cells / length_m * sin(partial * pi / (2 * cells))
        reference = k / tau * sqrt((tension_n + 2.e11*pi*core_m**4/64*k*k) / mass_kg_m)
        return dict(mass_error_kg_m=abs(density - mass_kg_m),
                    pitch_error_cents=abs(1200*log2(measured/reference)),
                    stretch_millicents=round(1.2e6*log2(measured/(partial*hz))))

    def wire_crossing(self, *, hz: float, velocity: float, speed_m_s: float):
        hammer = PianoHammer()
        require(self.contact.resolution == ContactResolution(), "Expected unfiltered 96 kHz contact")
        resting = self.contact.force(hammer, hz, velocity)
        trace = self.contact.force(hammer, hz, velocity, crossing_m_s=speed_m_s)
        require(np.isfinite(trace).all() and trace.min() >= 0, "Invalid force trace")
        same = np.array_equal(resting, _resting_force(hammer, hz, velocity))
        if not speed_m_s:
            return dict(rest_parity=same and np.array_equal(resting, trace))
        coarse, target = [_crossing_impulse(hammer, hz, velocity, speed_m_s, tol)
                          for tol in (1e-9, 1e-11)]
        error = abs(trace.sum()/RATE-target)
        baseline = abs(resting.sum()/RATE-target)
        require(target > 0 and baseline > 1e-8, "Unresolved moving-wire comparison")
        return dict(rest_parity=same, relative_error=error/target, error_ratio=error/baseline,
                    reference_change_ns=abs(coarse-target))

    def wire_work(self, *, detune_hz: float, resistance: float):
        cases = _baseline("unison", "333d201883668fabd0f27c5252a503b6a4534c9fc168799b7a7e3685b3538d6c")
        row, = [r for r in cases if r["pair"]["detune_hz"] == detune_hz
                and r["pair"]["bridge_ns_m"] == resistance]
        target = row["target"]
        omega = tau*np.array([220., 220.+detune_hz])
        mass = .003*np.eye(2)
        port = np.ones((2, 1))
        body = MechanicalSystem(mass, mass*omega**2, 3*mass+resistance*(port @ port.T), port)
        transition = self.solver.compile(body).transition
        path = np.zeros((3601, 4, 3))
        path[0, 2:] = np.array([[1., 1., 1.], [1., -1., 0.]])/np.sqrt([2., 2., 1.])
        for i in range(3600):
            path[i+1] = transition @ path[i]
        q, v = np.split(path, 2, axis=1)
        energy = .0015*((omega[:, None]*q)**2+v**2)
        total = energy.sum(axis=1)
        rates = -np.log(total[-1, :2]/.0015)/.30
        fraction = energy[-1, 1, 2]/total[-1, 2]
        power = resistance*v.sum(axis=1)**2
        work = ((power[1:]+power[:-1])/2).sum(axis=0)/RATE
        error = abs(fraction-target["receiver_fraction"])
        previous = abs(row["independent"]["receiver_fraction"]-target["receiver_fraction"])
        return dict(rate_error=np.max(abs(rates/target["decay_per_s"]-1)),
                    receiver_error=error, improved=bool(error < previous),
                    peak_receiver_j=np.max(energy[:, 1, 2]),
                    work_error=np.max(abs(work-target["bridge_j"]))/.0015,
                    peak_gain=np.max(np.diff(total, axis=0))/.0015)

    def pad_decay(self, *, position: float, pedal: float):
        cases = _baseline("damper", "2dab334f379d4b5290d824526df8c944f38779fbc1ca11bed10e1591fdcb463d")
        row, = [r for r in cases if r["pad"] == dict(position=position, pedal=pedal)]
        target, scalar = np.array(row["reference_per_s"]), np.array(row["scalar_per_s"])
        omega = tau*110*np.arange(1, 5)
        shape = np.sin(pi*position*np.arange(1, 5))
        mass = .003*np.eye(4)
        damping = mass*[3., 4., 5., 6.]+.06*(1-pedal)*np.outer(shape, shape)
        body = MechanicalSystem(mass, mass*omega**2, damping, np.eye(4))
        state = np.linalg.matrix_power(self.solver.compile(body).transition, 1200)
        energy = np.diag(state[4:, 4:])**2+(omega*np.diag(state[:4, 4:]))**2
        rates = -10*np.log(energy)
        return dict(reference_change=row["uncertainty_per_s"], rate_error=np.max(abs(rates/target-1)),
                    improvement=abs(scalar-target).mean()-abs(rates-target).mean(),
                    free_error=np.max(abs(rates-scalar)))


def _baseline(name, digest):
    raw = (Path(__file__).resolve().parents[1]/"fixtures/mechanics"/(name+".json")).read_bytes()
    require(sha256(raw).hexdigest() == digest, "Changed modal reference")
    return json.loads(raw)["cases"]


def _resting_force(hammer, hz, velocity):
    """Original H01 four-step midpoint arithmetic, independent of the active provider."""
    mass, stiffness = hammer.effective_parameters(hz)
    impedance = hammer.tension_n/(2*hammer.speaking_length(hz)*hz)
    speed = .25+3.7*velocity
    depth, dt = 0., 1/(4*RATE)
    forces = np.zeros(4*RATE//70)
    for i in range(len(forces)):
        first = stiffness*max(0., depth)**hammer.felt_exponent
        mid_speed = speed-.5*dt*first/mass
        mid_depth = depth+.5*dt*(speed-first/(2*impedance))
        forces[i] = stiffness*max(0., mid_depth)**hammer.felt_exponent
        depth += dt*(mid_speed-forces[i]/(2*impedance))
        speed -= dt*forces[i]/mass
        if depth <= 0 and speed < 0:
            forces = forces[:i+1]
            break
    return np.pad(forces, (0, -len(forces)%4)).reshape(-1, 4).mean(axis=1)


def _crossing_impulse(hammer, hz, velocity, speed, tol):
    mass, stiffness = hammer.effective_parameters(hz)
    impedance = hammer.tension_n/(2*hammer.speaking_length(hz)*hz)
    launch = .25+3.7*velocity

    def derivative(_, state):
        x, v, free, rate, driven = state
        force = stiffness*max(x-free-driven, 0.)**hammer.felt_exponent
        return v, -force/mass, rate, -(tau*hz)**2*free, force/(2*impedance)

    def leaves(_, state):
        return state[0]-state[2]-state[4]

    leaves.direction = -1
    leaves.terminal = True
    solution = solve_ivp(derivative, (0., (4*RATE//70)/(4*RATE)), [0., launch, 0., speed, 0.],
                         method="DOP853", events=leaves, max_step=1/(32*hz), rtol=tol, atol=tol*1e-4)
    require(solution.success, "Unresolved crossing")
    return mass*(launch-solution.y[1, -1])
