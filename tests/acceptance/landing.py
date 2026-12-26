"""Independent oscillator controls and fretting-hand observations."""
from functools import cached_property
from math import exp, pi, sin

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm

from submediant.component_model import RATE, require
from submediant.guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel, TUNING, validate_guitar_notes
from submediant.performance_model import Note
from submediant.physical_modeler import ModelingRequest
from submediant.string_contact import FrettingHand, HandLimits, PartialContact, Stop, StringMode, Touch

from .catalog import ROOT


OBSERVATIONS = {
    "touch_partial": ("native_error", "energy_error", "rise", "node_change", "improved", "removed"),
    "pull_partial": ("refinement", "time_error", "work_error", "later", "more_work", "extension_error"),
    "fret_phrase": ("stable", "preserved", "conflicts", "peak_fingers", "minimum_pa", "overlap_frames",
                    "max_span_nm", "max_shift_nm"),
}


class LandingActions:
    def __init__(self, compiler: GuitarPhysicsCompiler, contact: PartialContact, hand: FrettingHand):
        self.compiler, self.contact, self.hand = compiler, contact, hand

    @cached_property
    def guitar(self):
        path = ROOT / "examples/instruments/modeler-stiff-guitar.json"
        scale = ModelingRequest.parse(path.read_text(encoding="utf-8")).hypothesis.scale
        model = GuitarPhysicsModel(scale=scale)
        modes = self.compiler.string_modes(model, model.tuning[0], "string-1")
        wire = scale.courses[0]
        require(modes[1].harmonic == 2, "Expected second partial")
        return model, modes, StringMode(wire.length_m*wire.linear_density_kg_m/2,
                                         modes[1].frequency_hz, modes[1].gamma)

    def touch_partial(self, *, age: int, frames: int, displacement_mm: float, resistance: float):
        model, modes, mode = self.guitar
        w = 2*pi*mode.hz
        k = w*w+mode.gamma_s**2
        flow = np.array([[0., 1.], [-k, -2*mode.gamma_s]])
        t = age/RATE
        x, v = expm(flow*t) @ [displacement_mm/1000, 0.]
        corner = model.pluck_fraction
        pluck = 2*sin(2*pi*corner)/((2*pi)**2*corner*(1-corner))
        width = pi*model.pickup_width
        pickup = sin(2*pi*model.pickup_fraction)*sin(width)/width
        native = modes[1].velocity_coefficient*exp(-mode.gamma_s*t)*sin(w*t)
        mapped = v*pluck*pickup*model.output_scale/(2*pi*modes[0].frequency_hz*displacement_mm/1000)

        def energy(x, v):
            return mode.mass_kg*(v*v+k*x*x)/2

        incoming = energy(x, v)
        free = energy(*(expm(flow*(frames/RATE)) @ [x, v]))
        flow[1, 1] -= resistance/mode.mass_kg
        target = energy(*(expm(flow*(frames/RATE)) @ [x, v]))
        curves = []
        for position in (.25, .5):
            path = self.contact.land(mode, x, v, 2, position, resistance, 4*RATE, 4*frames)
            require(path.shape == (4*frames+1, 2) and np.array_equal(path[0], [x, v])
                    and np.isfinite(path).all(), "Expected complete landing from incoming state")
            curves.append(energy(*path.T))
        peak, node = curves
        return dict(native_error=abs(mapped-native),
                    energy_error=max(abs(peak[-1]/target-1), abs(node[-1]/free-1)),
                    rise=np.max(np.diff(curves))/incoming, node_change=abs(node[-1]-free)/incoming,
                    improved=bool(abs(peak[-1]-target) < abs(free-target)),
                    removed=(free-peak[-1])/incoming)

    def pull_partial(self, *, speed: float, spring: float, release_mm: float):
        mode = self.guitar[2]
        release = release_mm/1000
        stiffness = mode.mass_kg*((2*pi*mode.hz)**2+mode.gamma_s**2)

        def solve(coupled, refinement):
            def threshold(t, y):
                return speed*t-(y[0] if coupled else 0.)-release

            def rhs(t, y):
                x, v, _ = y
                force = spring*(threshold(t, y)+release)
                return v, (force-stiffness*x)/mode.mass_kg-2*mode.gamma_s*v, force*v

            threshold.terminal = True
            result = solve_ivp(rhs, (0., .005), (0., 0., 0.), method="DOP853",
                               max_step=1/(RATE*refinement), rtol=1e-11, atol=1e-16,
                               events=threshold)
            require(result.status == 1, "Missing reference separation")
            return result.t[-1], result.y[2, -1]

        coarse, fine = [np.array([solve(c, n) for c in (False, True)]) for n in (8, 16)]
        fixed, moving = [self.contact.pick(mode, speed, spring, release, c, RATE*4, RATE//50)
                         for c in (False, True)]
        errors = abs(np.array([(r.time_s, r.work_j) for r in (fixed, moving)])/fine-1)
        return dict(refinement=np.max(abs(coarse/fine-1)), time_error=max(errors[:, 0]),
                    work_error=max(errors[:, 1]), later=moving.time_s > fixed.time_s,
                    more_work=moving.work_j > fixed.work_j, extension_error=abs(fixed.time_s*speed-release))

    def fret_phrase(self, *, strings: list, touches: list, speed: float):
        notes = tuple(Note(f"t{i}", (i//2)*3600, 2400, (50, 55)[i%2], .5, f"string-{s}")
                      for i, s in enumerate(strings))
        validate_guitar_notes(GuitarPhysicsModel(), notes, 6000)

        def stops():
            return tuple(Stop(s, n.pitch-TUNING[s-1], n.start_frame, n.end_frame)
                         for n, s in zip(notes, strings, strict=True))

        gates = stops()
        contacts = tuple(Touch(**row) for row in touches)
        limits = HandLimits(.648, .009, .095, .012, .00004, 25000, speed)
        results = [self.hand.measure(gates, contacts, limits, block) for block in (127, 512, 6000)]
        r = results[0]
        return dict(stable=all(v == r for v in results),
                    preserved=gates == stops() and [g.string for g in gates] == strings,
                    conflicts=",".join(sorted(r.conflicts)) or "none", peak_fingers=r.peak_fingers,
                    minimum_pa=round(r.minimum_pa, 8), overlap_frames=r.overlap_frames,
                    max_span_nm=round(1e9*r.max_span_m), max_shift_nm=round(1e9*r.max_shift_m))
