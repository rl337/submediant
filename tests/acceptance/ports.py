"""Mechanical bridge comparisons and independent modal and delay observations."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from submediant.component_model import RATE, require
from submediant.luthier_bridge import BridgeSolver, BridgeAssembler, BridgeString, Soundboard
from submediant.luthier_sparse_bridge import MomentBridge
from submediant.modal_ports import BaffledPanelReceiver, DelayLattice, HeldMidpoint, PlateContact
from submediant.string_response import MidpointBridge


def contact_points(pitches):
    return tuple(BridgeString(hz, position, angle_rad=.24)
                 for hz, position in zip(pitches, (.07, .36, .91), strict=True))


def mobility(system, pitches):
    grid = range(int(np.ceil(.7*min(pitches))), int(1.1*max(pitches))+1)
    responses = np.array([system.mobility(hz) for hz in grid])
    return responses[:, 4:, 0] + 1j*responses[:, 4:, 3]


def forces():
    load = np.zeros((768, 6))
    load[:7, 0], load[:11, 3], load[:17, 4] = 1., -.7, .4
    return load


def simulate(system, step, block):
    n = len(system.mass)
    state = np.zeros(2*n)
    history = []
    applied = forces()
    for start in range(0, len(applied), block):
        for load in applied[start:start+block]:
            state = step.advance(state, load)
            history.append(state)
    return np.asarray(history)


def phases(velocity, pitches):
    cycles = np.outer(pitches, np.arange(1, len(velocity)+1))/RATE
    bins = np.diag(np.exp(-2j*np.pi*cycles) @ velocity[:, (0, 3, 4)])
    require((abs(bins) > 1e-9).all(), 'Missing driven bin')
    return bins


def mechanics(system, step, pitches):
    n = len(system.mass)
    state = simulate(system, step, 37)
    require(np.array_equal(state, simulate(system, step, 1)), 'Block-dependent step')
    displacement = state[:, :n] @ system.ports
    work = (forces()*np.diff(displacement, axis=0, prepend=0.)).sum(axis=1)
    energy = np.array([system.energy(s) for s in state])
    residual = np.diff(energy, prepend=0.) - work
    flow = np.block([[np.zeros((n, n)), np.eye(n)],
                     [-np.linalg.solve(system.mass, system.stiffness),
                      -np.linalg.solve(system.mass, system.damping)]])
    sample = np.sort(np.angle(np.linalg.eigvals(step.transition))) * RATE
    drift = np.max(abs(sample - np.sort(np.linalg.eigvals(flow).imag))) / (2*np.pi)
    peaks = []
    for port, hz in zip((0, 3, 4), pitches, strict=True):
        grid = np.arange(.95*hz, 1.05*hz+.01, .25)
        def amplitude(f):
            z = np.exp(2j*np.pi*f/RATE)
            response = np.linalg.solve(z*np.eye(2*n)-step.transition, step.drive[:, port])
            return abs(system.ports[:, port] @ response[n:])
        peaks.append(float(grid[np.argmax([amplitude(f) for f in grid])]))
    return (dict(work_j=float(work.sum()), gain_j=float(residual.max()), drift_hz=float(drift), peaks=peaks),
            phases(state[:, n:] @ system.ports, pitches))


def capture(name, digest):
    content = (Path(__file__).resolve().parents[1]/'fixtures'/'mechanics'/name).read_bytes()
    require(sha256(content).hexdigest() == digest, 'Changed modal reference')
    return json.loads(content)


def echoes(delays, matrices, frames):
    """External FIR impulse response in unit feedback, zero before frame zero."""
    data = np.zeros((frames, 2))
    data[0, 0] = 1.
    for i in range(1, frames):
        for lag, matrix in zip(delays, matrices, strict=True):
            if i >= lag:
                data[i] += matrix @ data[i-lag]
    return data


OBSERVATIONS = {
    'panel_pressure': ('rows', 'error', 'null', 'active'),
    'register_transfer': ('norm_error', 'linear_delta', 'sparse', 'pruned', 'combined',
                          'prune_less_pin', 'sparse_prune_less_pin'),
    'mixed_transitions': ('gain_j', 'exact_hz', 'base_hz', 'refined_hz', 'base_deg',
                          'refined_deg', 'phase_ratio', 'pole_ratio', 'work_error_j',
                          'refined_work_j', 'peak_shift_hz', 'refined_shift_hz'),
    'strike_gradient': ('positions', 'force_error_n', 'derivative_error_n_m',
                        'step_error_n_m', 'blind_error_n_m', 'ratio', 'total_error_n'),
    'scatter_decay': ('pairs', 'echo_error', 'energy_error', 'rate_error_db_s', 'fixed_error_db_s'),
}


class PortsActions:
    def __init__(self, assembler: BridgeAssembler, sparse: MomentBridge, solver: BridgeSolver,
                 midpoint: MidpointBridge, refined: HeldMidpoint, patch: PlateContact, line: DelayLattice,
                 receiver: BaffledPanelReceiver):
        self.receiver = receiver
        self.assembler, self.sparse, self.solver = assembler, sparse, solver
        self.midpoint, self.refined, self.patch, self.line = midpoint, refined, patch, line

    def panel_pressure(self, *, distance_m: float):
        board = Soundboard()
        hz = np.array([123., 492., 1968.])
        # Independent direct surface integration for each unit modal velocity.
        nodes, weights = np.polynomial.legendre.leggauss(48)
        modes = ((1, 1), (2, 1), (1, 2), (3, 1), (2, 2), (1, 3))
        x, y = (nodes+1)*board.length_m/2, (nodes+1)*board.width_m/2
        k = 2*np.pi*hz/343
        calibrated = np.outer(weights, weights)*board.length_m*board.width_m/4
        observed, errors = [], []
        for vx, vy in ((0., 0.), (.3, -.4), (-.65, .15)):
            rows = self.receiver.coefficients(board, hz, (vx, vy), distance_m)
            travel = distance_m - vx*x[:, None] - vy*y[None, :]
            phase = np.exp(-1j*k[:, None, None]*travel)
            reference = []
            for m, n in modes:
                shape = np.outer(np.sin(m*np.pi*x/board.length_m), np.sin(n*np.pi*y/board.width_m))
                reference.append(1j*1.2*hz/distance_m*(phase*calibrated*shape).sum(axis=(1, 2)))
            errors.append(np.linalg.norm(rows-np.array(reference).T)/np.linalg.norm(reference))
            observed.append(rows)
        return dict(rows=sum(row.size for row in observed), error=float(max(errors)),
                    null=float(abs(observed[0][:, 1]).max()),
                    active=float(abs(observed[1][:, 1]).max()))

    def register_transfer(self, *, pitches: list, dense_norm: float, linear_error: float):
        strings = contact_points(pitches)
        dense = self.assembler.assemble(Soundboard(pins=64), strings)
        linear = self.assembler.assemble(Soundboard(pins=9), strings)
        cubic = self.sparse.assemble(Soundboard(pins=9), strings)
        ref = mobility(dense, pitches)
        norm = np.linalg.norm(ref)
        require(norm > 0, 'Silent bridge')

        def distance(lhs, rhs=ref):
            return float(np.linalg.norm(lhs-rhs)/norm)

        trimmed = mobility(self.solver.preview(dense, pitches, 10), pitches)
        thin = mobility(linear, pitches)
        both = mobility(self.solver.preview(linear, pitches, 10), pitches)
        return dict(norm_error=abs(norm/dense_norm-1), linear_delta=abs(distance(thin)-linear_error),
                    sparse=distance(mobility(cubic, pitches)), pruned=distance(trimmed),
                    combined=distance(both), prune_less_pin=distance(trimmed)-distance(thin),
                    sparse_prune_less_pin=distance(both, thin)-distance(both, trimmed))

    def mixed_transitions(self, *, pitches: list, subdivisions: int, exact_work_j: float, mid_work_j: float):
        system = self.assembler.assemble(Soundboard(pins=64), contact_points(pitches))
        exact, reference = mechanics(system, self.solver.compile(system), pitches)
        base, current = mechanics(system, self.midpoint.compile(system), pitches)
        trial, refined = mechanics(system, self.refined.compile(system, subdivisions), pitches)

        def phase(values):
            return float(np.max(abs(np.angle(values*reference.conj(), deg=True))))

        def shift(result):
            return float(np.max(abs(np.subtract(result['peaks'], exact['peaks']))))

        return dict(gain_j=max(r['gain_j'] for r in (base, trial, exact)), exact_hz=exact['drift_hz'],
                    base_hz=base['drift_hz'], refined_hz=trial['drift_hz'],
                    base_deg=phase(current), refined_deg=phase(refined),
                    phase_ratio=phase(refined)/phase(current), pole_ratio=trial['drift_hz']/base['drift_hz'],
                    work_error_j=max(abs(exact['work_j']-exact_work_j), abs(base['work_j']-mid_work_j)),
                    refined_work_j=trial['work_j'], peak_shift_hz=shift(base), refined_shift_hz=shift(trial))

    def strike_gradient(self):
        rows = capture('modal_contacts.json', '4b8948e26ce022affe17adb5e607506b3393e578467d017a2ec6b533485de9c1')
        high = {}
        errors = []
        for x, y, width, forces_n, coarse, fine in rows:
            result = self.patch.project((40, 30), .01, (x, y), width, 1., ((1, 1), (5, 3), (8, 6)))
            high.setdefault((x, y), []).append(abs(result.force_n[-1]))
            errors.append([max(abs(result.force_n-forces_n)), max(abs(result.slope_n_m-fine)),
                           max(abs(np.subtract(coarse, fine))), max(abs(np.asarray(fine))),
                           abs(result.resultant_n-1)])
        worst = np.max(errors, axis=0)
        return dict(positions=len(high), force_error_n=worst[0], derivative_error_n_m=worst[1],
                    step_error_n_m=worst[2], blind_error_n_m=min(row[3] for row in errors),
                    ratio=max(wide/narrow for narrow, wide in high.values()), total_error_n=worst[4])

    def scatter_decay(self, *, frames: int):
        rows = capture('delay_scattering.json', '5baaf894d2baec080ae4837eb3f8e574eb1e5fd8280219fbbf166a7670488105')
        elapsed = np.arange(frames)/RATE
        errors, controls = [], []
        for lags, angle, plain, decayed in rows:
            c, s = np.cos(angle), np.sin(angle)
            rotation = np.array([[c, -s], [s, c]])
            refs = [echoes(lags, np.asarray(fir), frames) for fir in (plain, decayed)]
            for rate, ref in zip((0., 60.), refs, strict=True):
                trace = self.line.impulse(tuple(lags), rotation, np.array([1., 0.]), rate, frames)
                errors.append((np.max(abs(trace.outgoing-ref)),
                               np.max(abs(trace.stored_energy-10**(-rate*elapsed/10)))))
            times, channels = np.where(abs(refs[0][1:]) > 1e-5)
            times += 1
            def rate_error(values):
                ratio = abs(values[times, channels]/refs[0][times, channels])
                return float(np.max(abs(20*np.log10(ratio)/elapsed[times] + 60)))
            fixed = echoes(lags, np.asarray(plain)*10**(-3*17/RATE), frames)
            controls.append((rate_error(refs[1]), rate_error(fixed)))
        return dict(pairs=len(rows), echo_error=max(r[0] for r in errors),
                    energy_error=max(r[1] for r in errors), rate_error_db_s=max(r[0] for r in controls),
                    fixed_error_db_s=min(r[1] for r in controls[2:]))
