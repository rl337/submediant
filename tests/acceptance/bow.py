"""Observe bow contact under prescribed motion and ordered static supports."""
from math import exp

import numpy as np
from pyiv import get_injector

from submediant.bowed_equipment import CelloDefinition
from submediant.component_model import RATE, require
from submediant.equipment_model import Connection, Endpoint, EquipmentStudioDefinition, MixerDefinition
from submediant.luthier_equipment import (
    BowSurface, FamilyEquipmentConfig, RibbonLoad, RosinContact, SurfaceState,
)
from submediant.luthier_ribbon import FlexibleRibbon
from submediant.luthier_rosin import ExponentialRosin
from submediant.performance_model import MusicalPart, MusicalSong, PartAssignment, PerformanceBinding


OBSERVATIONS = {
    "bow_reversal": ("baseline_onset", "candidate_onset", "cooling_error", "rest_heat",
                     "relative_work_change", "lift_force_n", "lift_deflection_m"),
    "bow_crossing": ("baseline_error_frames", "candidate_error_frames", "timing_change_frames"),
    "ribbon_balance": ("baseline_error_n", "candidate_error_n", "balance_error_n",
                       "minimum_force_n", "loaded_mask", "baseline_mask"),
}


class BowSessions:
    """Resolve fresh production services for an independent contact measurement."""

    def _session(self, config):
        cello = CelloDefinition("cello", "Cello")
        devices = (cello, MixerDefinition("mix", "Master"))
        cable = Connection(Endpoint(cello.id, "out"), Endpoint("mix", "in"))
        studio = EquipmentStudioDefinition("bow", devices, (cable,), Endpoint("mix", "out"))
        part = MusicalPart("strings", cello.family, ())
        song = MusicalSong("Contact", RATE, (part,))
        binding = PerformanceBinding((PartAssignment(part.id, cello.id),))
        return get_injector(config(song, studio, binding))

    def contact(self, surface: BowSurface, exponential: bool) -> RosinContact:
        class Workshop(FamilyEquipmentConfig):
            def get_bow_surface(self): return surface
            def get_rosin_contact_class(self):
                return ExponentialRosin if exponential else super().get_rosin_contact_class()

        return self._session(Workshop).inject(RosinContact)

    def ribbon(self, flexible: bool) -> RibbonLoad:
        class Workshop(FamilyEquipmentConfig):
            def get_ribbon_load_class(self):
                return FlexibleRibbon if flexible else super().get_ribbon_load_class()

        return self._session(Workshop).inject(RibbonLoad)


def _reverse(model, speed, rest, warmup, warm_speed, load, duration):
    state = SurfaceState((), None, np.empty((0, 2)))
    for _ in range(round(warmup * RATE)):
        model.advance(state, load, warm_speed)
    hot = state.temperature
    lift = max(abs(model.advance(state, 0., 0.)) for _ in range(round(rest * RATE)))
    residual = abs(state.displacement)
    heat = state.temperature
    cooling_error = abs(heat - hot * exp(-rest / model.surface.cooling_s))
    onset, work = None, 0.
    for i in range(1, round(duration * RATE) + 1):
        cap = load * (.25 + .45 / (1 + state.temperature * model.cooling))
        force = model.advance(state, load, -speed)
        require(-cap <= force <= 0., "Reverse force outside friction limit")
        if onset is None and -force == cap:
            onset = i
        work -= force * speed / RATE
    require(onset is not None and work > 0, "Unresolved reverse stroke")
    return onset, work, heat, cooling_error, lift, residual


def _crossing(model, speed, heat, load, duration):
    # A high load keeps the contact sticking while we observe the crossing
    # against the independently cooling cap at the requested load.
    state = SurfaceState((), None, np.empty((0, 2)))
    previous = -load * (.25 + .45 / (1 + heat))
    for frame in range(1, round(duration * RATE) + 1):
        force = model.advance(state, 2 * load, -speed)
        cap = load * (.25 + .45 / (1 + heat * exp(-frame / (RATE * model.surface.cooling_s))))
        residual = -force - cap
        if residual >= 0:
            return frame - 1 - previous / (residual - previous)
        previous = residual
    raise ValueError("Missing slip crossing")


class BowActions:
    def __init__(self, sessions: BowSessions):
        self.sessions = sessions

    def bow_reversal(self, *, reverse_m_s: float, admittance: float, heat_gain: float,
                     rest_s: float, warmup_s: float, warm_m_s: float, load_n: float,
                     duration_s: float) -> dict:
        surface = BowSurface(torsional_admittance=admittance, heat_gain=heat_gain)
        a, b = [_reverse(self.sessions.contact(surface, use_exp), reverse_m_s, rest_s,
                         warmup_s, warm_m_s, load_n, duration_s) for use_exp in (False, True)]
        return {"baseline_onset": a[0], "candidate_onset": b[0], "rest_heat": b[2],
                "cooling_error": max(a[3], b[3]), "relative_work_change": abs(b[1] / a[1] - 1),
                "lift_force_n": max(a[4], b[4]), "lift_deflection_m": max(a[5], b[5])}

    def bow_crossing(self, *, reverse_m_s: float, admittance: float, rest_heat: float,
                     load_n: float, duration_s: float, reference_frame: float) -> dict:
        surface = BowSurface(torsional_admittance=admittance, heat_gain=0.)
        a, b = [_crossing(self.sessions.contact(surface, use_exp), reverse_m_s, rest_heat,
                          load_n, duration_s) for use_exp in (False, True)]
        return {"baseline_error_frames": abs(a - reference_frame),
                "candidate_error_frames": abs(b - reference_frame),
                "timing_change_frames": abs(b - a)}

    def ribbon_balance(self, *, gaps_mm: list[float], stiffness_n_m: list[float],
                       load_n: float, threshold_n: float, reference_n: list[float]) -> dict:
        gaps = np.asarray(gaps_mm) / 1000
        target = np.asarray(reference_n)
        require(target.shape == gaps.shape, "Each string needs a force reference")
        a, b = [self.sessions.ribbon(flexible).distribute(load_n, gaps, stiffness_n_m)
                for flexible in (False, True)]

        def mask(forces):
            return "".join("1" if value > threshold_n else "0" for value in forces)

        return {"baseline_error_n": float(max(abs(a - target))),
                "candidate_error_n": float(max(abs(b - target))),
                "balance_error_n": float(abs(sum(b) - load_n)),
                "minimum_force_n": float(min(b)), "loaded_mask": mask(b), "baseline_mask": mask(a)}
