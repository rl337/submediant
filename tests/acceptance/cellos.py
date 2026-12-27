"""Measure delay routing, release, bridge instability and fingertip leakage."""
from math import tau

import numpy as np
from scipy.signal import find_peaks


def travel(period, depth, ticks):
    return period*2**(-depth*np.sin(tau*5*np.arange(ticks)/48000)/1200)


def phase_errors(output, delay, period):
    scale = tau/period
    measured = np.unwrap(np.angle(output))
    actual = np.arange(len(output))-measured/scale
    actual += period*round((delay[0]-actual[0])/period)
    return (max(abs(actual-delay)), max(abs(np.diff(actual-delay)))*48000/period)


def level(x):
    return float(np.sqrt(np.mean(np.asarray(x)**2)))


def bursts(trace):
    envelope = abs(trace[..., 1000:])
    counts = [len(find_peaks(a, prominence=.2)[0]) for a in envelope]
    return dict(span=np.ptp(envelope, axis=-1).tolist(), counts=counts)


def transmission(incident, behind):
    return dict(loss=float(20*np.log10(level(incident[:1920])/level(incident[-1920:]))),
                ratio=(level(behind)/level(incident))**2)
