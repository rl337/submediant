"""Observe reciprocal mechanical systems using independent controls and physical units."""
from dataclasses import replace

import numpy as np

from submediant.component_model import RATE
from submediant.luthier_bridge import (
    BridgeAssembler, BridgeSolver, BridgeString, MechanicalSystem, Soundboard,
)
from submediant.luthier_panel import FiniteWidthBridge
from submediant.luthier_sparse_bridge import MomentBridge


OBSERVATIONS = {
    'support_transfer': ('mass_error_kg', 'control_error', 'control_phase_deg',
                         'error_ratio', 'phase_ratio', 'phase_rms_deg'),
    'panel_response': ('stable_peak', 'quadrature_change', 'peak_error_hz', 'mass_only_peak_hz',
                       'peak_hz', 'error_ratio', 'center_error', 'relative_error'),
    'coupled_modes': ('midpoint_error_hz', 'pole_error_hz', 'reciprocity_error', 'cross_mobility'),
    'string_feedback': ('cross_mobility', 'detached_mobility', 'driver_change', 'reversal_error',
                        'reciprocity_error'),
    'preview_overlap': ('control_jump', 'jump', 'trace_error_ratio', 'band_error_ratio', 'band_error'),
}


def _grid(spec):
    low, high, step = spec
    return np.arange(low, high + step / 2, step)


def _strings(frequencies, positions, **options):
    return tuple(BridgeString(f, x, **options) for f, x in zip(frequencies, positions, strict=True))


def _error(actual, reference):
    return float(np.linalg.norm(actual - reference)) / float(np.linalg.norm(reference))


def _integrated(assembler, board, strings, order):
    """Average line-rib coefficients before solving, independently of finite-width formulas."""
    nodes, weights = np.polynomial.legendre.leggauss(order)
    radius = board.rib_width_m / (2 * board.width_m)
    samples = [assembler.assemble(replace(board, rib_station=float(board.rib_station + radius*x)),
                                  strings) for x in nodes]

    def mean(field):
        matrix = np.average([getattr(s, field) for s in samples], weights=weights, axis=0)
        return (matrix + matrix.T) / 2

    return replace(samples[0], mass=mean('mass'), stiffness=mean('stiffness'))


