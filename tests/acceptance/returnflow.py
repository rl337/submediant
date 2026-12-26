"""Compare directional pressure estimates against known pulses and live face probes."""
from itertools import product

import numpy as np

from submediant.component_model import require
from submediant.pressure_analysis import CurvatureSeparator
from submediant.wind_feedback import WaveSeparator

from .captures import capture
from .pressure import score_pulse


def harmonic(signal, hz, offset_ticks):
    phase = (np.arange(len(signal))+offset_ticks)*2*np.pi*hz/48000
    basis = np.column_stack((np.cos(phase), np.sin(phase)))
    a, b = np.linalg.lstsq(basis, signal, rcond=None)[0]
    return complex(a, -b)


OBSERVATIONS = {
    'separate_pulses': ('cases', 'improvements', 'worst_pa', 'shift', 'reversed_pa'),
    'face_projection': ('cases', 'margin', 'balance_pa', 'work_error', 'positive',
                        'phase_error', 'misses', 'relative_error'),
}


class ReturnflowActions:
    def __init__(self, separator: CurvatureSeparator, baseline: WaveSeparator):
        self.separator, self.baseline = separator, baseline

    def separate_pulses(self, *, widths: list):
        errors = []
        improvements = 0
        for width in widths:
            cases = [(width, a, b) for a, b in ((1, 0), (1, .75), (1, -1), (0, 1))]
            prior = [score_pulse(self.baseline, *c)[0] for c in cases]
            trial = [score_pulse(self.separator, *c) for c in cases]
            improvements += max(t[0] for t in trial) < max(prior)
            errors.extend(trial)
        peak, shift, reversed_pa = zip(*errors)
        return dict(cases=len(errors), improvements=improvements, worst_pa=max(peak),
                    shift=max(shift), reversed_pa=min(reversed_pa))

    def face_projection(self, *, aims_um: list, seeds: list, ramps_ms: list, hz: float):
        prior = [r for r in capture('xa20') if r[3] == 6]
        margins, balances, works, phases, relative = [], [], [], [], []
        positive = 0
        for key, row, old in zip(product(aims_um, seeds, ramps_ms), capture('re32'), prior, strict=True):
            require(list(key) == row[:3] == old[:3] and row[5:] == old[6:], 'Changed onset scans')
            margins.append(min(scan[0][1] for scan in row[5:])-288)
            z = 1.18*349.5/row[3]
            raw = np.asarray(row[4])
            require(raw.shape == (288, 3), 'Incomplete prefix')
            p = np.vstack(([0., 0.], raw[:, :2]))
            q = raw[:, 2]
            waves = self.separator.separate(p, q, z)
            out, back = waves.outgoing_pa, waves.incoming_pa
            # Independently apply the four pressure taps to the original probe.
            mean = p.mean(axis=1)
            second = np.convolve(mean, [1.5, -3.5, 2.5, -.5])[1:len(mean)]
            expected = .5*(mean[1:]+mean[:-1]) - (1+.975**-2)*second/8
            balances.append(float(max(abs(out+back-expected).max(), abs(out-back-z*q).max())))
            work = float(expected @ q)
            energy = float((out @ out - back @ back)/z)
            positive += work > 0 and energy > 0
            works.append(abs(energy-work)/abs(work))
            pressure = harmonic(mean, hz, -.5)
            flow = z*harmonic(q, hz, 0)
            incoming, outgoing = harmonic(back, hz, 0), harmonic(out, hz, 0)
            require(min(map(abs, (pressure-flow, pressure+flow, incoming, outgoing))) > 1e-12,
                    'Unresolved phase')
            phases.append(float(abs(np.angle(incoming/(pressure-flow)))))
            relative.append(float(abs(np.angle(incoming*(pressure+flow)/(outgoing*(pressure-flow))))))
        return dict(cases=len(prior), margin=min(margins), balance_pa=max(balances),
                    work_error=max(works), positive=positive, phase_error=max(phases),
                    misses=sum(x > .05 for x in phases), relative_error=max(relative))
