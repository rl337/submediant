"""Observe named guitar courses before electrical filtering or note release."""
from dataclasses import replace
from functools import cached_property

import numpy as np
from numpy.polynomial.legendre import leggauss

from submediant.component_model import integer, require
from submediant.guitar_candidate import GuitarCandidateFactory, GuitarPhysicsCompiler, GuitarPhysicsModel
from submediant.guitar_scale import BridgeLoad
from submediant.luthier_strings import GuitarBridge, InstrumentCondition, SaddlePickup
from submediant.luthier_bridge import BridgeAssembler, BridgeSolver, PartialPort
from submediant.performance_model import Note
from submediant.physical_modeler import ModelingRequest

from .catalog import ROOT


OBSERVATIONS = {
    "partial_transfer": ("error", "reciprocity", "reversal", "mute_fraction", "weak_error",
                         "rise", "decay", "improved", "overlay_peak"),
    "saddle_hardware": ("mint_parity", "gain_error", "improved", "same_decay", "shorter"),
    "course_mesh": ("uncertainty", "pitch_ratio", "pitch_error", "anchor_error", "loss_error", "gain_error"),
    "damper_power": ("reference_hz_error", "uncertainty", "loss_ratio", "loss_error", "same_pitch", "silent_match", "minimum_loss"),
    "stationary_pick": ("uncertainty", "error_ratio", "signed_error", "same_modes", "open_match", "node"),
    "course_partial": ("frequency_millihz", "pickup_magnitude"),
    "pluck_anchor": ("same_modes", "same_tuning_and_decay", "fractional_magnitude",
                     "fixed_magnitude"),
    "bridge_decay": ("zero_shape_matches", "same_tuning", "minimum_extra_per_s",
                     "fundamental_extra_milli_per_s", "second_extra_milli_per_s", "third_extra_milli_per_s",
                     "shorter_fundamental"),
}


