"""Observe live guitar switches, Cedar pitch trajectories and free string modes."""
from dataclasses import replace
from math import pi

import numpy as np
from pyiv import get_injector
from scipy.linalg import expm

from submediant.audio_component import BlockOptions
from submediant.cedar_native import ExpressiveCedarBank, pitch_phase, release_data
from submediant.component_model import RATE, integer, require
from submediant.guitar_candidate import (
    GuitarCandidateFactory, GuitarCandidateOptions, GuitarPhysicsCompiler, GuitarPhysicsModel,
)
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_fault import BoundedSwitch, FaultCandidateConfig, FaultChange
from submediant.luthier_strings import InstrumentCondition
from submediant.performance_model import BendPoint, Note
from submediant.physical_modeler import ModelingRequest
from submediant.string_handling import StringHandlingRenderer

from .catalog import ROOT


OBSERVATIONS = {
    "condition_switch": ("changed", "mint_unchanged", "repeatable", "partition_error",
                         "mix_error", "tail_matches", "step_reduction_percent"),
    "switch_sweep": ("positions", "valid_weights", "same_hashes", "abrupt_pico", "mint_unchanged",
                     "optimized", "optimum_error", "absolute_peak", "max_ratio", "cosine_excess", "strict_gain", "largest_step_fs", "smaller_maximum",
                     "relative_passes", "worse_than_splice", "min_capacity"),
    "finger_path": ("pitch_thresholds", "movement_frames", "separate_contacts",
                    "phase_error_rad", "age_end", "final_pitch"),
    "free_partial": ("frequency_millihz", "incoming_pj", "remaining_pj"),
}


class StringSessions:
    """Give both standalone endpoints and each scheduled switch independent bindings."""

    def bank(self, model, initial, change=None):
        class Setup(FamilyCandidateConfig if change is None else FaultCandidateConfig):
            def get_guitar_assembly(self):
                return replace(super().get_guitar_assembly(), condition=initial)

            def get_fault_change(self):
                return change

        return get_injector(Setup()).inject(GuitarCandidateFactory).create(model)


def _probe(course, duration, velocity, seed, domain, severity):
    model = GuitarPhysicsModel()
    integer(course, 1, 6, "course")
    note = Note("probe", 0, duration, model.tuning[course-1], velocity, f"string-{course}")
    mint = InstrumentCondition(seed=seed)
    require(domain in ("tuning", "loss", "noise", "exciter", "structure"), "Unknown condition")
    return model, note, mint, replace(mint, **{domain: severity})


