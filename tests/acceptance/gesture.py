"""Observe prescribed bow motion, independent string modes and authored plucks."""
import numpy as np
from math import cos, exp, sin, tau
from scipy.optimize import brentq

from submediant.board_contact import BoardContact, Fingerboard

from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_performance import BowDirection, BowedNote, BowedPerformer, BowStyle, BowTechnique
from submediant.phrase_directions import BeatClock
from submediant.component_model import RATE, integer, require
from submediant.guitar_candidate import GuitarCandidateFactory, GuitarPhysicsCompiler, GuitarPhysicsModel
from submediant.luthier_bridge import BridgeSolver, MechanicalSystem
from submediant.luthier_equipment import BowSurface, SurfaceState
from submediant.performance_model import Note

from .bow import BowSessions


OBSERVATIONS = {
    "board_motion": ("hits", "free", "refinement", "timing_frames", "free_error", "loss_basis_points"),
    "stroke_plan": ("stroke_windows", "handoff", "directions"),
    "traction_limit": ("load_uN", "onset_frame", "plateau_uN", "lift_n", "residual_m"),
    "free_pair": ("null_frames", "minimum_gain", "gain_error", "peak_null_gain", "energy_drift"),
    "free_clearance": ("first_crossing", "maximum_overlap_um"),
    "pluck_spectrum": ("signed_gain", "magnitude", "fundamental"),
    "course_assignment": ("admitted", "frequencies_millihz", "courses"),
}


