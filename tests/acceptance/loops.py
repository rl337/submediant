"""Independent phase, propagation and ring-down observations."""
from math import pi, tau

import numpy as np
from scipy.linalg import expm
from scipy.signal import lfilter

from submediant.component_model import RATE
from submediant.loop_phase import LoopTuning, SpringPath, WaveObservation
from submediant.pluck_transfer import MovingString


def impulse_modes(pole, mix, corrected):
    impulse = np.zeros(128)
    impulse[0] = 1
    if pole:
        impulse = lfilter([-pole, 1], [1, -pole], impulse)
    impulse = np.convolve([1-mix, mix], impulse)
    angle = tau*np.arange(8193)/16384
    phase = np.unwrap(np.angle(np.fft.rfft(impulse, 16384)))
    delay = 24 + (np.interp(tau/24, angle, phase)*24/tau if corrected else 0)
    return RATE*np.interp(np.arange(1, 5)*tau, angle*delay-phase, angle)/tau


def grid_trace(horizontal, vertical):
    x = np.sin(pi*horizontal*np.arange(13)/12)
    y = np.sin(pi*vertical*np.arange(9)/8)
    field = np.outer(x, y)
    field[[0, -1]] = 0.
    field[:, [0, -1]] = 0.
    previous, out = field.copy(), []
    for _ in range(64):
        out.append(field[6, 4])
        new = np.zeros_like(field)
        new[1:-1, 1:-1] = (.5*(field[2:, 1:-1]+field[:-2, 1:-1]
                               +field[1:-1, 2:]+field[1:-1, :-2])-previous[1:-1, 1:-1])
        previous, field = field, new
    return np.array(out)


def decay_time(loop, period, gain):
    periods = int(.2*RATE/period)
    angle = tau*np.arange(period)/period
    signal = np.zeros(periods*period)
    signal[:period] = np.sin(angle)
    y = loop.render(signal, np.full(signal.size, period-.5), 1., .5, gain, .9996)
    amplitude = abs(y.reshape(-1, period) @ np.exp(-1j*angle))
    t = np.arange(periods)*period/RATE
    use = t >= .02
    slope = np.polyfit(t[use], 20*np.log10(amplitude[use]), 1)[0]
    return -60/slope


def branch_reference(loss, bending, overlay=False):
    diff = np.diff(np.eye(9), axis=0)
    curvature = np.diff(diff, axis=0)
    stiffness = 2250000*diff.T@diff+bending*curvature.T@curvature
    stiffness[[0, 8], [0, 8]] += (tau*np.array([170., 220.]))**2
    if overlay:
        stiffness[0, :] = 0
        stiffness[0, 0] = (tau*170)**2
    drag = np.diag([2.]*8+[loss])
    generator = np.block([[np.zeros((9, 9)), np.eye(9)], [-stiffness, -drag]])
    advance = expm(generator/RATE)
    state = np.eye(18)[9]
    traces = []
    for _ in range(1200):
        traces.append(state[[9, 17]])
        state = advance @ state
    return np.array(traces).T


def relative(value, target):
    return np.linalg.norm(value-target)/np.linalg.norm(target)


OBSERVATIONS = {
    'tune_partials': ('cases', 'raw', 'bypass', 'corrected', 'reference', 'stretch', 'harmonic'),
    'wave_paths': ('echo', 'null', 'fundamental', 'trace', 'dispersion', 'phase'),
    'equal_tails': ('cases', 'nominal', 'corrected'),
    'load_branch': ('trace', 'energy', 'donor', 'receiver', 'overlay'),
}


class LoopsActions:
    def __init__(self, tuning: LoopTuning, wave: WaveObservation, loop: MovingString,
                 path: SpringPath):
        self.tuning, self.wave, self.loop, self.path = tuning, wave, loop, path

    def tune_partials(self):
        errors, raw, corrected, stretch, harmonic = [], [], [], [], []
        for pole in (0., .5):
            for mix in (0., .5):
                for compensate in (False, True):
                    actual = RATE*self.tuning.modes(24., 4, pole, mix, compensate)
                    target = impulse_modes(pole, mix, compensate)
                    errors.append(max(abs(1200*np.log2(actual/target))))
                    detune = abs(1200*np.log2(actual[0]/1000))
                    if compensate:
                        corrected.append(detune)
                        high = 1200*np.log2(actual[3]/4000)
                        (stretch if pole else harmonic).append(high)
                    elif pole or mix:
                        raw.append(detune)
                    else:
                        bypass = detune
        return dict(cases=len(errors), raw=min(raw), bypass=bypass, corrected=max(corrected),
                    reference=max(errors), stretch=min(stretch), harmonic=max(np.abs(harmonic)))

    def wave_paths(self):
        echo = []
        for delay in (6, 12, 18):
            expected = np.zeros((2, 49))
            expected[[0, 1], [delay, 48-delay]] = -1.
            echo.append(abs(self.wave.echoes([1.], 48, delay)-expected).max())

        def level(mode):
            signal = np.sin(mode*tau*np.arange(60)/48)
            return np.linalg.norm(self.wave.pickup(signal, 12))/np.sqrt(24)

        traces, offsets = [], []
        for x, y in ((1, 1), (5, 3), (9, 5)):
            angle = self.wave.mesh_angle(12, 8, x, y)
            center = np.sin(x*pi/2)*np.sin(y*pi/2)
            predicted = center*np.cos(angle*(np.arange(64)+.5))/np.cos(angle/2)
            traces.append(max(abs(predicted-grid_trace(x, y))))
            continuum = pi*np.hypot(x/12, y/8)/np.sqrt(2.)
            offsets.append(abs(continuum/angle-1))
        return dict(echo=max(echo), null=level(4), trace=max(traces), dispersion=max(offsets),
                    phase=self.tune_partials()['reference'], fundamental=level(1))

    def equal_tails(self, *, seconds: float):
        raw, corrected = [], []
        for period in (96, 48, 24):
            nominal = .001**(period/(seconds*RATE))
            gain = self.tuning.decay_gain(period, RATE, seconds, .9996)
            raw.append(abs(decay_time(self.loop, period, nominal)/seconds-1))
            corrected.append(abs(decay_time(self.loop, period, gain)/seconds-1))
        return dict(cases=len(raw), nominal=max(raw), corrected=max(corrected))

    def load_branch(self):
        errors, drift = [], []

        def branch(loss, bending=350000., coupled=True):
            ports, energy = self.path.propagate([2.]*8+[loss], 2250000., bending, 170., 220.,
                                                1., RATE, 1200, coupled)
            target = branch_reference(loss, bending, not coupled)
            errors.extend(relative(a, b) for a, b in zip(ports, target, strict=True))
            if coupled:
                drift.append(max(energy/energy[0]-1))
            return ports

        live, damp = branch(4.), branch(90.)
        dry, wet = branch(4., coupled=False), branch(90., coupled=False)
        return dict(donor=relative(damp[0], live[0]), overlay=relative(wet[0], dry[0]),
                    receiver=relative(branch(4., 0.)[1], live[1]), trace=max(errors),
                    energy=max(drift))
