"""New single-component probes with independently specified decay and phase."""
from itertools import product

import numpy as np
from scipy.signal.windows import blackmanharris

from submediant.partial_drift import PartialEnvelope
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


OBSERVATIONS = {'partial_envelope': ('amplitude', 'damping', 'fixed_floor', 'ratio',
                                    'stationary', 'baseline', 'cases')}


class DriftActions:
    def __init__(self, envelope: PartialEnvelope, tracker: PartialTracker):
        self.envelope, self.tracker = envelope, tracker

    def partial_envelope(self, *, width: float):
        amplitude, damping, fixed_floor, ratio, stationary, baseline = [], [], [], [], [], []
        for signal, rate, centers, slope, decay, target in controls():
            fixed_trace = fixed(signal, rate, centers, width)
            track, = self.tracker.measure(signal, rate, 950., 1, centers, width)
            baseline.append(abs(track.decay_per_second-decay_rate(fixed_trace, centers)))
            moving = self.envelope.amplitudes(signal, rate, 950., centers, width)
            old = max(abs(fixed_trace/target-1))
            error = max(abs(moving/target-1))
            amplitude.append(error)
            damping.append(abs(decay_rate(moving, centers)-decay))
            if slope:
                fixed_floor.append(old)
                ratio.append(error/old)
            else:
                stationary.append(old)
        return dict(amplitude=max(amplitude), damping=max(damping), fixed_floor=min(fixed_floor),
                    ratio=max(ratio), stationary=max(stationary), baseline=max(baseline),
                    cases=len(amplitude))
