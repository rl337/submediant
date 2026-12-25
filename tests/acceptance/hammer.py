"""Observe binned piano contact, passive modal systems and synthetic wire scales."""
from dataclasses import replace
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