class MechanicalActions:
    def __init__(self, assembler: BridgeAssembler, sparse: MomentBridge,
                 panel: FiniteWidthBridge, solver: BridgeSolver):
        self.assembler, self.sparse, self.panel, self.solver = assembler, sparse, panel, solver

    def support_transfer(self, *, positions: list, string_hz: list, angle_rad: float,
                         dense_pins: int, reduced_pins: int, grid_hz: list, phase_floor: float):
        strings = _strings(string_hz, positions, angle_rad=angle_rad)
        board = Soundboard(pins=reduced_pins)

        def response(model, layout):
            system = model.assemble(layout, strings)
            y = np.stack([system.mobility(float(f)) for f in _grid(grid_hz)])
            return y[:, 4:, 0] + 1j*y[:, 4:, 3]

        ref = response(self.assembler, replace(board, pins=dense_pins))
        mask = abs(ref) >= phase_floor * abs(ref).max()

        def phase(values):
            if not np.all(abs(values[mask]) > 0):
                raise ValueError('Unresolved phase')
            angles = np.angle(values[mask] * ref[mask].conj(), deg=True)
            return float(np.sqrt(np.average(angles**2, weights=abs(ref[mask])**2)))

        control = response(self.assembler, board)
        candidate = response(self.sparse, board)
        mass = sum(self.sparse.pin_masses(board))
        return dict(mass_error_kg=abs(mass - board.bridge_kg), control_error=_error(control, ref),
                    control_phase_deg=phase(control), error_ratio=_error(candidate, ref)/_error(control, ref),
                    phase_ratio=phase(candidate)/phase(control), phase_rms_deg=phase(candidate))

    def panel_response(self, *, station: float, width_m: float, height_m: float,
                       grid_hz: list, point: list, string_hz: list, positions: list, orders: list):
        board = Soundboard(rib_station=station, rib_width_m=width_m, rib_height_m=height_m)
        strings = _strings(string_hz, positions)
        grid = _grid(grid_hz)
        x, y = point

        def response(system):
            port = np.zeros((len(system.mass), 1))
            modes = ((1, 1), (2, 1), (1, 2), (3, 1), (2, 2), (1, 3))
            port[:6, 0] = [np.sin(np.pi*m*x)*np.sin(np.pi*n*y) for m, n in modes]
            probe = replace(system, ports=port)
            return np.array([probe.mobility(float(f))[0, 0] for f in grid])

        def peak(values):
            return float(grid[np.argmax(abs(values))])

        coarse, fine = [response(_integrated(self.assembler, board, strings, n)) for n in orders]
        center = response(self.assembler.assemble(board, strings))
        model = self.panel.assemble(board, strings)
        actual = response(model)
        bare = self.assembler.assemble(replace(board, rib_height_m=0.), strings)
        mass_only = response(replace(model, stiffness=bare.stiffness))
        error, baseline = _error(actual, fine), _error(center, fine)
        return dict(stable_peak=peak(coarse) == peak(fine), quadrature_change=_error(coarse, fine),
                    peak_error_hz=abs(peak(actual)-peak(fine)), mass_only_peak_hz=peak(mass_only),
                    peak_hz=peak(actual), relative_error=error, center_error=baseline,
                    error_ratio=error/baseline if baseline else float(error != 0))

    def coupled_modes(self, *, masses_kg: list, natural_hz: list, loss_per_s: list,
                      spring_n_m: float, probe_hz: list):
        n = len(masses_kg)
        mass = np.diag(masses_kg)
        links = np.column_stack((np.eye(2), -np.ones((2, n-2))))
        stiffness = mass @ np.diag(np.square(np.asarray(natural_hz)*2*np.pi))
        stiffness += spring_n_m * links.T @ links
        damping = mass @ np.diag(loss_per_s)
        system = MechanicalSystem(mass, stiffness, damping, np.eye(n)[:, :2])
        flow = np.block([[np.zeros((n, n)), np.eye(n)],
                         [-np.linalg.solve(mass, stiffness), -np.linalg.solve(mass, damping)]])
        poles = np.sort(np.linalg.eigvals(flow).imag)
        eye = np.eye(2*n)
        midpoint = np.linalg.solve(eye-flow/(2*RATE), eye+flow/(2*RATE))
        step = self.solver.compile(system)

        def shift(transition):
            sampled = np.sort(np.angle(np.linalg.eigvals(transition))) * RATE
            return np.max(abs(sampled-poles)) / (2*np.pi)

        def response(f):
            z = np.exp(2j*np.pi*f/RATE)
            return system.ports.T @ np.linalg.solve(z*eye-step.transition, step.drive)[n:]

        y = np.stack([response(f) for f in probe_hz])
        return dict(midpoint_error_hz=shift(midpoint), pole_error_hz=shift(step.transition),
                    reciprocity_error=max(abs(y[:, 0, 1]-y[:, 1, 0])), cross_mobility=max(abs(y[:, 1, 0])))

    def string_feedback(self, *, string_hz: list, positions: list, added_loss_per_s: float,
                        spring_n_m: float, grid_hz: list):
        driver, receiver = _strings(string_hz, positions, spring_n_m=spring_n_m)

        def response(**change):
            system = self.assembler.assemble(Soundboard(), (driver, replace(receiver, **change)))
            return np.stack([system.mobility(float(f))[::2, ::2] for f in _grid(grid_hz)])

        y = response()
        cross = max(abs(y[:, 1, 0]))
        reverse = response(angle_rad=np.pi)
        errors = abs(reverse - y*np.array([[1, -1], [-1, 1]]))
        damped = response(loss_per_s=receiver.loss_per_s+added_loss_per_s)
        return dict(cross_mobility=cross, detached_mobility=max(abs(response(spring_n_m=0.)[:, 1, 0])),
                    driver_change=max(abs(damped[:, 0, 0]-y[:, 0, 0]))/max(abs(y[:, 0, 0])),
                    reversal_error=float(np.max(errors/np.max(abs(y), axis=0))),
                    reciprocity_error=max(abs(y[:, 1, 0]-y[:, 0, 1]))/cross)

    def preview_overlap(self, *, string_hz: list, positions: list, first_string: int,
                        delay_frames: int, retained: int, second_force_n: float, frames: int,
                        band_hz: float):
        system = self.assembler.assemble(Soundboard(), _strings(string_hz, positions))
        second = 1-first_string

        def reduced(basis):
            current = self.solver.project(system, basis)
            if not len(current.mass) == retained < len(system.mass):
                raise AssertionError("Preview did not use the requested reduced dimension")
            return current

        def play(initial=None, final=None):
            current = system if initial is None else reduced(initial)
            step = self.solver.compile(current)
            state = np.zeros(len(step.transition))
            silence = np.zeros(4)
            state = step.advance(state, np.eye(4)[2*first_string])
            for _ in range(delay_frames-1):
                state = step.advance(state, silence)
            jump = 0.
            if initial is not None:
                full = initial @ state.reshape(2, -1).T
                mapped = final.T @ system.mass @ full
                delta = full[:, 1] - final @ mapped[:, 1]
                jump = float(np.sqrt(delta @ system.mass @ delta))
                state = mapped.T.ravel()
                current = reduced(final)
                step = self.solver.compile(current)
            force = second_force_n * np.eye(4)[2*second]
            trace = np.empty(frames)
            for index in range(frames):
                state = step.advance(state, force if index == 0 else silence)
                trace[index] = state[len(current.mass):] @ current.ports[:, 2*first_string]
            return trace, jump

        target, _ = play()
        local = [self.solver.basis(system, [hz], retained) for hz in string_hz]
        control, before = play(local[first_string], local[second])
        shared = self.solver.basis(system, string_hz, retained)
        candidate, after = play(shared, shared)
        mask = abs(np.fft.rfftfreq(frames, 1/RATE)-string_hz[second]) <= band_hz

        def band(trace):
            return np.fft.rfft(trace*np.hanning(frames))[mask]

        band_error = _error(band(candidate), band(target))
        return dict(control_jump=before, jump=after, band_error=band_error,
                    trace_error_ratio=_error(candidate, target)/_error(control, target),
                    band_error_ratio=band_error/_error(band(control), band(target)))
