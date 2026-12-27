"""Observe transfer between transverse modes, strain energy and source work."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.gong_motion import HarmonicExchange, StressModes


def capture():
    path = Path(__file__).resolve().parents[1]/'fixtures/gongs/state.npy'
    require(sha256(path.read_bytes()).hexdigest() ==
            '040c8c2f64189c052e48bfd6f8b4d6ff5b35f8dc948c23e6d9ae98b2c4792db3',
            'Changed VKGong trace')
    data = np.load(path)
    require(data.shape == (10, 71, 8) and np.isfinite(data).all() and
            (data[:, :, :4] == data[:, :1, :4]).all(), 'Incomplete VKGong capture')
    return {tuple(row[0, :4]): row[:, 4:] for row in data}


def conversion(trace, field):
    x, y, vx, vy = trace.T
    lower = .5*(vx**2+(2*np.pi*100*x)**2)
    upper = .5*(vy**2+(2*np.pi*300*y)**2)
    stress = .25*(field*1e5*(x*x+.7*x*y+.75*y*y))**2
    total = lower + upper + stress
    require(min(total) > 0, 'No launch')
    return total[0], max(upper/total), max(stress/total), max(abs(total/total[0]-1))


def pair_target(amplitude, gain, times, feedback):
    phase = amplitude*gain*times
    if feedback:
        return amplitude*np.column_stack((1/np.cosh(phase), np.tanh(phase)))
    return amplitude*np.column_stack((np.ones_like(phase), phase))


OBSERVATIONS = {
    'launch_gong': ('trace_error', 'fraction_error', 'energy_step', 'transfer_step', 'growth'),
    'vary_strike': ('trace_error', 'fraction_error', 'silent', 'upper', 'stress',
                    'energy_drift', 'rate_change', 'impulse_error'),
    'fund_upper': ('amplitude_error', 'drift', 'conversion', 'artificial', 'disconnected'),
}


def compare(trace, target, field):
    scales = np.linalg.norm(target, axis=0)
    size = np.linalg.norm(trace-target, axis=0)
    error = max(size/np.where(scales == 0, 1., scales))
    fraction = abs(conversion(trace, field)[1]-conversion(target, field)[1])
    return error, fraction


class GongsActions:
    def __init__(self, bending: StressModes, pair: HarmonicExchange):
        self.bending, self.pair = bending, pair

    def _strike(self, rate, duration, field, impulse):
        stress = field*1e5*np.array([[[1., .35], [.35, .75]]])
        drive = np.zeros((round(.041*rate), 2))
        pulse = self.bending.strike(duration, rate, impulse)
        drive[:len(pulse), 0] = pulse
        result = self.bending.advance([100., 300.], stress, drive, rate)
        indices = np.arange(10, 81)*(rate//2000)
        trace = np.column_stack((result.displacement[indices], result.velocity[indices]))
        return trace, abs(sum(pulse)/rate-impulse)

    def launch_gong(self, *, impulses: list):
        reference = capture()
        rows, errors = [], []
        for impulse in impulses:
            case = 48000, .001, 1, impulse
            trace, _ = self._strike(*case)
            rows.append(conversion(trace, 1))
            errors.append(compare(trace, reference[case], 1))
        energy, fraction, _, _ = zip(*rows)
        velocity, share = zip(*errors)
        return dict(trace_error=max(velocity), fraction_error=max(share),
                    energy_step=min(np.diff(energy)), transfer_step=min(np.diff(fraction)),
                    growth=fraction[-1]/fraction[0])

    def vary_strike(self, *, durations_ms: list):
        reference = capture()
        errors, leakage, conversions, strain, drift, rates, impulses = [], [], [], [], [], [], []
        for duration in durations_ms:
            fractions = []
            for rate in (24000, 48000):
                for field in (0, 1):
                    case = rate, duration/1000, field, 1.5
                    trace, impulse = self._strike(*case)
                    errors.append(compare(trace, reference[case], field))
                    impulses.append(impulse)
                    _, fraction, stored, deviation = conversion(trace, field)
                    drift.append(deviation)
                    if field:
                        fractions.append(fraction)
                        conversions.append(fraction)
                        strain.append(stored)
                    else:
                        leakage.append(abs(trace[:, [1, 3]]).max())
            rates.append(abs(fractions[0]/fractions[1]-1))
        state, share = zip(*errors)
        return dict(trace_error=max(state), fraction_error=max(share), silent=max(leakage),
                    upper=min(conversions), stress=min(strain), energy_drift=max(drift),
                    rate_change=max(rates), impulse_error=max(impulses))

    def fund_upper(self, *, amplitudes: list):
        errors, drift, transfer, artificial, off = [], [], [], [], []
        for initial in amplitudes:
            for gain, reciprocal in ((15., True), (15., False), (0., True)):
                actual = self.pair.trace(initial, gain, reciprocal, .001, 81)
                target = pair_target(initial, gain, np.arange(81)*.001, reciprocal)
                errors.append(abs(actual-target).max())
                energy = (actual/initial)**2
                total = energy.sum(axis=1)
                if reciprocal:
                    drift.append(max(abs(total-1)))
                    if gain:
                        transfer.append(energy[-1, 1])
                    else:
                        off.append(max(energy[:, 1]))
                else:
                    artificial.append(total[-1]-1)
        return dict(amplitude_error=max(errors), drift=max(drift), conversion=min(transfer),
                    artificial=min(artificial), disconnected=max(off))