class GuitarActions:
    """Use the same six-course request for isolated geometry and load comparisons."""

    def __init__(self, compiler: GuitarPhysicsCompiler, factory: GuitarCandidateFactory,
                 pickup: SaddlePickup, assembler: BridgeAssembler, solver: BridgeSolver,
                 overlay: GuitarBridge):
        self.assembler, self.solver, self.overlay = assembler, solver, overlay
        self.pickup = pickup
        self.factory = factory
        self.compiler = compiler

    @cached_property
    def model(self):
        path = ROOT / "examples/instruments/modeler-stiff-guitar.json"
        return ModelingRequest.parse(path.read_text(encoding="utf-8")).hypothesis

    def _modes(self, model, course, fret):
        integer(course, 1, 6, "physical course")
        pitch = model.tuning[course - 1] + fret
        return self.compiler.string_modes(model, pitch, f"string-{course}")

    def course_partial(self, *, course: int, fret: int, harmonic: int) -> dict:
        modes = self._modes(replace(self.model, bridge_load=None), course, fret)
        integer(harmonic, 1, len(modes), "harmonic")
        mode = modes[harmonic - 1]
        return {"frequency_millihz": round(mode.frequency_hz * 1000),
                "pickup_magnitude": abs(mode.velocity_coefficient)}

    def pluck_anchor(self, *, course: int, fret: int, fraction: float, harmonic: int) -> dict:
        free = replace(self.model, bridge_load=None, pluck_fraction=fraction, pluck_anchor=None)
        a = self._modes(free, course, fret)
        b = self._modes(replace(free, pluck_anchor="saddle"), course, fret)
        integer(harmonic, 1, len(a), "harmonic")
        return {
            "same_modes": a == b,
            "same_tuning_and_decay": all((x.frequency_hz, x.gamma) == (y.frequency_hz, y.gamma)
                                         for x, y in zip(a, b, strict=True)),
            "fractional_magnitude": abs(a[harmonic - 1].velocity_coefficient),
            "fixed_magnitude": abs(b[harmonic - 1].velocity_coefficient),
        }

    def bridge_decay(self, *, course: int, fret: int) -> dict:
        muted = BridgeLoad(tuple(replace(mode, shape=(0.,) * 6)
                                 for mode in self.model.bridge_load.modes))
        baseline, silent, loaded = (
            self._modes(replace(self.model, bridge_load=load), course, fret)
            for load in (None, muted, self.model.bridge_load)
        )
        extra = [b.gamma - a.gamma for a, b in zip(baseline, loaded, strict=True)]
        return {
            "zero_shape_matches": baseline == silent,
            "same_tuning": all(a.frequency_hz == b.frequency_hz
                               for a, b in zip(baseline, loaded, strict=True)),
            "minimum_extra_per_s": min(extra),
            "fundamental_extra_milli_per_s": round(1000 * extra[0]),
            "second_extra_milli_per_s": round(1000 * extra[1]),
            "third_extra_milli_per_s": round(1000 * extra[2]),
            "shorter_fundamental": loaded[0].frames < baseline[0].frames,
        }

    def course_mesh(self, *, course: int, fret: int):
        model = replace(self.model, bridge_load=None)
        pitch = model.tuning[course-1]
        note = Note("probe", 0, 480, pitch+fret, .4, f"string-{course}")

        def bank_modes(profile):
            bank = self.factory.create(profile)
            state = bank.block_state((note,), 4096)
            try:
                modes = state["entries"][0][1][:6]
                require([m.harmonic for m in modes] == list(range(1, 7)), "Missing pickup mode")
                return modes
            finally:
                bank.release_block_state(state)

        # Discrete second difference on the open string and on the stopped length.
        n = np.arange(1, 7)
        ratio = 2**(fret/12)
        density = [6.8, 4.35, 2.75, 1.04, .69, .41][course-1]/1000
        radius = [.48, .44, .40, .406, .33, .254][course-1]/2000
        rigidity = 200e9*np.pi*radius**4/4

        def mesh(cells):
            eigen = (2*cells/.648*np.sin(n*np.pi/(2*cells)))**2
            open_hz = 440*2**((pitch-69)/12)
            tension = density*(2*np.pi*open_hz)**2/eigen[0] - rigidity*eigen[0]
            eigen *= ratio**2
            bend = rigidity*eigen**2
            total = bend+tension*eigen
            omega = np.sqrt(total/density)
            loss = np.log(1000)*(1+.008*(n*n-1))/2.5 + .001*omega*bend/total
            return omega, loss

        coarse, _ = mesh(65536)
        omega, loss = mesh(131072)
        nodes, weights = leggauss(32)
        pickup = np.sin(np.pi*np.outer(n, ratio*(.18+.025*nodes/2))) @ (weights/2)
        triangle = 2*np.sin(n*np.pi*.2)/((np.pi*n)**2*.2*.8)
        gain = -.025*triangle*pickup*(omega+loss**2/omega)/omega[0]

        def cents(modes):
            return 1200*np.log2(2*np.pi*np.array([m.frequency_hz for m in modes])/omega)

        baseline = cents(bank_modes(GuitarPhysicsModel()))
        modes = bank_modes(model)
        current = cents(modes)
        return dict(uncertainty=np.max(abs(1200*np.log2(coarse/omega))),
                    pitch_ratio=np.linalg.norm(current)/np.linalg.norm(baseline),
                    pitch_error=np.max(abs(current)), anchor_error=abs(current[0]),
                    loss_error=np.max(abs(loss-[m.gamma for m in modes])),
                    gain_error=np.max(abs(gain-[m.velocity_coefficient for m in modes])))

    def damper_power(self, *, course: int, fret: int):
        muted = BridgeLoad(tuple(replace(m, shape=(0.,)*6) for m in self.model.bridge_load.modes))
        base, silent, loaded = [self._modes(replace(self.model, bridge_load=load), course, fret)
                                for load in (None, muted, self.model.bridge_load)]
        for modes in (base, silent, loaded):
            require([m.harmonic for m in modes[:8]] == list(range(1, 9)), "Missing loaded partial")
        # The target takes dimensions from the frozen protocol and never reads
        # compiler frequencies or the product's tension and rigidity helpers.
        density = [6.8, 4.35, 2.75, 1.04, .69, .41][course-1]/1000
        radius = [.48, .44, .40, .406, .33, .254][course-1]/2000
        rigidity = 200e9*np.pi*radius**4/4
        opening = 440*2**(([40, 45, 50, 55, 59, 64][course-1]-69)/12)
        tension = density*(2*.648*opening)**2 - rigidity*(np.pi/.648)**2
        length = .648*2**(-fret/12)
        k = np.pi*np.arange(1, 9)/length
        shear = k*(tension+rigidity*k**2)
        omega = np.sqrt(k*shear/density)
        hz_error = np.max(abs(omega/(2*np.pi)-np.array([[m.frequency_hz for m in modes[:8]]
                                                        for modes in (base, silent, loaded)])))

        def work(samples):
            phases = 2*np.pi*np.arange(samples)/samples
            power = np.zeros(len(k))
            for mode in self.model.bridge_load.modes:
                pole = 2*np.pi*mode.hz
                drag = mode.mass_kg*pole/mode.q
                for i, w in enumerate(omega):
                    elastic = mode.mass_kg*(pole**2-w**2)
                    a, b = np.linalg.solve([[elastic, drag*w], [-drag*w, elastic]],
                                           [shear[i]*mode.shape[course-1], 0.])
                    velocity = w*(-a*np.sin(phases)+b*np.cos(phases))
                    power[i] += drag*np.mean(velocity**2)
            return power/(.5*density*length*omega**2)

        target = work(128)
        added = np.array([b.gamma-a.gamma for a, b in zip(base[:8], loaded[:8])])
        return dict(reference_hz_error=hz_error, uncertainty=np.max(abs(work(256)-target)),
                    loss_error=np.max(abs(added-target)),
                    loss_ratio=np.linalg.norm(added-target)/np.linalg.norm(target), silent_match=base==silent,
                    minimum_loss=np.min(added), same_pitch=all(a.frequency_hz == b.frequency_hz
                                                            for a, b in zip(base, loaded, strict=True)))

    def stationary_pick(self, *, course: int, fret: int):
        profile = replace(self.model, bridge_load=None, pluck_fraction=.1, pluck_anchor=None)
        old = self._modes(profile, course, fret)
        new = self._modes(replace(profile, pluck_anchor="saddle"), course, fret)
        n = np.arange(1, 9)
        scale = 2**(fret/12)

        def triangle(order):
            nodes, weights = leggauss(order)
            t = (nodes+1)/2
            k = np.pi*n[:, None]
            corner = .1*scale
            left = corner*t*np.sin(k*corner*t)
            right = (1-corner)*(1-t)*np.sin(k*(corner+(1-corner)*t))
            return (left+right) @ weights

        def displacement(modes):
            require([m.harmonic for m in modes[:8]] == list(n), "Missing signed coefficient")
            omega = 2*np.pi*np.array([m.frequency_hz for m in modes[:8]])
            gamma = np.array([m.gamma for m in modes[:8]])
            aperture = np.sin(np.pi*n*scale*.18)*np.sinc(n*scale*.025/2)
            gain = -.025*aperture*(omega+gamma**2/omega)/omega[0]
            require(np.min(abs(gain)) > 1e-5, "Unresolved pickup inversion")
            return [m.velocity_coefficient for m in modes[:8]]/gain

        target = triangle(64)
        before, actual = displacement(old), displacement(new)
        errors = abs(actual-target)
        return dict(uncertainty=np.max(abs(triangle(32)-target)), signed_error=np.max(errors),
                    error_ratio=np.sum(errors)/np.sum(abs(before-target)) if fret else 0.,
                    open_match=old == new, node=abs(actual[4]),
                    same_modes=all((a.frequency_hz, a.gamma) == (b.frequency_hz, b.gamma)
                                   for a, b in zip(old, new, strict=True)))

    def saddle_hardware(self, *, course: int, fret: int):
        model = GuitarPhysicsModel()
        note = Note("probe", 0, 100, model.tuning[course-1]+fret, .5, f"string-{course}")
        base = self.compiler.modes(model, note.pitch)
        mint, aged = [self.pickup.modes(model, note, InstrumentCondition(seed=17, loss=wear))
                      for wear in (0., .5)]
        n = np.array([m.harmonic for m in base])
        nodes, weights = leggauss(24)
        x = 2**(fret/12)*(.18+.025*nodes/2)
        pickup = np.sin(np.pi*np.outer(n, x)) @ (weights/2)
        triangle = 2*np.sin(n*np.pi*.2)/((np.pi*n)**2*.2*.8)
        omega = 2*np.pi*np.array([m.frequency_hz for m in base])
        loss = np.array([m.gamma for m in base])
        target = -.025*triangle*pickup*(omega+loss**2/omega)/omega[0]

        def rms(modes):
            require(len(modes) == len(target), "Missing hardware modes")
            return np.sqrt(np.mean((target-[m.velocity_coefficient for m in modes])**2))

        return dict(mint_parity=mint == base, gain_error=rms(mint), improved=bool(rms(mint) < rms(base)),
                    same_decay=mint[0].gamma == base[0].gamma,
                    shorter=aged[0].gamma > mint[0].gamma > 0.)

    def partial_transfer(self, *, ports: list, body_index: int, mute_per_s: float,
                         weak_scale: float, grid_hz: list, decay_frames: int):
        (driver, _), (receiver, _) = ports
        base = GuitarPhysicsModel(scale=self.model.scale)
        body = self.model.bridge_load.modes[body_index]
        grid = np.arange(*grid_hz)
        s = 2j*np.pi*grid[:, None]

        def error(y, target):
            peak = np.max(abs(target), axis=0)
            return np.max(np.max(abs(y-target), axis=0)/np.where(peak > 0, peak, peak.max()))

        curves, errors, reciprocity, rises, decay, peaks = [], [], [], [], [], []
        improved = 0
        for reverse, mute, weak in ((False, 0., False), (True, 0., False),
                                    (False, mute_per_s, False), (False, 0., True)):
            shape = list(body.shape)
            if reverse:
                shape[receiver-1] *= -1
            if weak:
                shape[driver-1] *= weak_scale
                shape[receiver-1] = 0.
            support = replace(body, shape=tuple(shape))
            loaded = replace(base, bridge_load=BridgeLoad((support,)))
            parts, rates, coupling, entries = [], [], [], []
            for course, harmonic in ports:
                wire = base.scale.courses[course-1]
                free = self._modes(base, course, 0)[harmonic-1]
                modes = self._modes(loaded, course, 0)
                extra = mute if course == receiver else 0.
                parts.append(PartialPort(free.frequency_hz, wire.linear_density_kg_m*wire.length_m/2,
                                         free.gamma+extra, wire.length_m, harmonic, shape[course-1]))
                rates.append(modes[harmonic-1].gamma+extra)
                k = np.pi*harmonic/wire.length_m
                pitch = base.tuning[course-1]
                tension = wire.tension_n(440*2**((pitch-69)/12))
                coupling.append(shape[course-1]*(tension+wire.rigidity_nm2*k*k)*k)
                note = Note(f'n{course}', 0, 512, pitch, .4 if course==driver else 0., f'string-{course}')
                entries.append((note, modes, 1024))
            if not mute and not weak:
                peaks.append(np.max(abs(self.overlay.response(loaded, entries, 1024)[receiver-1])))

            # Eliminate the support analytically, retaining the two string displacements.
            omega = 2*np.pi*np.array([p.hz for p in parts])
            mass = np.array([p.mass_kg for p in parts])
            gamma = np.array([p.gamma_per_s for p in parts])
            compliance = 1/(mass*(s*s+2*gamma*s+omega**2))
            driven = compliance*coupling
            pole = 2*np.pi*body.hz
            stiffness = body.mass_kg*(s*s+pole/body.q*s+pole**2)
            denominator = stiffness[:, 0]-driven@coupling
            target = s[:, :, None]*(compliance[:, :, None]*np.eye(2)
                                     + driven[:, :, None]*driven[:, None, :]/denominator[:, None, None])
            isolated = s/(mass*(s*s+2*s*rates+omega**2))
            baseline = isolated[:, :, None]*np.eye(2)
            system = self.assembler.partials(tuple(parts), support)
            response = np.array([system.mobility(float(f)) for f in grid])
            curves.append(response)
            errors.append(error(response, target))
            reciprocity.append(np.max(abs(response-response.transpose(0, 2, 1)))/np.max(abs(target)))
            if weak:
                resistance = (1/system.mobility(parts[0].hz)[0, 0]).real
                added = resistance/(2*mass[0])-gamma[0]
                require(rates[0] > gamma[0], "Missing weak load")
                weak_error = abs(added/(rates[0]-gamma[0])-1)
            else:
                improved += errors[-1] < error(baseline, target)
            step = self.solver.compile(system)
            state = step.drive[:, 0].copy()
            energy = [system.energy(state)]
            for _ in range(decay_frames):
                state = step.transition@state
                energy.append(system.energy(state))
            require(energy[0] > 0 and np.isfinite(energy).all(), "Invalid decay")
            rises.append(np.max(np.diff(energy))/energy[0])
            decay.append(energy[-1]/energy[0])

        normal, reversed_ports, muted, _ = curves
        change = np.max(abs(muted[:, 0, 0]-normal[:, 0, 0]))/np.max(abs(normal[:, 0, 0]))
        return dict(error=np.max(errors), reciprocity=np.max(reciprocity), improved=improved,
                    reversal=error(reversed_ports, normal*[[1, -1], [-1, 1]]),
                    mute_fraction=change, weak_error=weak_error, rise=max(0., max(rises)),
                    decay=max(decay), overlay_peak=','.join(str(round(x*1e14)) for x in peaks))
