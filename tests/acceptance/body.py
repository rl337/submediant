"""Observe panel modes, coupled resonances and struck-bar excitation."""
import numpy as np
from scipy.linalg import eigvalsh
from scipy.optimize import brentq

from submediant.component_model import RATE, require
from submediant.luthier_bridge import BridgeSolver, BridgeString, MechanicalSystem, Soundboard
from submediant.luthier_panel import FiniteWidthBridge, ModalAlignment
from submediant.struck_bar_response import contact_pulse
from submediant.xylophone_compiler import BEAM_ROOTS, EffectiveBarProfile
from submediant.xylophone_runtime import shape_weight


OBSERVATIONS = {
    'panel_sectors': ('mixed_fraction', 'rank_changes', 'modes', 'wrong', 'flips',
                      'mobility_change', 'span_rad'),
    'cavity_modes': ('rigid_error_hz', 'coupled_error_hz', 'solid_error_hz',
                     'refinement_hz', 'root_error_hz', 'ratio_error', 'min_gain_hz'),
    'loaded_response': ('peak_count', 'peak_error_hz', 'decay_error_per_s', 'relative_error'),
    'beam_nodes': ('node_weight', 'weakest_flank', 'locations', 'reflection_error',
                   'weight_error', 'improved_modes'),
    'pulse_spectrum': ('kernel_ms', 'mass_error', 'spectrum_error_db', 'upper_ratio_db'),
    'plate_release': ('step_gain', 'envelope_error', 'upper_fraction', 'initial_error'),
}


