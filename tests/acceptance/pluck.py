"""Measure discrete plucks, fret crossings and finger work on two guitar fixtures."""
from dataclasses import replace
from functools import cached_property
from itertools import product
from math import exp, log2, pi, sqrt

import numpy as np
from scipy.integrate import quad, solve_ivp
from scipy.linalg import expm

from submediant.cedar_native import ExpressiveCedarBank, release_data
from submediant.component_model import RATE, require
from submediant.guitar_candidate import GuitarCandidateOptions, GuitarPhysicsCompiler, GuitarPhysicsModel
from submediant.performance_model import BendPoint, Note, StringPitch, StrumDirection, StrummedChord
from submediant.physical_modeler import ModelingRequest
from submediant.pluck_motion import CourseContact, FingerMotion, FretMotion, FretSegment, PickMotion
from submediant.string_handling import StringHandlingRenderer

from .catalog import ROOT


OBSERVATIONS = {
    "sample_plucks": ("refinement", "saddle_gain_m", "neck_gain_m", "error_m", "work_error_j", "null_m"),
    "sweep_courses": ("pairs", "error_ns", "reset_ns", "second_change_ns", "independent_ns"),
    "cross_frets": ("windows", "frames", "consistent", "bend_loss", "falling", "upper_db",
                    "difference_db", "fundamental_db"),
    "join_frets": ("cases", "prior_events", "event_errors", "energy_error_j", "gain_j",
                   "travel_error_m", "reduced", "mute_difference_j"),
    "stretch_course": ("error_cents", "gain_cents", "min_cents", "ratio_error"),
}


