"""Independent integrated cycles, characteristic roots and impulse responses."""
from dataclasses import replace
from math import exp, log, tau

import numpy as np
from scipy.signal import lfilter

from submediant.air_supply import WindChest
from submediant.wind_paths import PressureReturn, ReedBank, SustainedMode
from .supply import _pair, _pole, _reference


def chanter_target(rate, frames, phase):
    t = np.arange(1, frames+rate//25+1)/rate
    cut = np.minimum(t, frames/rate)
    angle = phase+tau*(440*t+110*cut)
    envelope = 1-(1-np.exp(-cut/.008))*np.exp(-(t-cut)/.008)
    return envelope*np.exp(1j*angle)


def bellows():
    pair = _pair(50.)
    return (pair, replace(pair, blow_hz=283., draw_hz=340.)), WindChest(
        1400., 1e-7, 6e-8, 1.5e-6, 3e-6, .0002)


def reference_ranks():
    pairs, chest = bellows()
    loaded = 1400+_reference(chest, .0003, .002)[120]
    for sign in (1, -1):
        starts = [next(p for p in range(10, 1401, 10)
                       if _pole(pair, sign*p, 1., True)[0] > 0) for pair in pairs]
        beats = [abs(np.diff([_pole(pair, sign*p, 1., True)[1] for pair in pairs])[0])
                 for p in (1400, loaded)]
        yield starts, beats


# Jet transit, reed, valve, drone, oral/nasal. Delays in samples.
PATHS = (((7, .56),), ((14, -.68),), ((9, .38), (17, .35)),
         ((31, .88),), ((11, -.32), (16, .45)))


def response(paths, drive):
    denominator = np.zeros(max(d for d, _ in paths)+1)
    denominator[0] = 1.
    for lag, gain in paths:
        denominator[lag] -= gain
    impulse = lfilter([1.], denominator, np.eye(1, len(drive))[0])
    return np.convolve(drive, impulse)[:len(drive)]


OBSERVATIONS = {
    'finger_cut': ('motion', 'phase', 'recovery_frames', 'advantage_ms', 'angle_step'),
    'reverse_ranks': ('start_pa', 'contrast_pa', 'solo_error', 'beat_error', 'direction_hz', 'sag', 'shift'),
    'return_gain': ('error', 'output_tail', 'drive_tail', 'disconnected'),
}


class AirpathsActions:
    def __init__(self, mode: SustainedMode, bank: ReedBank, echoes: PressureReturn):
        self.mode, self.bank, self.echoes = mode, bank, echoes

    def finger_cut(self):
        motion, phase, recovery, advantage, steps = [], [], [], [], []
        for rate in (24000, 48000):
            n = rate//25
            for angle in (.4, 1.2):
                initial = np.exp(1j*angle)
                f = np.full(n, 440.)
                restart = self.mode.follow(initial, f, np.ones(n), .008, rate, reset=True)
                motion.append(max(abs(restart-(1-np.exp(-np.arange(1, n+1)/(.008*rate)))
                                      *np.exp(1j*tau*440*np.arange(1, n+1)/rate))))
                onset = np.flatnonzero(abs(restart) >= .95)[0]+1
                residuals = []
                for k in (0, rate//2000, rate//500, rate//250):
                    trace = self.mode.follow(initial, np.r_[np.full(k, 550.), f],
                                             np.r_[np.zeros(k), np.ones(n)], .008, rate)
                    motion.append(max(abs(trace-chanter_target(rate, k, angle))))
                    residual = np.angle(trace[k]/initial*np.exp(-1j*tau*440*(k+1)/rate))
                    phase.append(abs(residual-tau*110*k/rate))
                    residuals.append(abs(residual))
                    level = abs(trace[k-1]) if k else 1.
                    tick = 0 if level >= .95 else np.flatnonzero(abs(trace[k:]) >= .95)[0]+1
                    actual = .008*rate*log((1-exp(-k/(.008*rate)))/.05) if k else 0.
                    recovery.append(abs(tick-actual))
                    advantage.append(1000*(onset-tick)/rate)
                steps.extend(np.diff(residuals))
        return dict(motion=max(motion), phase=max(phase), recovery_frames=max(recovery),
                    advantage_ms=min(advantage), angle_step=min(steps))

    def reverse_ranks(self):
        pairs, chest = bellows()
        errors, starts, beats, shifts, sag, bins, solo_errors = [], [], [], [], [], [], []
        for sign, (expected, target) in zip((1, -1), reference_ranks(), strict=True):
            ramp = sign*np.arange(-1400, 1401, 10)
            two = self.bank.sweep(pairs, ramp)
            solo = self.bank.sweep(pairs[:1], ramp)
            solo_errors.append(np.max(abs(two[:, 0, 1]-solo[:, 0, 1])))
            starts.append([10*(1+np.flatnonzero(g > 0)[0]) for g in two[141:, :, 0].T])
            bins.extend(abs(np.subtract(starts[-1], expected)))
            for shared, reference in zip((False, True), target, strict=True):
                p, modes = self.bank.loaded(pairs, chest, sign, [.0003]*120, .001, shared=shared)
                beat = abs(modes[-1, 0, 1]-modes[-1, 1, 1])
                if shared:
                    shifts.append(abs(beat-beats[-1]))
                    sag.append(1400-abs(p[-1]))
                else:
                    beats.append(beat)
                errors.append(abs(beat-reference))
        return dict(start_pa=int(max(bins)), contrast_pa=int(min(abs(np.subtract(*starts)))),
                    solo_error=max(solo_errors), beat_error=max(errors), direction_hz=abs(beats[0]-beats[1]),
                    sag=min(sag), shift=min(shifts))

    def return_gain(self):
        drive = np.cos(tau*320*np.arange(480)/24000)
        pulse = np.ones(480)
        pulse[80:160] = .7
        unity = np.ones_like(pulse)
        errors, tails, effects = [], [], []
        for paths in PATHS:
            dry = response(paths, drive)
            wet = response(paths, drive*pulse)
            state, out = self.echoes.propagate(paths, drive, pulse)
            internal, altered = self.echoes.propagate(paths, drive*pulse, unity)
            errors.extend(max(abs(x-y)) for x, y in
                          ((state, dry), (out, dry*pulse), (internal, wet), (altered, wet)))
            tails.append(max(abs(out[160:]-dry[160:])))
            effects.append(max(abs(altered[160:]-out[160:])))
        disconnected = self.echoes.propagate((), drive, pulse)[1]
        direct = self.echoes.propagate((), drive*pulse, unity)[1]
        return dict(error=max(errors), output_tail=max(tails), drive_tail=min(effects),
                    disconnected=max(abs(disconnected-direct)))
