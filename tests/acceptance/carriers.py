"""Independent phase integral and magnitude-only comparison."""
from math import tau

import numpy as np

from submediant.head_waves import PhaseReadout


def peak_drop(signal, rate):
    n = rate//10
    def peak(samples):
        return np.argmax(abs(np.fft.rfft(samples*np.hanning(n))))*rate/n
    return peak(signal[:n])-peak(signal[-n:])


def gesture(base, rate, glide):
    t = np.arange(3*rate//10+1)/rate
    ramp = np.clip((t-.1)*10, 0, 1)
    hz = base*(2-ramp) if glide else np.full_like(t, base)
    phase = tau*base*t
    extra = tau*base*(np.minimum(t, .1)+.1*(ramp-.5*ramp**2)) if glide else 0.
    depth = np.zeros_like(t) if glide else 2*(1-ramp)
    return hz, depth[:-1], np.sin(phase+extra+depth*np.sin(phase))[:-1]


OBSERVATIONS = {'resolve_carrier': ('drop', 'mismatch', 'wave', 'hz', 'dry')}


class CarriersActions:
    def __init__(self, readout: PhaseReadout):
        self.readout = readout

    def resolve_carrier(self):
        drops, mismatch, wave, hz, dry = [], [], [], [], []
        for rate in (24000, 48000):
            for base in (120, 160):
                constant = np.full(3*rate//10+1, base)
                plain, _ = self.readout.observe(constant, constant, np.zeros(len(constant)-1), rate)
                dry.append(abs(peak_drop(plain.imag, rate)))
                for glide in (True, False):
                    target, depth, reference = gesture(base, rate, glide)
                    signal, phase = self.readout.observe(target, constant, depth, rate)
                    drops.append(peak_drop(signal.imag, rate))
                    wave.append(np.max(abs(signal.imag-reference)))
                    measured = self.readout.frequency(signal, phase, rate)
                    hz.append(np.max(abs(measured-(target[:-2]+target[1:-1])/2)))
                mismatch.append(abs(drops[-1]-drops[-2]))
        return dict(drop=min(drops), mismatch=max(mismatch), wave=max(wave),
                    hz=max(hz), dry=max(dry))
