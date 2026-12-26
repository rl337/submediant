"""Cross-check synthetic physical observations against independent numerical controls."""
from dataclasses import replace
from hashlib import sha256
from math import exp, log, pi, sin, sqrt, tau

import numpy as np
from scipy.integrate import quad
from scipy.linalg import expm

from submediant.component_model import RATE, require
from submediant.guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from submediant.luthier_bridge import MechanicalSystem
from submediant.luthier_strings import InstrumentCondition, SaddlePickup
from submediant.performance_model import Note
from submediant.physical_modeler import ModelingRequest
from submediant.piano_hammer import PianoHammer
from submediant.string_response import Aperture, MidpointBridge, TransverseString

from .catalog import ROOT


OBSERVATIONS = {
    "observe_launch": ("axis_error", "energy_error", "pickup_error", "motion_error",
                       "absolute_change", "identical", "flight_error", "delay_frames",
                       "active", "null", "revival"),
    "observe_mode": ("point_error", "force_error", "speed_error"),
    "bridge_band": ("reciprocity", "passivity", "loss_ppm", "detune_ppm", "isolated",
                    "one_ppm", "two_ppm", "peak_cdb"),
    "retune_pair": ("lowest_ppm", "nearest_ppm"),
    "step_bridge": ("balance_j", "unforced_j", "dissipated_j", "work_nj", "identical",
                    "mapped", "physical_ppm", "corrected_ppm"),
    "stop_string": ("change_ppm", "hardware_error"),
    "sample_hammer": ("released", "native_error", "converged", "force_ppm", "impulse_ppm", "tail_ppm", "impulse_nns"),
    "condition_courses": ("bypass", "stable", "distinct", "shorter", "times_us"),
}


def _peak(values):
    require(np.isfinite(values).all(), "Invalid trace")
    return float(np.max(np.abs(values)))


def _aperture(sensor, harmonic):
    a, b = sensor.center, sensor.width/2
    integral, error = quad(lambda x: sin(harmonic*pi*x), a-b, a+b)
    require(error/sensor.width < 1e-11, "Unresolved spatial integral")
    return integral/sensor.width


class CourseCondition(InstrumentCondition):
    """Supply the original per-course random draws to the current wear model."""
    def variation(self, component, domain):
        if domain != "loss":
            return super().variation(component, domain)
        key = f"luthier2-loss-v1/{self.seed}/{int(component.removeprefix('string-'))}"
        return int.from_bytes(sha256(key.encode()).digest()[:4], "big")/2**32