class PluckActions:
    def __init__(self, pick: PickMotion, fret: FretMotion, finger: FingerMotion,
                 compiler: GuitarPhysicsCompiler, options: GuitarCandidateOptions,
                 handling: StringHandlingRenderer):
        self.pick, self.fret, self.finger = pick, fret, finger
        self.compiler, self.options, self.handling = compiler, options, handling

    @cached_property
    def guitar(self):
        path = ROOT/"examples/instruments/modeler-stiff-guitar.json"
        return GuitarPhysicsModel(scale=ModelingRequest.parse(path.read_text(encoding="utf-8")).hypothesis.scale)

    def sample_plucks(self, *, frets: list, nulls: list, work_j: float):
        wire = self.guitar.scale.courses[0]
        errors, gains, zeros, work, refinement = [], [], [], [], []
        for fret, null in zip(frets, nulls, strict=True):
            length = wire.length_m*2**(-fret/12)
            mass = wire.linear_density_kg_m*length/2

            def measured(fraction, anchor=None):
                model = replace(self.guitar, pluck_fraction=fraction, pluck_anchor=anchor)
                modes = self.compiler.string_modes(model, model.tuning[0]+fret, "string-1")[:8]
                require([m.harmonic for m in modes] == list(range(1, 9)), "Missing partial")
                omega = 2*pi*np.array([m.frequency_hz for m in modes])
                decay = np.array([m.gamma for m in modes])
                k = np.arange(1, 9)*wire.length_m/length
                aperture = np.sin(pi*k*model.pickup_fraction)*np.sinc(k*model.pickup_width/2)
                gain = -model.output_scale*aperture*(omega+decay**2/omega)/omega[0]
                require(np.min(abs(gain)) > 1e-5, "Pickup near a null")
                shape = np.array([m.velocity_coefficient for m in modes])/gain
                return shape, mass*(omega**2+decay**2)

            fixed, stiffness = measured(.125, "saddle")
            neck, _ = measured(.125)
            unit = _triangle(1/null, 64)
            refinement.append(np.max(abs(unit-_triangle(1/null, 32))))

            def normalize(shape):
                return shape*sqrt(2*work_j/(stiffness@np.square(shape)))

            target = normalize(unit)
            shape, _ = measured(self.pick.position(length/null, length))
            result = self.pick.displacement(shape, stiffness, work_j)
            errors.append(np.sum(abs(result-target)))
            gains.append([np.sum(abs(normalize(x)-target))-errors[-1] for x in (fixed, neck)])
            zeros.append(abs(result[null-1]))
            work.append(abs(stiffness@np.square(result)/2-work_j))
        saddle, neck = np.sum(gains, axis=0)
        return dict(refinement=np.max(refinement), saddle_gain_m=saddle, neck_gain_m=neck,
                    error_m=np.max(errors), work_error_j=np.max(work), null_m=np.max(zeros))

    def sweep_courses(self, *, spread: int, first_factor: float):
        errors, reset, shifts, independent = [], [], [], []
        for direction, skip, raised in product(("up", "down"), (False, True), (False, True)):
            strings = tuple(StringPitch(f"string-{i}", pitch+(12 if i == 2 and raised else 0))
                            for i, pitch in enumerate(self.guitar.tuning, 1) if not skip or i not in (2, 5))
            notes = StrummedChord("sweep", 0, 2400, .5, StrumDirection(direction), spread, strings).expand()
            expected = strings if direction == "down" else strings[::-1]
            contacts = []
            for i, (note, string) in enumerate(zip(notes, expected, strict=True)):
                require((note.voice, note.pitch, note.start_frame) ==
                        (string.voice, string.pitch, i*spread//(len(strings)-1)), "Changed score order")
                course = self.guitar.scale.courses[int(note.voice[-1])-1]
                hz = 440*2**((note.pitch-69)/12)
                contacts.append(CourseContact(note.start_frame, course.length_m, course.tension_n(hz)))
            results, controls = [], []
            for factor in (1., first_factor):
                first = replace(contacts[0], tension_n=contacts[0].tension_n*factor)
                attacks = (first, *contacts[1:])
                baseline = _adaptive(attacks, True)
                target = _adaptive(attacks, False)
                trial = self.pick.sweep(attacks, .2, 1., 24, 300., .9)
                require(len(trial) == len(target), "Incomplete pick sweep")
                errors.extend(abs(np.subtract(trial, target)))
                reset.append(abs(trial[0]-baseline[0]))
                results.append(trial[1])
                controls.append(baseline[1])
            shifts.append(results[0]-results[1])
            independent.append(abs(controls[0]-controls[1]))
        return dict(pairs=len(shifts), error_ns=np.max(errors), reset_ns=np.max(reset),
                    second_change_ns=np.min(shifts), independent_ns=np.max(independent))

    def _path(self, start, end, parts):
        model = GuitarPhysicsModel.parse(release_data()["model"])
        bank = ExpressiveCedarBank(model, self.compiler, self.options, self.handling)
        if parts:
            notes = [Note("root", 0, 480, start, .5, "string-1")]
            for i in range(1, parts+1):
                notes.append(Note(f"link-{i}", notes[-1].end_frame, 750//parts,
                                  start+(end-start)*i//parts, .5, "string-1", slide_from=notes[-1].id))
        else:
            bends = (BendPoint(480, 0.), BendPoint(1229, end-start))
            notes = [Note("root", 0, 1230, start, .5, "string-1", bends=bends)]
        state = bank.block_state(tuple(notes), RATE)
        try:
            segments = []
            for note in notes:
                if note.bends or note.slide_from:
                    x, y = state["expression"][note.id]["knots"]
                    require(note.start_frame+x[-2] == 480+sum(s.frames for s in segments),
                            "Gap in Cedar expression")
                    index = len(segments)
                    step = (end-start)/(parts or 1)
                    require((y[-2], y[-1]) == (start+index*step, start+(index+1)*step),
                            "Changed Cedar pitch endpoints")
                    origin = self.guitar.tuning[0]
                    segments.append(FretSegment(x[-1]-x[-2]+1, y[-2]-origin, y[-1]-origin,
                                                note.slide_from is not None))
            require(sum(s.frames for s in segments) == 750, "Incomplete Cedar motion")
            return tuple(segments), state["entries"][0][1]
        finally:
            bank.release_block_state(state)

    def cross_frets(self, *, start: int, end: int, crossings: list, blocks: list):
        invariant = falling = True
        whole = None
        lower, difference, fundamental, bends = [], [], [], []
        for parts in (1, 5, 0):
            path, modes = self._path(start, end, parts)
            traces = [self.fret.trace(path, 34, .002, block) for block in blocks]
            trace = traces[0]
            if parts == 1:
                whole = trace
            invariant &= all(t == trace for t in traces)
            invariant &= trace.crossings == (tuple(crossings) if parts else ())
            invariant &= not parts or trace == whole
            if not parts:
                bends.extend(abs(np.asarray(trace.integral_s)))
                bends.extend(abs(np.asarray(trace.command)))
            for frame in crossings:
                losses = [_attenuation(modes, trace, frame, rate) for rate in (40., 16.)]
                if not parts:
                    bends.extend(np.abs(losses).ravel())
                    continue
                falling &= trace.command[frame+33] > trace.command[frame+60] > 0
                lower.append(losses[1][0])
                difference.append(losses[0][0]-losses[1][0])
                fundamental.extend(abs(loss[1]) for loss in losses)
        return dict(windows=len(lower), frames=" ".join(map(str, whole.crossings)) or "none",
                    consistent=bool(invariant), bend_loss=np.max(bends), falling=bool(falling),
                    upper_db=np.min(lower), difference_db=np.min(difference),
                    fundamental_db=np.max(fundamental))

    def join_frets(self, *, start: int, end: int, action: str):
        require(action in ("hammer", "pull"), "Unknown action")
        course = self.guitar.scale.courses[0]
        pitch = self.guitar.tuning[0]
        fret = end-pitch
        length = course.length_m*2**(-fret/12)
        travel = abs(length-course.length_m*2**((pitch-start)/12))
        mass = course.linear_density_kg_m*length/2
        frequencies = [course.partial(440*2**((pitch-69)/12), fret, n)[0] for n in range(1, 5)]
        errors, gains, distances, reductions, differences = [], [], [], [], []
        prior = mismatches = 0
        for kind in ("slide", "bend", action):
            path, _ = self._path(start, end, int(kind != "bend"))
            old = self.fret.trace(path, 34, .002, 127).crossings
            movement = path if kind != action else ()
            frames = self.fret.trace(movement, 34, .002, 127).crossings if movement else ()
            hammer, pull = kind == "hammer", kind == "pull"
            expected = ((75, 225, 375, 525, 675) if kind == "slide" else (), hammer, pull, hammer or pull)
            energies = []
            for mute in (0., .125, .25):
                target = _reference(mass, frequencies, kind, mute)
                actual = self.finger.release(mass, frequencies, 480, .0001, .4, .00006 if hammer else 0.,
                                             .00015 if pull else 0., mute, .08, course.length_m, movement)
                before = (old, False, False, False)
                after = (frames, actual.landed, actual.lifted, actual.launch_j > .0001+1e-12)
                prior += sum(a != b for a, b in zip(before, expected, strict=True))
                mismatches += sum(a != b for a, b in zip(after, expected, strict=True))
                distances.append(abs(actual.travel_m-(travel if kind == "slide" else 0.)))
                energies.append(actual.remaining_j)
                errors.append(np.max(abs(np.array([actual.launch_j, actual.remaining_j])-target)))
                gains.append(np.max(abs(.0001-target))-errors[-1])
            reductions.append(energies[0]-max(energies[1:]))
            differences.append(abs(energies[1]-energies[2]))
        return dict(cases=len(errors), prior_events=prior, event_errors=mismatches,
                    energy_error_j=np.max(errors), gain_j=np.sum(gains), travel_error_m=np.max(distances),
                    reduced=bool(np.min(reductions) > 0), mute_difference_j=np.min(differences))

    def stretch_course(self, *, frets: list, amplitude_m: float):
        wire = self.guitar.scale.courses[0]
        opening = 440*2**((self.guitar.tuning[0]-69)/12)
        shifts, errors, gains, ratios = [], [], [], []
        for fret in frets:
            static = wire.partial(opening, fret, 1)[0]
            length = wire.length_m*2**(-fret/12)
            for amplitude in (amplitude_m, 2*amplitude_m):
                slope = pi*amplitude/length
                strain, residual = quad(lambda x: sqrt(1+(slope*np.cos(pi*x))**2)-1, 0., 1., epsabs=1e-14)
                require(residual < 1e-12, "Unresolved extension")
                extra = strain*wire.young_pa*pi*(wire.core_diameter_m/2)**2
                shifted = sqrt(static**2+extra/(4*length**2*wire.linear_density_kg_m))
                target = 1200*log2(shifted/static)
                shifts.append(self.finger.excursion(wire, opening, fret, amplitude))
                errors.append(abs(target-shifts[-1]))
                gains.append(abs(target)-errors[-1])
            ratios.append(abs(shifts[-1]/shifts[-2]-4) if shifts[-2] > 0 else 4.)
        return dict(error_cents=np.max(errors), gain_cents=np.sum(gains), min_cents=np.min(shifts),
                    ratio_error=np.max(ratios))


def _triangle(corner, points):
    nodes, weights = np.polynomial.legendre.leggauss(points)
    t = (nodes+1)/2
    k = pi*np.arange(1, 9)[:, None]
    return (corner*t*np.sin(k*corner*t)+(1-corner)*(1-t)*np.sin(k*(corner+(1-corner)*t)))@weights


def _adaptive(contacts, reset):
    bend = end = 0.
    impulses = []
    for c in contacts:
        start = c.frame/RATE
        bend = 0. if reset else bend*exp(-(start-end)*300/.9)
        stiffness = c.tension_n*(1/(.2*c.length_m)+1/(.8*c.length_m))

        def derivative(t, state):
            force = stiffness*max(0., t-state[0])
            return (force-300*state[0])/.9, force

        solution = solve_ivp(derivative, (0., .001), (bend, 0.), method="DOP853",
                             max_step=.001/12, rtol=1e-11, atol=1e-15)
        require(solution.success, "Unresolved reference contact")
        bend, impulse = solution.y[:, -1]
        impulses.append(impulse)
        end = start+.001
    return impulses


def _attenuation(modes, trace, frame, rate):
    def power(index, extra):
        amplitudes = {}
        for m in modes:
            if m.harmonic in (1, 8, 12, 16):
                require(index+480 < .95*m.frames, "Probe in taper")
                native = .5*m.velocity_coefficient*exp(-m.gamma*(index+480)/RATE)
                gain = trace.gain(index, m.harmonic, rate/144) if extra else 1.
                amplitudes[m.harmonic] = (native*gain)**2
        return np.array([sum(amplitudes[n] for n in (8, 12, 16)), amplitudes[1]])

    def ratio(extra):
        return power(frame+60, extra)/power(frame-1, extra)

    return 10*np.log10(ratio(False)/ratio(True))


def _reference(mass, frequencies, kind, mute):
    k = pi*np.arange(1, 5)
    omega = 2*pi*np.asarray(frequencies)
    x = np.zeros(8)
    x[4] = sqrt(.0002/mass)
    if kind == "hammer":
        x[4:] += .00006*np.sin(k*.4)/mass
    if kind == "pull":
        x[:4] = .00015*_triangle(.4, 64)[:4]
    shape = np.sin(k*mute)
    matrix = np.block([[np.zeros((4, 4)), np.eye(4)],
                       [-np.diag(omega**2), -.08*np.outer(shape, shape)/mass]])

    def energy(state):
        return mass/2*(sum(state[4:]**2)+sum((state[:4]*omega)**2))

    return np.array([energy(x), energy(expm(matrix*480/RATE)@x)])