class BodyActions:
    def __init__(self, solver: BridgeSolver, panel: FiniteWidthBridge, alignment: ModalAlignment):
        self.alignment = alignment
        self.solver = solver
        self.panel = panel

    def panel_sectors(self, *, station: float, rib_height_m: float, widths_mm: list):
        # Reflection in the longitudinal midpoint reverses only (2,1) and (2,2).
        def mobility(shapes, hz):
            port = [np.sin(m*np.pi*.61)*np.sin(n*np.pi*.375)
                    for m, n in ((1, 1), (2, 1), (1, 2), (3, 1), (2, 2), (1, 3))]+[0.]
            s = 2j*np.pi*np.arange(20, 1801, 5)[:, None]
            return (s*(port @ shapes)**2/(s*s+25*s+(2*np.pi*hz)**2)).sum(axis=1)

        sectors = ([0, 2, 3, 5, 6], [1, 4])
        labels, mixing, changes = [], [], []
        last = None
        flips = wrong = 0
        start, stop = widths_mm
        for i, width in enumerate(np.arange(start, stop-1+.25, .25)):
            board = Soundboard(rib_station=station, rib_width_m=float(width)/1000,
                               rib_height_m=rib_height_m, bridge_kg=0.)
            full = self.panel.assemble(board, (BridgeString(110., .5, spring_n_m=0.),))
            panel = MechanicalSystem(full.mass[:7, :7], full.stiffness[:7, :7],
                                     full.damping[:7, :7], np.eye(7))
            k, m = panel.stiffness, panel.mass
            require(np.max(abs(k[np.ix_(*sectors)])) < 1e-10, "Broken reflection symmetry")
            values = np.concatenate([eigvalsh(k[np.ix_(q,q)], m[np.ix_(q,q)]) for q in sectors])
            roots = np.sqrt(values)/(2*np.pi)
            require(np.min(np.diff(np.sort(roots))) > 1e-6, "Unresolved sector crossing")
            if i == 0:
                identity = np.argsort(roots)
            if i % 4:
                continue
            shapes = self.solver.basis(panel, [1.], 7)
            hz = np.sqrt(np.diag(shapes.T @ k @ shapes))/(2*np.pi)
            original = mobility(shapes, hz)
            shares = np.sum(shapes[[1, 4]]**2, axis=0)/np.sum(shapes**2, axis=0)
            mixing.extend(np.minimum(shares, 1-shares))
            # Label by reflection sector and rank within that sector.
            parity = shares > .5
            labels.append(np.where(parity, np.cumsum(parity), -np.cumsum(~parity)))
            if last is not None:
                order, shapes = self.alignment.match(last, shapes, m)
                require(sorted(order) == list(range(7)), "Incomplete mode assignment")
                hz = hz[order]
                flips += np.count_nonzero(np.diag(last.T @ m @ shapes) <= 0)
            wrong += np.count_nonzero(abs(hz-roots[identity]) > 1e-6)
            changes.append(np.linalg.norm(mobility(shapes, hz)-original)/np.linalg.norm(original))
            last = shapes
        pair = last[:, :2]
        rotated = pair @ np.array([[.6, -.8], [.8, .6]])
        return dict(mixed_fraction=max(mixing), modes=np.size(labels), wrong=wrong, flips=flips,
                    mobility_change=np.max(changes), span_rad=self.alignment.span_angle(pair, rotated, m),
                    rank_changes=np.count_nonzero(np.asarray(labels) != labels[0]))

    def _poles(self, system):
        poles = RATE*np.log(np.linalg.eigvals(self.solver.compile(system).transition))
        positive = poles[poles.imag > 0]
        return positive[np.argsort(positive.imag)]

    def cavity_modes(self, *, opening_m2: float, neck_m: float, plate_hz: float,
                     plate_kg: float, swept_m2: float, rigid_hz: float, coupled_hz: list):
        def roots(length, step):
            # Pressure determinant in displacement coordinates, independent of assembly.
            bulk = 1.2*343**2/.013

            def determinant(hz):
                w2 = (2*np.pi*hz)**2
                plate = plate_kg*((2*np.pi*plate_hz)**2-w2)+bulk*swept_m2**2
                air = bulk*opening_m2**2-w2*1.2*opening_m2*length
                return plate*air-(bulk*swept_m2*opening_m2)**2

            grid = np.arange(0, 601, step)
            samples = determinant(grid)
            intervals = np.flatnonzero(samples[:-1]*samples[1:] < 0)
            require(len(intervals) == 2, "Unresolved cavity poles")
            return np.array([brentq(determinant, grid[i], grid[i+1]) for i in intervals])

        coarse, target = roots(neck_m, 1.), roots(neck_m, .125)
        fixed = roots(.05, .125)
        rigid, coupled, solid = self._cavity_poles(opening_m2, neck_m, plate_hz, plate_kg, swept_m2)
        delta = abs(coupled-target)
        result = dict(rigid_error_hz=abs(rigid-rigid_hz), coupled_error_hz=np.max(abs(coupled-coupled_hz)),
                      solid_error_hz=abs(solid-plate_hz), refinement_hz=np.max(abs(coarse-target)),
                      root_error_hz=np.max(delta))
        if neck_m == .1:
            short = self._cavity_poles(opening_m2, .05, plate_hz, plate_kg, swept_m2)[0]
            result.update(ratio_error=abs(rigid/short*np.sqrt(2)-1),
                          min_gain_hz=np.min(abs(fixed-target)-delta))
        return result

    def _cavity_poles(self, opening_m2, neck_m, plate_hz, plate_kg, swept_m2):
        board = Soundboard(opening_m2=opening_m2, neck_m=neck_m, rib_height_m=0., bridge_kg=0.)
        full = self.panel.assemble(board, (BridgeString(110., .5, spring_n_m=0.),))
        # Isolate pressure loading on the (1,1) panel mode and air plug.
        pressure = full.stiffness[np.ix_([0, 6], [0, 6])]
        _, bare = board.plate.modal(board.length_m, board.width_m, 1, 1)
        pressure[0, 0] -= bare
        # Rescale the sine mode's volume displacement to the equivalent plate area.
        scale = np.diag([swept_m2*np.pi**2/(4*board.length_m*board.width_m), 1.])
        mass = np.diag([plate_kg, full.mass[6, 6]])
        solid = np.diag([plate_kg*(2*np.pi*plate_hz)**2, 0.])
        loaded = solid + scale@pressure@scale

        def frequencies(stiffness, indices):
            m = mass[indices, indices]
            model = MechanicalSystem(m, stiffness[indices, indices], np.zeros_like(m), np.eye(len(m)))
            return self._poles(model).imag/(2*np.pi)

        rigid, = frequencies(loaded, slice(1, 2))
        bare, = frequencies(solid, slice(1))
        coupled = frequencies(loaded, slice(None))
        require(len(coupled) == 2, "Expected two coupled modes")
        return rigid, coupled, bare

    def loaded_response(self, *, masses_kg: list, natural_hz: list, loss_per_s: list,
                        coupling: float, grid_hz: list, peaks_hz: list, decay_per_s: list):
        masses = np.asarray(masses_kg)
        springs = masses*np.square(2*np.pi*np.asarray(natural_hz))
        link = coupling*np.sqrt(np.prod(springs))
        losses = masses*loss_per_s
        system = MechanicalSystem(np.diag(masses), np.diag(springs)-link*np.fliplr(np.eye(2)),
                                  np.diag(losses), np.eye(2))
        low, high, step = grid_hz
        grid = np.arange(low, high+step/2, step)
        response = np.array([system.mobility(float(f))[0, 0] for f in grid])
        level = abs(response)
        peaks = grid[1:-1][(level[1:-1] > level[:-2]) & (level[1:-1] > level[2:])]
        # Eliminate the receiver analytically to obtain the driving-point impedance.
        s = 2j*np.pi*grid
        driver, receiver = springs[:, None]+losses[:, None]*s+masses[:, None]*s*s
        reference = s/(driver-link**2/receiver)
        return dict(peak_count=len(peaks),
                    peak_error_hz=max(abs(peaks-peaks_hz)) if len(peaks) == len(peaks_hz) else high-low,
                    decay_error_per_s=max(abs(-self._poles(system).real-decay_per_s)),
                    relative_error=np.linalg.norm(response-reference)/np.linalg.norm(reference))

    def beam_nodes(self, *, nodes: list, offset: float):
        center, flank, reflection = [], [], []
        modes = zip(BEAM_ROOTS, EffectiveBarProfile().ratios, nodes, strict=True)
        errors, improved = [], 0
        for index, (beta, ratio, locations) in enumerate(modes):
            circular, hyperbolic = (np.sin, np.sinh) if index % 2 else (np.cos, np.cosh)
            native, rounded = [], []
            require(len(locations) == index+2, 'Incomplete beam nodes')
            for node in locations:
                for position in (node-offset, node, node+offset):
                    u = beta*(position-.5)
                    target = (.5*(circular(u)/circular(beta/2)
                                  + hyperbolic(u)/hyperbolic(beta/2)))**2
                    native.append(abs(shape_weight(beta, position)-target))
                    rounded.append(abs(np.cos(np.pi*position*round(ratio-1))**2-target))
            errors.extend(native)
            improved += int(np.max(native) < np.max(rounded))
            for x in locations:
                center.append(shape_weight(beta, x))
                for side in (x-offset, x+offset):
                    weight = shape_weight(beta, side)
                    flank.append(weight)
                    reflection.append(abs(weight-shape_weight(beta, 1-side)))
        return dict(node_weight=max(center), weakest_flank=min(flank), locations=len(center),
                    reflection_error=max(reflection), weight_error=float(np.max(errors)),
                    improved_modes=improved)

    def pulse_spectrum(self, *, tau_s: float, position: float, fundamental_hz: float):
        pulse = contact_pulse(tau_s)
        hz = fundamental_hz*np.square(np.asarray(BEAM_ROOTS)/BEAM_ROOTS[0])
        phase = np.exp(-2j*np.pi*hz/RATE)
        response = (phase[:, None]**np.arange(len(pulse)))@pulse
        # Infinite, normalized geometric pulse, independent of finite taper and truncation.
        ratio = np.exp(-1/(tau_s*RATE))
        reference = (1-ratio)/(1-ratio*phase)
        energy = abs(response)**2*[shape_weight(beta, position) for beta in BEAM_ROOTS]
        return dict(kernel_ms=1000*len(pulse)/RATE, mass_error=abs(sum(pulse)-1),
                    spectrum_error_db=max(abs(20*np.log10(abs(response/reference)))),
                    upper_ratio_db=10*np.log10(sum(energy[1:])/energy[0]))

    def plate_release(self, *, radians_per_s: list, loss_per_s: list, speed: float,
                      duration_ms: int, seeded_mode: int):
        n = len(radians_per_s)
        system = MechanicalSystem(np.eye(n), np.diag(np.square(radians_per_s)),
                                  np.diag(loss_per_s), np.eye(n))
        step = self.solver.compile(system)
        state = np.zeros(2*n)
        state[n+seeded_mode-1] = speed
        initial = system.energy(state)
        energies = [initial]
        upper = []
        for _ in range(duration_ms*RATE//1000):
            state = step.advance(state, np.zeros(n))
            energies.append(system.energy(state))
            upper.append(((state[n-1]*radians_per_s[-1])**2+state[-1]**2)/2)
        envelope = np.exp(-loss_per_s[seeded_mode-1]*duration_ms/1000)
        return dict(step_gain=max(np.diff(energies))/initial, envelope_error=abs(energies[-1]/initial-envelope),
                    upper_fraction=max(upper)/initial, initial_error=abs(initial-speed**2/2))
