"""Observe bow contact under prescribed motion and ordered static supports."""
from hashlib import sha256
import json
from pathlib import Path
from math import ceil, exp, expm1

import numpy as np
from pyiv import get_injector
from scipy.optimize import brentq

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
    "matched_cooling": ("cases", "delay_frames", "error_ratio", "change_frames", "work_change",
                        "cooling_error", "minimum_shift", "max_shift"),
    "slip_resolution": ("frame", "frame_error", "boundary", "cooling_error", "lift_force", "lift_residual"),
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

    def slip_resolution(self, *, speed: float, heat_gain: float, admittance: float, rest_s: float):
        surface = BowSurface(torsional_admittance=admittance, heat_gain=heat_gain)
        onset, _, heat, cooling, lift, residual = _reverse(
            self.sessions.contact(surface, False), speed, rest_s, .4, .6, 1., .02)

        def difference(t):
            k = surface.stiffness_n_m*t
            force = speed*(-expm1(-admittance*k)/admittance if admittance else k)
            return force-(.25+.45/(1+heat*exp(-t/surface.cooling_s)))

        time = brentq(difference, 0., .02, xtol=1e-14)*RATE
        # Exact integral-frame crossings can straddle ceil under roundoff.
        nearest = round(time)
        boundary = abs(time-nearest) < 1e-8
        return dict(frame=onset, frame_error=abs(onset-(nearest if boundary else ceil(time))),
                    boundary=boundary, cooling_error=cooling, lift_force=lift, lift_residual=residual)

    def matched_cooling(self, *, heat_gain: float):
        raw = (Path(__file__).resolve().parents[1]/"fixtures/bow/s01-before.json").read_bytes()
        require(sha256(raw).hexdigest() == "3d3161ca50534abf29a9d68db05873d01b193c1bbe34f4d82bc05c8ad694403b",
                "Changed S01 measurements")
        capture = json.loads(raw)
        require(capture["measurement_sha256"] ==
                "5ebbbe32b4d029dfe3538749424309bd8ee6183de0d33d3e933db1b2d3b84d42"
                and capture["implementation"] == RosinContact.implementation_id, "Unmatched S01 source")
        controls = {(r["speed_m_s"], r["rest_s"]): r for r in capture["cases"]
                    if r["surface"]["heat_gain"] == heat_gain and not r["surface"]["torsional_admittance"]}
        previous = current = 0.
        delays, changes, timings, work, cooling = [], [], {}, [], []
        for row in capture["cases"]:
            surface = BowSurface(**row["surface"])
            if surface.heat_gain != heat_gain:
                continue
            speed, rest = -row["speed_m_s"], row["rest_s"]
            counterpart = controls[-speed, rest]
            heat = counterpart["recovered"]
            admittance = surface.torsional_admittance

            def residual(t):
                k = surface.stiffness_n_m*t
                sticking = -expm1(-admittance*k)/admittance if admittance else k
                return speed*sticking-(.25+.45/(1+heat*exp(-t/surface.cooling_s)))

            target = RATE*brentq(residual, 0., .02, xtol=1e-14)
            old, new = (self.sessions.contact(surface, use_exp) for use_exp in (False, True))
            require(old.surface == new.surface == surface, "Changed surface")
            a, b = (_crossing(model, speed, heat, 1., .02) for model in (old, new))
            require(abs(b-target) <= .01, "Incorrect interpolated slip")
            if admittance:
                previous += abs(a-target)
                current += abs(b-target)
                delays.append(b-RATE*counterpart["reference_s"])
            else:
                changes.append(abs(b-a))
            timings[speed, admittance, rest] = b
            _, energy, _, error, _, _ = _reverse(new, speed, rest, .4, .6, 1., .02)
            work.append(abs(energy/row["drive_work_j"]-1))
            cooling.append(error)
        shifts = [timings[v, a, .48]-timings[v, a, .01] for v in (.09, .14) for a in (0., .08)]
        require(previous > 1e-6, "Unresolved baseline")
        return dict(cases=len(timings), delay_frames=min(delays), error_ratio=current/previous,
                    change_frames=max(changes), work_change=max(work), cooling_error=max(cooling),
                    minimum_shift=min(shifts), max_shift=max(map(abs, shifts)))