class ResponseActions:
    def __init__(self, string: TransverseString, bridge: MidpointBridge,
                 guitar: GuitarPhysicsCompiler, hardware: SaddlePickup, hammer: PianoHammer):
        self.string, self.bridge = string, bridge
        self.guitar, self.hardware, self.hammer = guitar, hardware, hammer

    def observe_launch(self, *, angle_deg: float, decay: float, sample_frames: list):
        scale = ROOT/"examples/instruments/modeler-stiff-guitar.json"
        course = ModelingRequest.parse(scale.read_text(encoding="utf8")).hypothesis.scale.courses[1]
        mass = course.linear_density_kg_m*course.length_m/2
        launch = .0001
        speed = sqrt(2*launch/mass)
        angle = np.deg2rad(angle_deg)
        initial = speed*np.array([np.cos(angle), np.sin(angle)])
        hz = np.array([110., 112.])
        omega = tau*hz[:, None]
        frames = sample_frames[-1]+1
        trace = self.string.launch(hz, initial, decay, mass, frames)

        # Propagate (omega*x,v) at the checkpoints, independently of the analytic waveform.
        states = []
        for w, v in zip(tau*hz, initial, strict=True):
            flow = np.array([[0., w], [-w-decay**2/w, -2*decay]])
            states.append([expm(flow*(f/RATE)) @ [0., v] for f in sample_frames])
        scaled, expected = np.transpose(states, (2, 0, 1))
        energy = mass/2*np.sum(expected**2+(1+(decay/omega)**2)*scaled**2, axis=0)
        x, v, e = trace.displacement_m, trace.velocity_m_s, trace.energy_j
        axis_error = max(_peak(omega*x[:, sample_frames]-scaled), _peak(v[:, sample_frames]-expected))
        balance = _peak(e/launch-1) if not decay else np.max(np.diff(e))/launch
        energy_error = np.max([balance, _peak(e[sample_frames]-energy)/launch,
                               abs(e[-1]/launch-exp(-decay))])
        sensors = (Aperture(.125, .0625), Aperture(.375, .125))
        reference = np.array([_aperture(a, 1) for a in sensors])[:, None]*expected.sum(axis=0)/sqrt(2)
        diagonal = v.sum(axis=0)/sqrt(2)

        def read(distance, translation=0., mount=0.):
            pickup = np.array([self.string.pickup(diagonal, a, 1, translation, mount) for a in sensors])
            return pickup, self.string.propagate(diagonal, distance, 343.)

        near, mic = read(1.)
        far, distant = read(2.)
        shake = .01*np.sin(tau*17*np.arange(frames)/RATE)
        moved, _ = read(1., shake, shake)
        absolute, _ = read(1., shake)
        flight = max(_peak(mic-np.pad(diagonal, (70, 0))),
                     _peak(distant-np.pad(mic/2, (70, 0))))
        return dict(axis_error=axis_error/speed, energy_error=energy_error,
                    pickup_error=_peak(near[:, sample_frames]-reference)/speed,
                    motion_error=_peak(moved-near)/speed, absolute_change=_peak(absolute-near),
                    identical=bool(np.array_equal(near, far)), flight_error=flight/speed,
                    delay_frames=len(distant)-len(mic), active=np.min(abs(v[:, RATE//4]))/speed,
                    null=_peak(near[:, RATE//4])/speed, revival=_peak(near[:, -1]-near[:, 0])/speed)

    def observe_mode(self, *, pitch: int, center: float, width: float):
        sensor = Aperture(center, width)
        phase = np.array([0., pi/4, pi/2])
        hz = 4*440*2**((pitch-69)/12)
        x, force, v = self.string.harmonic(sensor, 4, hz, phase)
        slope = sin(4*pi*1e-6)/1e-6
        return dict(point_error=_peak(x-sin(4*pi*center)*np.cos(phase)),
                    force_error=_peak(force-slope*np.cos(phase))/(4*pi),
                    speed_error=_peak(v/(tau*hz)+_aperture(sensor, 4)*np.sin(phase)))

    def stop_string(self, *, fret: int):
        model = GuitarPhysicsModel()
        note = Note("pluck", 0, 4800, 40+fret, .5, "string-1")
        baseline = self.guitar.modes(model, note.pitch)
        fixed = self.hardware.modes(model, note, InstrumentCondition())
        scale = 2**(fret/12)
        expected = self.guitar.modes(replace(model, pickup_fraction=model.pickup_fraction*scale,
                                              pickup_width=model.pickup_width*scale), note.pitch)
        dry, trial, target = [np.array([m.velocity_coefficient for m in modes])
                              for modes in (baseline, fixed, expected)]
        return dict(change_ppm=_ppm(_relative(trial, dry)), hardware_error=_peak(trial-target))

    def condition_courses(self, *, seed: int, amount: float):
        model = GuitarPhysicsModel()

        def modes(key, i, strength):
            note = Note("pluck", 0, 4800, model.tuning[i-1], .5, f"string-{i}")
            return self.hardware.modes(model, note, CourseCondition(seed=key, loss=strength))

        def times(key, order):
            return {i: log(1000)/modes(key, i, amount)[0].gamma for i in order}

        values = times(seed, range(1, 7))
        bypass = all(modes(seed, i, 0.) == self.guitar.modes(model, pitch)
                     for i, pitch in enumerate(model.tuning, 1))
        return dict(bypass=bypass,
                    stable=values == times(seed, range(6, 0, -1)),
                    distinct=values != times(seed+1, range(1, 7)),
                    shorter=all(0 < t < model.fundamental_t60_seconds for t in values.values()),
                    times_us=",".join(str(_ppm(t)) for t in values.values()))

    def sample_hammer(self, *, hz: float, velocity: float):
        hammer = self.hammer
        native = hammer.contact_force_newtons(hz, velocity, False)
        ref, released = hammer.sample_contact(hz, velocity, False, substeps=64)
        errors, impulses = [], []
        for factor in (1, 4, 8, 16, 32):
            force, stopped = hammer.sample_contact(hz, velocity, False, substeps=factor)
            require(stopped == released, "Changed hammer release")
            length = max(len(force), len(ref))
            errors.append(_relative(np.pad(force, (0, length-len(force))),
                                    np.pad(ref, (0, length-len(ref)))))
            impulses.append(abs(force.sum()/ref.sum()-1))
            if factor == 4:
                native_error = _peak(native-force)
        return dict(released=released, native_error=native_error, converged=bool(errors[-1] < errors[1]),
                    force_ppm=",".join(str(_ppm(e)) for e in errors),
                    impulse_ppm=",".join(str(_ppm(e)) for e in impulses),
                    tail_ppm=_ppm(native[-1]/native.max()), impulse_nns=round(float(native.sum())*1e9/RATE))

    def bridge_band(self, *, low: int, high: int):
        grid = _grid(low, high)
        full = _mobility(grid)
        drive, cross = full[:, 0, 0], full[:, 1, 0]
        peak = _peak(_mobility(_grid(190, 900))[:, 1, 0])
        isolated = _mobility(grid, spring=0.)
        return dict(reciprocity=_peak(cross-full[:, 0, 1]),
                    passivity=np.min(np.linalg.eigvalsh(full.real)),
                    loss_ppm=_ppm(_relative(_mobility(grid, loss=120.)[:, 0, 0], drive)),
                    detune_ppm=_ppm(_relative(_mobility(grid, receiver=250.)[:, 0, 0], drive)),
                    isolated=bool(not isolated[:, 1, 0].any() and
                                  np.array_equal(isolated[:, 0, 0],
                                                 _mobility(grid, loss=120., spring=0.)[:, 0, 0])),
                    one_ppm=_ppm(_relative(_mobility(grid, modes=1)[:, 1, 0], cross)),
                    two_ppm=_ppm(_relative(_mobility(grid, modes=2)[:, 1, 0], cross)),
                    peak_cdb=round(2000*np.log10(_peak(cross)/peak)))

    def retune_pair(self, *, center: int):
        def transfer(modes, nearest=False):
            return _mobility(_grid(center-20, center+20), source=center, receiver=center,
                             modes=modes, nearest=nearest)[:, 1, 0]

        full = transfer(3)
        return dict(lowest_ppm=_ppm(_relative(transfer(2), full)),
                    nearest_ppm=_ppm(_relative(transfer(2, True), full)))

    def step_bridge(self, *, center: int, lossless: bool, spring: float):
        system = _system(source=center, receiver=center, spring=spring, lossless=lossless)
        step = self.bridge.compile(system)
        n = len(system.mass)
        forces = np.zeros((RATE//10, 2))
        forces[0], forces[32] = (1., -.5), (.25, .75)

        def run(block):
            state = np.zeros(2*n)
            work = dissipated = stored = gain = worst = 0.
            for i in range(0, len(forces), block):
                for f in forces[i:i+block]:
                    end = step.advance(state, f)
                    v = (state[n:]+end[n:])/2
                    work += f@system.ports.T@v/RATE
                    dissipated += v@system.damping@v/RATE
                    energy = system.energy(end)
                    require(np.isfinite([work, dissipated, energy]).all(), "Nonfinite energy")
                    if not f.any():
                        gain = max(gain, energy-stored)
                    worst = max(worst, abs(energy+dissipated-work))
                    stored, state = energy, end
            return work, dissipated, stored, gain, worst

        summary = run(37)
        work, dissipated, _, gain, worst = summary
        result = dict(balance_j=worst, unforced_j=gain, dissipated_j=dissipated,
                      work_nj=round(work*1e9, 3), identical=summary == run(64))
        if not lossless:
            hz = _grid(center-20, center+20)
            z = np.exp(1j*tau*hz/RATE)[:, None, None]
            transition = z*np.eye(2*n)-step.transition
            response = np.linalg.solve(transition, np.broadcast_to(step.drive, (len(hz), 2*n, 2)))
            observed = (1+z)*(system.ports.T@response[:, n:])/2

            def continuous(frequencies):
                return np.array([system.mobility(float(f)) for f in frequencies])

            mapped = RATE/pi*np.tan(pi*hz/RATE)
            reference = continuous(hz)
            ratio = np.tan(pi*center/RATE)/(pi*center/RATE)
            result.update(mapped=_relative(observed, continuous(mapped)),
                          physical_ppm=_ppm(_relative(observed, reference)),
                          corrected_ppm=_ppm(_relative(continuous(mapped/ratio), reference)))
        return result


def _system(source=220., receiver=220., loss=6., spring=120., modes=3, nearest=False, lossless=False):
    body = np.array([225., 360., 800.])
    order = np.argsort(abs(body-source)) if nearest else np.arange(len(body))
    indices = np.r_[0, 1, 2+order[:modes]]
    mass = np.array([.003, .003, .04, .025, .02])[indices]
    hz = np.r_[source, receiver, body][indices]
    rates = np.array([6., loss, 45., 65., 90.])[indices]
    attachment = np.column_stack((np.eye(2), -np.ones((2, modes))))
    stiffness = np.diag(mass*(tau*hz)**2)+spring*attachment.T@attachment
    damping = np.zeros_like(stiffness) if lossless else np.diag(mass*rates)
    return MechanicalSystem(np.diag(mass), stiffness, damping, np.eye(len(mass), 2))


def _grid(low, high):
    return np.arange(low, high+.125, .25)


def _mobility(grid, **kwargs):
    system = _system(**kwargs)
    return np.array([system.mobility(float(f)) for f in grid])


def _ppm(value):
    return round(float(value)*1e6)


def _relative(trial, reference):
    require(trial.shape == reference.shape and np.isfinite(trial).all()
            and np.isfinite(reference).all() and np.linalg.norm(reference) > 0, "Invalid transfer")
    return np.linalg.norm(trial-reference)/np.linalg.norm(reference)
