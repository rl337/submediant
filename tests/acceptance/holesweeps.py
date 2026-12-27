"""Interpolation error against independently refined ACMT maxima."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.wind_valve import ResonancePeaks


def reference(gap_mm):
    path = Path(__file__).resolve().parents[1]/'fixtures/holesweeps/acmt.npz'
    digest = 'd8c483384edcc78b31b2c650cbfc2c58f263a07ec70edefc51b4cfd87c01fcec'
    require(sha256(path.read_bytes()).hexdigest() == digest, 'Changed ACMT sweep')
    index = (30, 120, 70, 95).index(gap_mm)
    with np.load(path) as source:
        return source['sweeps'][index+3], source['local'][index].reshape(3, 2, 129)


def bins(response, step_hz):
    m = abs(response)
    peaks = 1+np.flatnonzero((m[1:-1] > m[:-2]) & (m[1:-1] > m[2:]))
    hz = 40.25+peaks*step_hz
    lower, upper = hz[hz < 500], hz[(hz >= 500) & (hz <= 2450)]
    require(len(lower) and len(upper) >= 2, 'Missing ACMT peaks')
    return np.r_[lower[0], upper[:2]]


def brackets(response, local):
    center = bins(response, .125)
    prior = response[((center-40.25)*8).astype(int)]
    for profiles, step in zip(local.transpose(1, 0, 2), (1/512, 1/65536), strict=True):
        require(np.array_equal(profiles[:, 64], prior), 'Unaligned complex solve')
        m = abs(profiles)
        strict = (m[:, 1:-1] > m[:, :-2]) & (m[:, 1:-1] > m[:, 2:])
        require((strict.sum(axis=1) == 1).all() and
                (m.max(axis=1) == m[:, 1:-1][strict]).all(), 'Unresolved bracket')
        i = m.argmax(axis=1)
        prior = profiles[np.arange(3), i]
        center += (i-64)*step
    return center


def measure(fit, response, step_hz):
    hz = 40.25+step_hz*np.arange(len(response))
    lower, upper = hz < 500, (hz >= 500) & (hz <= 2450)
    first = fit(response[lower], hz[0], step_hz, 1, dip=False)
    higher = fit(response[upper], hz[upper][0], step_hz, 2, dip=False)
    return np.concatenate((first, higher))


def controls(peaks, gap_mm, step_hz):
    require(step_hz in (.125, .25), 'Unregistered frequency step')
    response, local = reference(gap_mm)
    target = brackets(response, local)
    samples = response[::round(step_hz*8)]
    raw = abs(bins(samples, step_hz)-target)
    quadratic = abs(measure(peaks.extrema, samples, step_hz)-target)+1/65536
    return samples, target, raw, quadratic
