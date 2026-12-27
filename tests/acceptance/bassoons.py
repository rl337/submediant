"""Observe pressure and independent radiation in fixed local windows."""
import numpy as np

from submediant.component_model import require


def observations(samples):
    windows = samples.reshape(8, 512)
    phase = np.outer(np.arange(512), [120, 240, 420, 1490])/48000
    spectrum = windows @ np.exp(-2j*np.pi*phase)/512
    rms = np.sqrt(np.mean(windows**2, axis=1))
    require(np.isfinite(samples).all() and (rms > 0).all(), 'Missing pressure or output')
    return np.column_stack((rms, spectrum.real, spectrum.imag))


def envelope(rows):
    amplitudes = np.hypot(rows[:, 1:5], rows[:, 5:])
    return amplitudes/np.linalg.norm(amplitudes)
