"""Independent rotating-frame, impedance and envelope controls."""
from math import cos, pi, sin, sqrt, tau

import numpy as np
from scipy.integrate import solve_ivp
from scipy.signal import find_peaks

from submediant.box_response import AirChamber, ResonatorPair, ResonatorResponse, SplitModes
from submediant.component_model import require


def fan_reference(shaft):
    def derivative(t, state):
        x, y = state
        g = 10+6*cos(2*tau*shaft*t)
        return 1-6*x-g*y, g*x-70*y

    sample = np.arange(512)/512
    response = solve_ivp(derivative, (0., 4.), (0., 0.), method='DOP853',
                         rtol=1e-11, atol=1e-13, t_eval=3+sample)
    require(response.success, 'Unresolved aperture reference')
    return sample, response.y


def modulation(bar, tube, shaft):
    frequency = 2*shaft
    static_bar = 1/(6+100/70)
    static_tube = static_bar*10/70
    side = np.fft.fft(tube)/len(tube)
    carrier = abs(side[0])
    phase = tau*frequency*np.arange(len(tube))/len(tube)
    gain = (side[0].real+2*(side[frequency]*np.exp(1j*phase)).real)/static_tube
    residual = np.fft.fft(tube-static_tube*gain)/len(tube)
    return (max(abs(residual[[0, frequency, -frequency]]))/carrier,
            np.sqrt(np.mean(abs(bar/static_bar-1)**2)), abs(residual[2*frequency])/carrier)


def cavity_reference(litres, support):
    # Scalar frequency response and residues of the characteristic polynomial.
    f = 261.6256
    length = .020+1.5*sqrt(.0006/pi)
    box = 343/tau*sqrt(.0006/(litres*.001*length))
    pole = -.02*tau*box+1j*tau*(box-f)
    g = .006*pi*f
    mobility = abs(1/(support-g*g/pole))/.04
    p, q = np.roots([1., support-pole, g*g-support*pole])
    t = np.array([.5, 1.5])
    air = g*(np.exp(p*t)-np.exp(q*t))/(p-q)
    return box, mobility, np.log(abs(air[0]/air[1]))


def tube_cases():
    for i, hz in enumerate((260, 390, 520)):
        deviations = np.array([.01, -.02, .03, -.01])*(-1)**i
        yield hz, hz*(.21+i*.01), hz*(np.arange(2, 6)+deviations)


def depth(angle):
    return abs(cos(angle)-sin(angle))/(cos(angle)+sin(angle))


OBSERVATIONS = {
    'turn_aperture': ('trace', 'matched', 'motion', 'second'),
    'detune_cavity': ('mobility', 'loss', 'increase', 'reduction'),
    'estimate_strike': ('labels', 'spacing', 'lowest'),
    'split_bell': ('interval', 'depth_error', 'balanced', 'rotated', 'weight_error', 'other'),
}


class BoxesActions:
    def __init__(self, response: ResonatorResponse, modes: SplitModes):
        self.response, self.modes = response, modes

    def turn_aperture(self):
        errors, sides = [], []
        for shaft in (2, 5):
            times, target = fan_reference(shaft)
            pair = ResonatorPair(6., 70., 10.)
            result = self.response.periodic(pair, 2*shaft, .6, 12, times)
            errors.extend(np.linalg.norm(result-target, axis=1)/np.linalg.norm(target, axis=1))
            sides.append(modulation(*result, shaft))
        matched, motion, second = zip(*sides)
        return dict(trace=max(errors), matched=max(matched), motion=min(motion), second=min(second))

    def detune_cavity(self):
        mobility, losses, increases, reductions = [], [], [], []
        f = 261.6256
        for support in (.2, .8):
            for volume in (.64, .5, .8):
                box = AirChamber(volume*.001, .0006, .02).resonance(343., 1.5)
                pair = ResonatorPair(support, .02*tau*box, .006*pi*f, box-f)
                value = abs(self.response.mobility(pair, .02))
                early, late = (self.response.free(pair, t)[1] for t in (.5, 1.5))
                rate = np.log(abs(early/late))
                _, reference, decay = cavity_reference(volume, support)
                mobility.append(abs(value/reference-1))
                losses.append(abs(rate/decay-1))
                if volume == .64:
                    tuned, tuned_loss = value, rate
                else:
                    increases.append(value/tuned-1)
                    reductions.append(tuned_loss-rate)
        return dict(mobility=max(mobility), loss=max(losses), increase=min(increases),
                    reduction=min(reductions))

    def estimate_strike(self):
        errors, controls = [], []
        for label, low, group in tube_cases():
            errors.append(abs(1200*np.log2(self.modes.spacing(group)/label)))
            controls.append(abs(1200*np.log2(low/label)))
        return dict(labels=len(errors), spacing=max(errors), lowest=min(controls))

    def split_bell(self):
        times = np.arange(16000)/8000
        intervals, depths, balanced, rotated, weights, isolated = [], [], [], [], [], []
        for gap in (2., 4.):
            for angle in (pi/4, pi/6):
                pair = self.modes.pair(880., gap, angle, .5, times)
                other = self.modes.pair(1320., 0., 0., .5, times).sum(axis=0)
                combined = pair.sum(axis=0)+other
                isolated.append(max(abs(combined-pair.sum(axis=0)-np.exp((1j*tau*1320-.5)*times))))
                envelope = abs(combined-other)*np.exp(.5*times)
                minima = find_peaks(-envelope)[0]
                require(len(minima) >= 2, 'Unresolved beat nulls')
                intervals.extend(abs(np.diff(minima)-8000/gap))
                ratio = min(envelope)/max(envelope)
                depths.append(abs(ratio-depth(angle)))
                (balanced if angle == pi/4 else rotated).append(ratio)
                weights.append(abs(np.sum(abs(pair[:, 0])**2)-1))
        return dict(interval=max(intervals), depth_error=max(depths), balanced=max(balanced),
                    rotated=min(rotated), weight_error=max(weights), other=max(isolated))
