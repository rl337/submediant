"""Frequency-domain tests against current continuous junctions and ACMT."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.signal import find_peaks

from submediant.component_model import require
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
    minima = abs(20*np.log10(abs(a[extrema(-abs(a)+abs(a).max())]/b[extrema(-abs(b)+abs(b).max())])))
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
