"""New single-component probes with independently specified decay and phase."""
from itertools import product

import numpy as np
from scipy.signal.windows import blackmanharris

from submediant.partial_motion import PartialTracker


def controls():
    rate = 16000
    time = np.arange(rate)/rate
    centers = np.arange(10, 75)/100
    for slope, decay in product((0., 24., -24.), (0., 1.5)):
        phase = 2*np.pi*(950*time+.5*slope*time**2)+.37
        signal = .7*np.exp(-decay*time)*np.cos(phase)
        yield signal, rate, centers, slope, decay, .7*np.exp(-decay*centers)


def fixed(signal, rate, centers, width):
    # Match the unchanged tracker's nominal search, then read the chosen
    # Fourier coefficient on each window independently of the phase fit.
    grid = np.fft.rfftfreq(len(signal), 1/rate)
    bins = abs(grid-950) < .45*950
    carrier = grid[bins][abs(np.fft.rfft(signal*np.hanning(len(signal)))[bins]).argmax()]
    radius = round(width*rate/2)
    window = blackmanharris(2*radius+1)
    kernel = 2*window*np.exp(-2j*np.pi*carrier*np.arange(len(window))/rate)/sum(window)
    return np.array([abs(signal[m-radius:m+radius+1] @ kernel)
                     for m in np.rint(centers*rate).astype(int)])


def decay_rate(amplitude, centers):
    centered = centers-centers.mean()
    return -(centered @ np.log(amplitude))/(centered @ centered)
