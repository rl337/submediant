"""Direction and timing controls on a common measurement interval."""
from itertools import product

import numpy as np

from submediant.component_model import require
from submediant.pressure_analysis import CarrierPressure, CurvatureSeparator
from .captures import capture
from .returnflow import harmonic


def growing(rate, phase):
    def field(t, x):
        u, v = t-x, t+x
        return (np.exp(rate*(u-287)/48000)*np.cos(2*np.pi*1310*u/48000),
                .3*np.exp(rate*(v-287)/48000)*np.cos(2*np.pi*1310*v/48000+phase))

    a, b = field(np.arange(288), 0)
    pairs = np.column_stack([sum(field(np.arange(289)-.5, x)) for x in (-.5/.975, .5/.975)])
    return pairs, a-b, harmonic(b, 1310, 0)


OBSERVATIONS = {
    'align_carrier': ('cases', 'zero', 'peak', 'held', 'prior'),
    'verify_direction': ('cases', 'margin', 'work', 'balance', 'positive', 'absolute', 'relative'),
}


class FaceClockActions:
    def __init__(self, carrier: CarrierPressure, separator: CurvatureSeparator):
        self.carrier, self.separator = carrier, separator

    def align_carrier(self, *, rates: list, held: list):
        errors, reserve, prior, zero = [], [], [], []
        for rate, phase in product(rates+held, (.4, 1.8, -1.2)):
            pairs, flow, target = growing(rate, phase)
            pressure = self.carrier.align(pairs, 1310, 48000, .975)
            estimate = harmonic(pressure-flow, 1310, 0)
            errors.append(abs(np.angle(estimate/target)))
            if not rate:
                zero.append(errors[-1])
            if rate in held:
                old = harmonic(pairs.mean(axis=1), 1310, -.5)-harmonic(flow, 1310, 0)
                prior.append(abs(np.angle(old/target)))
                reserve.append(errors[-1])
        return dict(cases=len(errors), zero=float(max(zero)), peak=float(max(errors)),
                    held=float(max(reserve)), prior=float(max(prior)))

    def verify_direction(self, *, seeds: list, ramps_ms: list):
        rows = capture('re32')
        for row, old in zip(rows, (r for r in capture('xa20') if r[3] == 6), strict=True):
            require(row[:3] == old[:3] and row[5:] == old[6:], 'Changed attack')
        fresh = capture('re39')
        require([tuple(r[:3]) for r in fresh] == list(product([0, 100], seeds, ramps_ms)),
                'Unexpected held attacks')
        margins, works, balances, absolute, relative = [], [], [], [], []
        positive = 0
        for row in rows+fresh:
            margins.append(min(scan[0][1] for scan in row[5:])-288)
            z = 1.18*349.5/row[3]
            raw = np.array(row[4])
            require(raw.shape == (288, 3), 'Incomplete attack')
            p = np.vstack(([0., 0.], raw[:, :2]))
            flow = raw[:, 2]
            waves = self.separator.separate(p, flow, z)
            out, back = waves.outgoing_pa, waves.incoming_pa
            mean = p.mean(axis=1)
            second = np.convolve(mean, [1.5, -3.5, 2.5, -.5])[1:len(mean)]
            expected = .5*(mean[1:]+mean[:-1])-(1+.975**-2)*second/8
            balances.append(max(abs(out+back-expected).max(), abs(out-back-z*flow).max()))
            work = expected @ flow
            energy = (out @ out-back @ back)/z
            positive += int(work > 0 and energy > 0)
            works.append(abs(energy-work)/abs(work))
            pressure = harmonic(self.carrier.align(p, 1310, 48000, .975), 1310, 0)
            velocity = harmonic(flow, 1310, 0)*z
            incoming, outgoing = harmonic(back, 1310, 0), harmonic(out, 1310, 0)
            require(min(map(abs, (pressure-velocity, pressure+velocity, incoming, outgoing))) > 1e-12,
                    'Unresolved direction')
            absolute.append(abs(np.angle(incoming/(pressure-velocity))))
            relative.append(abs(np.angle(incoming*(pressure+velocity)/outgoing/(pressure-velocity))))
        return dict(cases=len(margins), margin=min(margins), work=float(max(works)),
                    balance=float(max(balances)), positive=positive,
                    absolute=float(max(absolute)), relative=float(max(relative)))
