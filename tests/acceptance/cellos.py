"""Measure delay routing, release, bridge instability and fingertip leakage."""
from hashlib import sha256
import json
from pathlib import Path
from math import tau

import numpy as np
from scipy.signal import find_peaks

from submediant.cello_motion import BowedLoop, BridgeEnvelope, FingerPad, MovingTap, SplitCourse
from submediant.component_model import require


def travel(period, depth, ticks):
    return period*2**(-depth*np.sin(tau*5*np.arange(ticks)/48000)/1200)


def phase_errors(output, delay, period):
    scale = tau/period
    measured = np.unwrap(np.angle(output))
    actual = np.arange(len(output))-measured/scale
    actual += period*round((delay[0]-actual[0])/period)
    return (max(abs(actual-delay)), max(abs(np.diff(actual-delay)))*48000/period)


def level(x):
    return float(np.sqrt(np.mean(np.asarray(x)**2)))


def bursts(trace):
    envelope = abs(trace[..., 1000:])
    counts = [len(find_peaks(a, prominence=.2)[0]) for a in envelope]
    return dict(span=np.ptp(envelope, axis=-1).tolist(), counts=counts)


def transmission(incident, behind):
    return dict(loss=float(20*np.log10(level(incident[:1920])/level(incident[-1920:]))),
                ratio=(level(behind)/level(incident))**2)


def controls():
    raw = (Path(__file__).resolve().parents[1]/'fixtures/cellos/reference.json').read_bytes()
    require(sha256(raw).hexdigest() == '78915d87620d8dd32a0f948f246523b9ceaf43fe51c79715d93e8cc002b05730',
            'Changed bridge or fingertip reference')
    return json.loads(raw)


OBSERVATIONS = {
    'route_vibrato': ('tap', 'frequency', 'fixed_tap', 'fixed_frequency'),
    'lift_cello': ('lift_n', 'tail_error', 'tail_rms', 'work_mj', 'change'),
    'sweep_bridge': ('span_error', 'count_error', 'peak_offset', 'minimum_span', 'maximum_span',
                     'bursts', 'isolated'),
    'stop_vibrato': ('loss_error', 'ratio_error', 'extra_db', 'transmitted', 'rigid'),
}


class CellosActions:
    def __init__(self, tap: MovingTap, loop: BowedLoop, bridge: BridgeEnvelope, course: SplitCourse):
        self.tap, self.loop, self.bridge, self.course = tap, loop, bridge, course

    def route_vibrato(self):
        rows = []
        for period in (320, 240):
            delay = travel(period, 30, 48000)
            tone = np.exp(1j*tau*np.arange(-400, 48000)/period)
            signal = self.tap.sample(tone[:400], tone[400:], delay)
            fixed = tone[400-period:-period]
            rows.append((*phase_errors(signal, delay, period), *phase_errors(fixed, delay, period)))
        tap, freq, stale, flat = zip(*rows)
        return dict(tap=max(tap), frequency=max(freq), fixed_tap=min(stale), fixed_frequency=min(flat))

    def lift_cello(self):
        rows = []
        for period in (240, 320):
            seed = .15*np.sin(tau*np.arange(period)/period)
            expected = (.98**np.arange(1, 11)[:, None]*seed).ravel()
            speeds = np.full(period*10, .2)
            free, lifted = self.loop.drive(seed, .98, 1., .5, speeds, np.zeros(period*10))
            active, force = self.loop.drive(seed, .98, 1., .5, speeds, np.full(period*10, .1))
            rows.append((max(abs(lifted)), max(abs(free-expected)), level(free[-period:]),
                         np.dot(force, speeds)/48, level(active-free)/level(free)))
        lift, error, tail, work, change = zip(*rows)
        return dict(lift_n=max(lift), tail_error=max(error), tail_rms=min(tail),
                    work_mj=min(work), change=min(change))

    def sweep_bridge(self):
        pitches = np.linspace(155.1, 215.1, 13)
        target = controls()['bridge']
        errors, count_errors, spans, offsets, counts, isolated = [], [], [], [], [], []
        for j, center in enumerate((175.1, 195.1)):
            for i, coupling in enumerate((0., 60.)):
                trace = self.bridge.trace(pitches, center, 13.4, coupling, 70., (1., .0001), 1000, 2000)
                measured = bursts(trace)
                reference = target[2*j+i]
                errors.append(abs(np.subtract(measured['span'], reference['span'])).max())
                count_errors.append(abs(np.subtract(measured['counts'], reference['counts'])).max())
                if coupling:
                    spans.append(measured['span'][np.argmin(abs(pitches-center))])
                    offsets.append(abs(pitches[np.argmax(measured['span'])]-center))
                    counts.append(max(measured['counts']))
                else:
                    isolated.append(max(measured['counts']))
        return dict(span_error=max(errors), count_error=max(count_errors), peak_offset=max(offsets),
                    minimum_span=min(spans), maximum_span=max(spans), bursts=max(counts),
                    isolated=max(isolated))

    def stop_vibrato(self):
        target = controls()['stop']
        losses, ratios, excess, leak, rigid = [], [], [], [], []
        delays = travel(240, 20, 9600)
        for j, mode in enumerate((5, 8)):
            initial = np.sin(tau*mode*np.arange(-336, 0)/240)
            rows = []
            for i, pad in enumerate((None, FingerPad(50000., 10.))):
                observed = transmission(*self.course.scatter(initial, delays, 336, .999, 1., 48000, pad))
                reference = target[2*j+i]
                losses.append(abs(observed['loss']-reference['loss']))
                ratios.append(abs(observed['ratio']-reference['ratio']))
                rows.append(observed)
            excess.append(rows[1]['loss']-rows[0]['loss'])
            leak.append(rows[1]['ratio'])
            rigid.append(rows[0]['ratio'])
        return dict(loss_error=max(losses), ratio_error=max(ratios), extra_db=min(excess),
                    transmitted=min(leak), rigid=max(rigid))