class StringActions:
    def __init__(self, sessions: StringSessions, handling: StringHandlingRenderer,
                 compiler: GuitarPhysicsCompiler, options: GuitarCandidateOptions, optimizer: BoundedSwitch):
        self.optimizer = optimizer
        self.sessions, self.handling = sessions, handling
        self.compiler, self.options = compiler, options

    def condition_switch(self, *, course: int, seed: int, domain: str, severity: float,
                         duration: int, velocity: float, frames: int, start: int,
                         span: int, block: int) -> dict:
        model, note, mint, worn = _probe(course, duration, velocity, seed, domain, severity)
        require(start + span < duration < frames, "Transition requires a ringing tail")

        def static(condition):
            return self.sessions.bank(model, condition).process((note,), {}, frames).outputs["out"]

        a, b = static(mint), static(worn)
        bank = self.sessions.bank(model, mint, FaultChange(worn, start, span))
        out = bank.process((note,), {}, frames).outputs["out"]
        split = np.concatenate([part.outputs["out"] for part in bank.audio_blocks(
            (note,), {}, frames, BlockOptions(block))])
        ticks = np.arange(frames)
        # Independent sine-squared envelope checked against actual filtered playback.
        expected = np.sin(.5*pi*np.clip((ticks-start)/span, 0., 1.))**2
        splice = abs(b[start]-a[start])
        require(splice > 0, "Unresolved abrupt step")
        weights = bank.switch.weights(ticks, start, span)
        step = np.max(abs(np.diff(weights) * (b-a)[1:]))
        return dict(changed=bool(np.any(a != b)), mint_unchanged=np.array_equal(a, static(InstrumentCondition())),
                    repeatable=np.array_equal(b, static(worn)), partition_error=np.max(abs(split-out)),
                    mix_error=np.max(abs(out - (a*(1-expected)+b*expected))),
                    tail_matches=bool(np.any(b[duration:]) and np.array_equal(out[start+span:], b[start+span:])),
                    step_reduction_percent=round(float(100*(1-step/splice)), 2))

    def switch_sweep(self, *, course: int, seed: int, domain: str, severity: float,
                     duration: int, velocity: float, frames: int, epochs: list[int],
                     phases: int, span: int, max_increment: float, ratio: float,
                     optimize: bool = False) -> dict:
        model, note, mint, worn = _probe(course, duration, velocity, seed, domain, severity)
        a, b = [self.sessions.bank(model, c).process((note,), {}, frames).outputs["out"]
                for c in (mint, worn)]
        period = RATE / (440 * 2**((note.pitch-69)/12))
        starts = np.array([epoch + round(i*period/phases) for epoch in epochs for i in range(phases)])
        require(len(starts) == len(set(starts)) > 0 and min(starts) >= 0 and max(starts)+span < duration,
                "Expected distinct complete transitions")
        switch = self.sessions.bank(model, mint, FaultChange(worn, int(starts[0]), span)).switch
        ticks = np.arange(span+1)
        weights = np.stack([switch.weights(ticks+start, int(start), span) for start in starts])
        steps = np.diff(weights, axis=1)
        delta = abs(b-a)
        splice = delta[starts]
        cost = delta[starts[:, None] + np.arange(1, span+1)]
        peak = np.max(abs(steps)*cost, axis=1)
        # Necessary capacity under the requested budget, independent of any optimizer.
        budget = ratio*splice[:, None]
        caps = np.full(cost.shape, max_increment, dtype=float)
        np.divide(budget, cost, where=cost>0, out=caps)
        capacity = np.minimum(caps, max_increment).sum(axis=1)
        control = self.endpoint_control(model, note, mint, worn, frames, a, b, epochs[0])
        if optimize:
            optimized = np.stack([self.optimizer.weights(row.copy(), max_increment) for row in cost])
            increments = np.diff(optimized, axis=1, prepend=0.)
            require(optimized.shape == cost.shape and np.all(optimized[:, -1] == 1.)
                    and np.all(increments >= 0.) and np.max(increments) <= max_increment+1e-14,
                    "Invalid optimized switch")
            actual = np.max(increments*cost, axis=1)
            # Independent bisection on attainable total weight at a proposed peak.
            low, high = np.zeros(len(starts)), cost.max(axis=1)
            for _ in range(50):
                limit = (low+high)/2
                caps.fill(max_increment)
                np.divide(limit[:, None], cost, where=cost>0, out=caps)
                feasible = np.minimum(caps, max_increment).sum(axis=1) >= 1.
                high[feasible] = limit[feasible]
                low[~feasible] = limit[~feasible]
            require(np.all(splice > 0.), "Silent switch reference")
            control.update(optimized=len(actual), optimum_error=np.max(abs(high-actual)),
                           absolute_peak=actual.max(), max_ratio=np.max(actual/splice),
                           cosine_excess=np.max(actual-peak), strict_gain=np.max(peak-actual))
        return dict(**control, positions=len(starts), valid_weights=bool(np.all(weights[:, 0] == 0) and np.all(weights[:, -1] == 1)
                    and np.all(steps >= 0)), largest_step_fs=peak.max(),
                    smaller_maximum=bool(peak.max() < splice.max()),
                    relative_passes=int(np.count_nonzero(peak <= ratio*splice)),
                    worse_than_splice=int(np.count_nonzero(peak > splice)), min_capacity=capacity.min())

    def finger_path(self, *, course: int, start: int, end: int, lead: int,
                    travel: int, segments: int, velocity: float) -> dict:
        model = GuitarPhysicsModel.parse(release_data()["model"])
        bank = ExpressiveCedarBank(model, self.compiler, self.options, self.handling)
        voice = f"string-{course}"
        if segments == 0:
            bends = (BendPoint(lead, 0.), BendPoint(lead+travel-1, end-start))
            notes = [Note("root", 0, lead+travel, start, velocity, voice, bends=bends)]
        else:
            require(travel % segments == 0 and (end-start) % segments == 0, "Unequal slide segments")
            notes = [Note("root", 0, lead, start, velocity, voice)]
            for i in range(1, segments+1):
                notes.append(Note(f"step-{i}", notes[-1].end_frame, travel//segments,
                                  start+(end-start)*i//segments, velocity, voice, slide_from=notes[-1].id))
        state = bank.block_state(tuple(notes), RATE)
        try:
            pitches, offsets = [], []
            for note in notes:
                detail = state["expression"][note.id]
                hz, phase = pitch_phase(detail["knots"], np.arange(note.duration_frames))
                pitches.extend(hz)
                offsets.extend(detail["phase0"] + phase)
            exact = np.cumsum([0., *pitches[:-1]]) * (2*pi/RATE)
            thresholds = np.arange(.5, abs(end-start), 1.)
            pitch = 69 + 12*np.log2(np.array(pitches[lead:])/440)
            crossed = np.searchsorted((pitch-start)*np.sign(end-start), thresholds)
            events = state["handling_events"]
            moves = [e.start-lead for e in events if e.kind == "movement"]
            return dict(pitch_thresholds=" ".join(map(str, crossed)),
                        movement_frames=" ".join(map(str, moves)) or "none",
                        separate_contacts=sum(e.kind == "contact" for e in events),
                        phase_error_rad=np.max(abs(exact-offsets)), age_end=detail["age_end"],
                        final_pitch=detail["pitch"])
        finally:
            bank.release_block_state(state)

    def free_partial(self, *, course: int, fret: int, harmonic: int, displacement_mm: float,
                     age: int, interval: int) -> dict:
        path = ROOT / "examples/instruments/modeler-stiff-guitar.json"
        scale = ModelingRequest.parse(path.read_text(encoding="utf-8")).hypothesis.scale
        model = GuitarPhysicsModel(scale=scale)
        partial = self.compiler.string_modes(model, model.tuning[course-1]+fret,
                                             f"string-{course}")[harmonic-1]
        wire = scale.courses[course-1]
        mass = .5*wire.length_m*wire.linear_density_kg_m*2**(-fret/12)
        stiffness_per_mass = (2*pi*partial.frequency_hz)**2 + partial.gamma**2
        flow = np.array([[0., 1.], [-stiffness_per_mass, -2*partial.gamma]])

        def energy_pj(frame):
            x, v = expm(flow*(frame/RATE)) @ [displacement_mm/1000, 0.]
            return round(1e12*.5*mass*(v*v+stiffness_per_mass*x*x))

        return dict(frequency_millihz=round(1000*partial.frequency_hz),
                    incoming_pj=energy_pj(age), remaining_pj=energy_pj(age+interval))

    def endpoint_control(self, model, note, mint, worn, frames, a, b, start):
        """Match factory output to independent static banks on this numerical platform."""
        from hashlib import sha256
        from submediant.luthier_strings import FamilyGuitarBank, HardwareModes, GuitarBridge

        def reference(condition):
            class Static(FamilyCandidateConfig):
                def get_guitar_assembly(self):
                    return replace(super().get_guitar_assembly(), condition=condition)

            injector = get_injector(Static())
            bank = FamilyGuitarBank(model, self.compiler, self.options,
                                    injector.inject(HardwareModes), injector.inject(GuitarBridge))
            return bank.process((note,), {}, frames).outputs['out']

        def digest(x):
            return sha256(x.astype('<f8').tobytes()).digest()

        require(np.any(a != b), 'Inactive condition')
        return dict(same_hashes=digest(a)==digest(reference(mint)) and digest(b)==digest(reference(worn)),
                    mint_unchanged=np.array_equal(a, reference(replace(mint, seed=mint.seed ^ 1))),
                    abrupt_pico=round(abs(b[start]-a[start])*1e12))
