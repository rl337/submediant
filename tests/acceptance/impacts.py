"""Independent bar loading, pulse bandwidth and observable gain checks."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.bar_impact import BarMotion, BarStrike, ImpactBank
from submediant.component_model import RATE, require
from submediant.mallet_response_graph import contact_pulse


def capture():
    path = Path(__file__).resolve().parents[1]/'fixtures'/'impacts'/'reference.npz'
    require(sha256(path.read_bytes()).hexdigest() ==
            '19a06e845eb58a9f3c9a3003a429f1f3c9508ecc47316b203269ec2b3aab6ed1',
            'Changed impact capture')
    with np.load(path) as source:
        return {k: v.astype(float) for k, v in source.items()}


def relative(actual, expected):
    return np.linalg.norm(actual-expected)/np.linalg.norm(expected)


def width(force):
    normalized = force*(.01*RATE/force.sum())
    spectrum = abs(np.fft.rfft(normalized, n=RATE))
    index = np.flatnonzero(spectrum < spectrum[0]/np.sqrt(2))[0]
    return index, abs(normalized.sum()/RATE-.01)


def axis_reference(t, side, axial, released):
    rates = np.array([300., 810., 1500.])
    signals = np.cos(2*np.pi*rates[:, None]*t)*np.exp(-(2+20*released)*t)
    return signals*np.array([1., side, axial])[:, None]


def coupled_reference(t):
    # Exact equal-frequency, equal-mass pair launched on the bar alone.
    cosine = np.cos(600*np.pi*np.sqrt([[.96], [1.04]])*t)
    return np.stack((cosine.mean(axis=0), (cosine[0]-cosine[1])*.5))


OBSERVATIONS = {
    'strike_moving_bar': ('force', 'timing', 'impulse', 'spacing', 'span', 'preset_change',
                          'exponential_hz', 'prescribed_hz', 'moving_hz'),
    'isolate_bar': ('axes', 'symmetry', 'center', 'axial', 'pedal', 'tube', 'minimum_peak'),
    'strike_materials': ('waveform', 'swapped', 'energy', 'renders'),
    'recover_materials': ('gain', 'held', 'wrong'),
}


class ImpactsActions:
    def __init__(self, strike: BarStrike, motion: BarMotion, bank: ImpactBank):
        self.strike, self.motion, self.bank = strike, motion, bank

    def strike_moving_bar(self):
        source = capture()
        forces, timing, errors, raw, prescribed = [], [], [], [], []
        for speed, target, separation in zip((-.3, 0., .3), source['forces'], source['times'],
                                             strict=True):
            hit = self.strike.contact(300., .04, .01, 80000., speed, 1., RATE, 192, 16)
            forces.append(hit.samples_n)
            errors.append(relative(hit.samples_n, target))
            raw.append(hit.samples_n.sum()/RATE)
            timing.append(abs(hit.separation_s-separation)*RATE)
            prescribed.append(self.strike.prescribed(24, 2.))
        widths, residuals = zip(*(width(f) for f in [contact_pulse(.0001), prescribed[0], *forces]))
        exp_hz, sine_hz, moving_hz = widths[0], widths[1], widths[3]
        return dict(force=max(errors), timing=max(timing), impulse=max(residuals),
                    spacing=min(np.diff(sorted([exp_hz, sine_hz, moving_hz]))),
                    span=np.ptp(raw)/raw[1], preset_change=np.ptp(prescribed, axis=0).max(),
                    exponential_hz=exp_hz, prescribed_hz=sine_hz, moving_hz=moving_hz)

    def isolate_bar(self):
        t = np.arange(1201)/RATE
        errors = []

        def axes(side, axial, pedal):
            signal = self.motion.axes((300., 810., 1500.), side, axial, 2., 20., pedal, RATE, len(t))
            errors.append(abs(signal-axis_reference(t, side, axial, not pedal)).max())
            return signal

        right, left = axes(.5, 0., True), axes(-.5, 0., True)
        axial, damped = axes(.5, .25, True), axes(.5, 0., False)
        center = self.motion.pickup(right, 0., 0.)
        difference = (self.motion.pickup(right, 1., 0.)-self.motion.pickup(right, -1., 0.))/2
        tube = self.motion.pair(300., 300., .04, RATE, len(t))
        isolated = self.motion.pair(300., 300., 0., RATE, len(t))
        return dict(axes=max(errors), symmetry=max(abs(right[0]-left[0]).max(),
                    abs(right[1]+left[1]).max()), center=max(abs(center-right[0]).max(),
                    abs(difference-right[1]).max()), axial=max(abs(axial[:2]-right[:2]).max(),
                    abs(self.motion.pickup(axial, 0., 1.)-center-axial[2]).max()),
                    pedal=abs(damped[0, -1]/right[0, -1]-np.exp(-1)),
                    tube=max(abs(tube-coupled_reference(t)).max(), abs(isolated[1]).max(),
                             abs(isolated[0]-np.cos(600*np.pi*t)).max()),
                    minimum_peak=min(abs(a).max() for a in (difference, axial[2], tube[1],
                                     tube[0]-isolated[0], damped[0]-right[0])))

    def _banks(self):
        source = capture()
        for metadata, targets in zip(source['metadata'], source['traces'], strict=True):
            ratios, decays, gains = metadata
            responses = [self.bank.responses(300*ratios, .3*decays, drive, RATE)
                         for drive in source['drives']]
            yield responses, gains/gains.sum(), targets

    def strike_materials(self):
        errors, predictions, swaps = [], [], []
        for matrix, gains, targets in self._banks():
            predicted = np.array([row @ gains for row in matrix])
            predictions.append(predicted)
            errors.extend(relative(x, y) for x, y in zip(predicted, targets, strict=True))
        source = capture()
        for pred, targets in zip(predictions, source['traces'][::-1], strict=True):
            swaps.extend(relative(x, y) for x, y in zip(pred, targets, strict=True))
        return dict(waveform=max(errors), swapped=min(swaps), renders=len(errors),
                    energy=abs(np.linalg.norm(source['drives'], axis=1)-1).max())

    def recover_materials(self):
        weights, errors, wrong = [], [], []
        for (impulse, short, long, held), gains, targets in self._banks():
            train = targets[1:3].ravel()
            estimated = self.bank.fit(np.vstack((short, long)), train)
            naive = self.bank.fit(np.vstack((impulse, impulse)), train)
            weights.append(max(abs(estimated-gains)))
            errors.append(relative(held @ estimated, targets[-1]))
            wrong.append(relative(held @ naive, targets[-1]))
        return dict(gain=max(weights), held=max(errors), wrong=min(wrong))
