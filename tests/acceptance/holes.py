"""Frequency-domain tests against current continuous junctions and ACMT."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.signal import find_peaks

from submediant.component_model import require
from submediant.hole_network import (ExteriorNetwork, GridJunction, OpenJunction, ThermalState,
                                      WallPropagation)
from submediant.wind_acoustics import AirProperties, BoreSolver, BoreSection, Cylinder, SplitPort


def observed(name):
    expected = {
        'ports': 'aff30a05b823ac4d96ffa03dd615e7519bf949d8eb221737bbd2c790142c26f3',
        'climates': '96691a4f265450d8d10016fe0f4e31775f1e404caf9b000692fce376341f29c8',
    }
    path = Path(__file__).resolve().parents[1]/'fixtures'/'holes'/name
    require(sha256(path.read_bytes()).hexdigest() == expected[name], 'Changed host response')
    return np.loadtxt(path, delimiter=',')


def extrema(response):
    peaks = find_peaks(abs(response))[0]
    require(len(peaks) >= 2, 'Unresolved resonances')
    return peaks[:2]


def peak_hz(frequencies, response):
    peaks = extrema(response)
    left, mid, right = np.log(abs(response[peaks[:, None]+[-1, 0, 1]])).T
    return frequencies[peaks]+.5*(frequencies[1]-frequencies[0])*(left-right)/(left+right-2*mid)


def continuous(solver, tube, chimney, fraction, position, hz):
    sections = (BoreSection(Cylinder(position, tube.radius_m)),
                BoreSection(Cylinder(tube.length_m-position, tube.radius_m), SplitPort(chimney, fraction)))
    load = solver.characteristic(tube)/9
    return np.array([solver.impedance(sections, f, load) for f in hz])


def metrics(hz, result, reference):
    hold = (hz >= 500) & (hz <= 2450)
    a, b = result[hold], reference[hold]
    phase = np.sqrt(np.mean(np.angle(a/b)**2))
    offsets = abs(hz[hold][extrema(a)]-hz[hold][extrema(b)])
    i, j = (find_peaks(-abs(x))[0][:2] for x in (a, b))
    require(len(i) == len(j) == 2, 'Missing upper minima')
    minima = abs(20*np.log10(abs(a[i]/b[j])))
    return (np.linalg.norm(result-reference)/np.linalg.norm(reference), phase,
            offsets.mean(), minima.mean())


def width_phase(hz, y):
    db = abs(y)**2
    peak = db.argmax()
    crossing = db[peak]/2
    require(0 < peak < len(db)-1 and max(db[0], db[-1]) < crossing, 'Unresolved width')
    left = np.interp(crossing, db[:peak+1], hz[:peak+1])
    right = np.interp(crossing, db[:peak-1:-1], hz[:peak-1:-1])
    return right-left, np.angle(y[np.argmin(abs(hz-210))])


def grid_controls(solver, tube, chimney, fraction, positions, hz):
    def measure(x):
        return peak_hz(hz, continuous(solver, tube, chimney, fraction, x, hz))

    control = np.array([measure(x) for x in positions])
    snapped = np.array([measure(np.floor(x*100+.5)*.01) for x in positions])
    return control, snapped


def retune(hz, response, target, speed):
    idx = extrema(target)[0]
    def shift(distance):
        tangent = 1j*np.tan(2*np.pi*hz*distance/speed)
        return (response+tangent)/(1+response*tangent)
    fit = minimize_scalar(lambda x: 1/abs(shift(x)[idx]), bounds=(-.02, .02), method='bounded',
                          options={'xatol': 1e-13})
    require(fit.success, 'Unresolved entrance correction')
    return shift(fit.x), fit.x


OBSERVATIONS = {
    'slide_hole': ('lifts', 'refinement', 'error_hz', 'steps', 'snapped'),
    'hear_ports': ('pairs', 'error', 'independent', 'ratio_error', 'bare', 'reciprocal'),
    'fit_entrance': ('pairs', 'first_hz', 'wins', 'tied_mm', 'phase_rad', 'peaks_hz', 'depth_db'),
    'heat_bore': ('states', 'width_hz', 'phase_rad', 'broadening_hz', 'shift_rad'),
}


class HolesActions:
    def __init__(self, grid: GridJunction, solver: BoreSolver, network: ExteriorNetwork,
                 propagation: WallPropagation):
        self.grid, self.solver = grid, solver
        self.network, self.propagation = network, propagation

    def slide_hole(self, *, lifts_mm: list):
        tube, chimney = Cylinder(.43, .008), Cylinder(.015, .004)
        load = self.solver.characteristic(tube)/9
        positions = np.linspace(.215, .225, 17)
        hz = np.arange(80, 1200.25, .5)
        results = []
        for lift in lifts_mm:
            fraction = 2*lift*.001/chimney.radius_m
            port = SplitPort(chimney, fraction)
            target, snapped = grid_controls(self.solver, tube, chimney, fraction, positions, hz)
            step = np.max(abs(np.diff(target, axis=0)))
            prior = np.max(abs(np.diff(snapped, axis=0)))/step
            errors = []
            for cell in [.01, .005, .0025]:
                curve = np.array([peak_hz(hz, self.grid.impedance(tube, port, x, cell, hz, load))
                                  for x in positions])
                errors.append(np.max(abs(curve-target)))
            require(min(errors) > 0, 'Missing spatial dispersion')
            results.append((min(errors[0]/errors[1], errors[1]/errors[2]), errors[-1],
                            np.max(abs(np.diff(curve, axis=0)))/step, prior))
        refinement, error, steps, control = zip(*results)
        return dict(lifts=len(results), refinement=float(min(refinement)), error_hz=float(max(error)),
                    steps=float(max(steps)), snapped=float(min(control)))

    def _pairs(self, spacings_mm):
        require(spacings_mm == [30, 120, 70], 'Unexpected host spacing')
        tube = Cylinder(.43, .008)
        air = AirProperties(1.199299679293463, 343.9860383375852)
        hz = np.arange(40.25, 2451)
        samples = observed('ports')
        b, y, d, near, far, held, empty = (samples[:, :7]+1j*samples[:, 7:]).T
        for dx, ref in zip(spacings_mm, (near, far, held), strict=True):
            ports = tuple(OpenJunction(x, y, b, d) for x in (.22, .22+dx*.001))
            def response(coupled, reciprocal=False):
                return self.network.impedance(tube, air, hz, ports, 1/9,
                                              coupled=coupled, reciprocal=reciprocal)
            yield tube, air, hz, empty, ref, response(False), response(True), response(True, True)

    def hear_ports(self, *, spacings_mm: list):
        errors, controls, symmetry = [], [], []
        for tube, air, hz, empty, ref, prior, trial, reciprocal in self._pairs(spacings_mm):
            for trace, sink in ((trial, errors), (prior, controls), (reciprocal, symmetry)):
                sink.append(np.linalg.norm(trace-ref)/np.linalg.norm(ref))
        near, far = [self.network.mutual(tube, air, hz, x) for x in (.03, .12)]
        bare = [self.network.impedance(tube, air, hz, (), 1/9, coupled=c) for c in [True, False]]
        return dict(pairs=len(errors), error=float(max(errors)), independent=float(min(controls)),
                    ratio_error=float(max(abs(abs(near/far)-4))), reciprocal=float(min(symmetry)),
                    bare=float(np.max(abs(bare-empty))))

    def fit_entrance(self, *, spacings_mm: list):
        offsets, checks, wins, tied = [], [], 0, 0
        for _, air, hz, _, ref, prior, trial, _ in self._pairs(spacings_mm):
            corrected, _ = retune(hz, prior, ref, air.speed_m_s)
            offsets.append(abs(hz[extrema(corrected)[0]]-hz[extrema(ref)[0]]))
            control = metrics(hz, corrected, ref)[1:]
            result = metrics(hz, trial, ref)[1:]
            checks.append(result)
            if result[1] == control[1]:
                tied += spacings_mm[len(checks)-1]
            wins += int(all(x < y for x, y in zip(result, control, strict=True)))
        phase, peaks, depth = zip(*checks)
        return dict(pairs=len(checks), first_hz=float(max(offsets)), wins=wins, tied_mm=tied,
                    phase_rad=float(max(phase)), peaks_hz=float(max(peaks)), depth_db=float(max(depth)))

    def heat_bore(self, *, temperatures_c: list, humidities_pct: list):
        states = [(t, h) for t in temperatures_c for h in humidities_pct]
        widths, phases, changes = [], [], []
        for row, label in zip(observed('climates'), states, strict=True):
            require(tuple(row[:2]) == label, 'Changed air conditions')
            _, _, speed, density, ratio, length, pr = row[:7]
            air = ThermalState(AirProperties(density, speed), ratio, length, pr)
            gas, a, b, c, d = row[7:].reshape(5, -1)
            hz = np.linspace(140, 260, len(gas))
            pair = []
            for walls, target in ((False, a+1j*b), (True, c+1j*d)):
                response = self.propagation.impedance(Cylinder(.43, .008), air, hz, gas, 1/9,
                                                       walls=walls)
                width, angle = width_phase(hz, response)
                expected, phase = width_phase(hz, target)
                widths.append(abs(width-expected))
                phases.append(abs(np.angle(np.exp(1j*(angle-phase)))))
                pair.append((width, angle))
            changes.append((pair[1][0]-pair[0][0], abs(pair[1][1]-pair[0][1])))
        width, shift = zip(*changes)
        return dict(states=len(changes), width_hz=float(max(widths)), phase_rad=float(max(phases)),
                    broadening_hz=float(min(width)), shift_rad=float(min(shift)))
