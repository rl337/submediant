"""Independent spectral observation for isolated brass stages."""
import numpy as np


def probe():
    phase = 2*np.pi*np.arange(2048)/2048
    cycle = (.55*np.sin(19*phase)+.23*np.sin(181*phase)).astype('<f4')
    return np.tile(cycle, 2)


def spectrum(samples):
    y = np.asarray(samples, float)
    if y.shape != (4096,) or not np.isfinite(y).all():
        raise ValueError('Expected two finite periods')
    bins = np.fft.rfft(y[2048:])/2048
    power = abs(bins)**2
    if not power.sum() > 0:
        raise ValueError('Silent spectrum')
    return bins, float(power[np.fft.rfftfreq(2048, 1/48000) > 2000].sum()/power.sum())


def errors(samples, target):
    measured, high = spectrum(samples)
    expected, reference = spectrum(target)
    return float(np.linalg.norm(measured-expected)/np.linalg.norm(expected)), abs(high-reference)