class GestureActions:
    def __init__(self, bow: BowSessions, solver: BridgeSolver, compiler: GuitarPhysicsCompiler,
                 factory: GuitarCandidateFactory, performer: BowedPerformer, board: BoardContact):
        self.board = board
        self.performer = performer
        self.bow, self.solver = bow, solver
        self.compiler, self.factory = compiler, factory

    def traction_limit(self, *, load_n: float, support_n_m: list, speed_m_s: float,
                       stiffness_n_m: float, frames: int):
        integer(frames, 2, RATE, "stroke duration")
        ribbon = self.bow.ribbon(flexible=True)
        load = ribbon.distribute(load_n, np.zeros(len(support_n_m)), support_n_m)[0]
        surface = BowSurface(stiffness_n_m=stiffness_n_m, torsional_admittance=0., heat_gain=0.)
        contact = self.bow.contact(surface, exponential=False)
        state = SurfaceState((), None, np.empty((0, 2)))
        force = [contact.advance(state, load, speed_m_s) for _ in range(frames)]
        # Mark the final increment before the first flat interval, counting from one.
        plateau = np.flatnonzero(np.diff(force) == 0)
        if len(plateau):
            require(all(f == force[-1] for f in force[plateau[0]:]), "Unstable force plateau")
        lift = residual = 0.
        for _ in range(frames):
            lift = max(lift, abs(contact.advance(state, 0., speed_m_s)))
            residual = max(residual, abs(state.displacement))
        return {"load_uN": round(load * 1e6), "plateau_uN": round(force[-1] * 1e6),
                "onset_frame": int(plateau[0]) + 1 if len(plateau) else -1,
                "lift_n": lift, "residual_m": residual}

    def _free(self, hz, mass, decay, displacement, frames):
        integer(frames, 1, 3 * RATE, "observation length")
        omega = 2 * np.pi * np.asarray(hz)
        inertia = mass * np.eye(len(hz))
        system = MechanicalSystem(inertia, inertia * omega**2, 2 * decay * inertia, np.eye(len(hz)))
        step = self.solver.compile(system)
        zero = np.zeros(len(hz))
        states = np.empty((frames + 1, 2 * len(hz)))
        states[0] = np.r_[zero + displacement, zero]
        for i in range(frames):
            states[i + 1] = step.advance(states[i], zero)
        return system, states

    def free_pair(self, *, first_hz: float, second_hz: float, mass_g: float,
                  amplitude_mm: float, frames: int):
        hz = np.array([first_hz, second_hz])
        system, states = self._free(hz, mass_g / 1000, 0., amplitude_mm / 1000, frames)
        q, v = np.split(states, 2, axis=1)
        gain = abs(np.mean(q + 1j * v / (2 * np.pi * hz), axis=1)) / (amplitude_mm / 1000)
        minima = np.flatnonzero((gain[1:-1] < .5) & (gain[1:-1] < gain[:-2])
                                & (gain[1:-1] <= gain[2:])) + 1
        energies = np.einsum("ij,ij->i", q @ system.stiffness, q) + np.einsum("ij,ij->i", v @ system.mass, v)
        return {"null_frames": ",".join(map(str, minima)) or "none",
                "gain_error": np.max(abs(gain-1)), "minimum_gain": min(gain), "peak_null_gain": max(gain[minima], default=0.),
                "energy_drift": max(abs(energies / energies[0] - 1))}

    def free_clearance(self, *, hz: float, mass_g: float, decay_per_s: float, release_mm: float,
                       gap_mm: float, retreat_mm_s: float, frames: int):
        _, states = self._free([hz], mass_g / 1000, decay_per_s, -release_mm / 1000, frames)
        overlap = states[:, 0] * 1000 - gap_mm - retreat_mm_s * np.arange(frames + 1) / RATE
        crossings = np.flatnonzero(overlap >= 0)
        return {"first_crossing": int(crossings[0]) if len(crossings) else -1,
                "maximum_overlap_um": round(max(overlap) * 1000)}

    def pluck_spectrum(self, *, pitch: int, pluck_fraction: float, pickup_fraction: float,
                       pickup_width: float, harmonic: int):
        model = GuitarPhysicsModel(pluck_fraction=pluck_fraction, pickup_fraction=pickup_fraction,
                                   pickup_width=pickup_width)
        modes = self.compiler.modes(model, pitch)
        integer(harmonic, 1, len(modes), "harmonic")
        gain = modes[harmonic - 1].velocity_coefficient
        return {"signed_gain": gain, "magnitude": abs(gain),
                "fundamental": abs(modes[0].velocity_coefficient)}

    def course_assignment(self, *, pitches: list, courses: list, gate_frames: int):
        require(len(courses) == len(pitches) == 2, "Expected a pair of pitches and courses")
        notes = tuple(Note(f"pluck{i}", 0, gate_frames, pitch, .2, f"string-{course}")
                      for i, (pitch, course) in enumerate(zip(pitches, courses)))
        model = GuitarPhysicsModel()
        bank = self.factory.create(model)
        try:
            state = bank.block_state(notes, gate_frames + model.release_frames + 127)
        except ValueError as exc:
            if str(exc) != "Overlapping authored same-string notes":
                raise
            return {"admitted": False}
        try:
            entries = state["entries"]
            return {"admitted": True, "courses": ",".join(note.voice for note, _, _ in entries),
                    "frequencies_millihz": ",".join(str(round(modes[0].frequency_hz * 1000))
                                                    for _, modes, _ in entries)}
        finally:
            bank.release_block_state(state)

    def stroke_plan(self, *, gate_frames: int, gap_frames: int, next_course: int,
                    next_velocity: float, shared: bool, reverse: bool):
        cello = CelloDefinition("cello", "Cello")
        style = BowStyle.SLUR if shared else BowStyle.DETACHE
        first = BowTechnique(string="string-2", stroke="out", style=style)
        second = BowTechnique(string=f"string-{next_course}", stroke="out" if shared else "back",
                              style=style, direction=BowDirection.UP if reverse else BowDirection.DOWN)
        notes = (BowedNote("a", 0, gate_frames, 50, .8, "line", bow=first),
                 BowedNote("b", gate_frames + gap_frames, gate_frames, 53, next_velocity,
                           "line", bow=second))
        plan = self.performer.resolve_plan(cello, notes, (), BeatClock(120))
        return {"stroke_windows": ",".join(f"{g.start}-{g.stop}" for g in plan.gestures),
                "directions": ",".join(g.direction for g in plan.gestures),
                "handoff": ",".join(t.kind.value for t in plan.transitions) or "none"}

    def board_motion(self, *, retreat_m_s: float, releases_mm: list):
        board = Fingerboard(.001, retreat_m_s, 1e6, 1.8)
        w, gamma = 55*tau, 1.5
        stiffness = w*w+gamma*gamma
        times, errors, losses, changes = [], [], [], []
        for mm in releases_mm:
            amplitude = mm/1000

            def free(t):
                x = -amplitude*exp(-gamma*t)
                return x*(cos(w*t)+gamma*sin(w*t)/w), -x*stiffness*sin(w*t)/w

            peak = brentq(lambda t: free(t)[1]-retreat_m_s, .25/55, .5/55+1e-12)

            def gap(t):
                return free(t)[0]-.001-retreat_m_s*t

            x0, v0 = free(.08)
            reference = (x0*x0+v0*v0/stiffness)/amplitude**2
            energies = []
            for rate in (48000, 96000):
                trace = np.array(list(self.board.motion(board, .012, 55., gamma, -amplitude, rate, rate*2//25)))
                require(trace.shape == (rate*2//25+1, 3) and np.isfinite(trace).all()
                        and np.all(trace[:, 2] >= 0) and trace[-1, 2] == 0, "Invalid board reaction")
                x, v, _ = trace[-1]
                energies.append((x*x+v*v/stiffness)/amplitude**2)
            changes.append(abs(energies[0]-energies[1]))
            hits = np.flatnonzero(trace[:, 2])
            if gap(peak) > 0:
                require(len(hits) and trace[:, 2].sum()/rate > 0 and energies[1] < reference,
                        "Missing impact or energy loss")
                times.append(abs(hits[0]/rate-brentq(gap, 0., peak))*RATE)
                losses.append(reference-energies[1])
            else:
                require(not len(hits), "Unexpected contact")
                errors.append(max(abs(x-x0)/amplitude, abs(energies[1]-reference)))
        return dict(hits=len(times), free=len(errors), refinement=max(changes),
                    timing_frames=max(times), free_error=max(errors), loss_basis_points=round(losses[-1]*1e4))
