"""Separate direct felt impulses from motion carried by the piano support."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from submediant.component_model import RATE, require
from submediant.luthier_bridge import BridgeSolver
from submediant.piano_hammer import PianoHammer
from submediant.winding_scale import BrokenScale, WireJacket, WindingSolver
from submediant.unison_work import HammerFace, UnisonContact, UnisonMount, WireBank


OBSERVATIONS = {
    "span_scale": ("cases", "length", "mass", "pitch", "jump", "smooth", "peaks", "sound"),
    "move_jacket": ("cases", "cents", "shift", "uniform", "peaks", "sound"),
    'shift_wire': ('contacted', 'spread', 'skipped', 'receiver', 'balance', 'disconnected',
                   'impulse_error', 'momentum'),
    'restrike_course': ('opposite', 'pairs', 'resolved', 'error', 'ratio', 'momentum',
                        'relative', 'reference_change'),
    'trace_support': ('cases', 'decay_error', 'work_error', 'gain', 'silent', 'received',
                      'rate_shift', 'work_shift', 'grid_ratio'),
}


def controls():
    raw = (Path(__file__).resolve().parents[1]/'fixtures/unison/controls.json').read_bytes()
    require(sha256(raw).hexdigest() ==
            '2babb87c69efa8ccea2ca4c30cc5e007620624bdc2dff4be4bf96a531ae652b5',
            'Changed unison references')
    return json.loads(raw)


def face(shifted):
    return HammerFace((None if shifted else .001, .001015, .001030), 2.)


def audit(hz, result, row):
    require(np.isfinite(result.impulse_ns).all() and min(result.impulse_ns) >= 0
            and result.exit_m_s < 0, 'Invalid hammer separation')
    mass = PianoHammer().effective_parameters(hz)[0]
    return (max(abs(result.impulse_ns-row['impulse'])),
            abs(result.impulse_ns.sum()-mass*(2.-result.exit_m_s)))


class UnisonActions:
    def __init__(self, mount: UnisonMount, contact: UnisonContact, bridge: BridgeSolver,
                 winding: WindingSolver):
        self.winding = winding
        self.mount, self.contact, self.bridge = mount, contact, bridge

    def _body(self, hz, *, extra='none', grid=0, disconnected=False):
        def frequencies(f):
            return (.998*f, f, 1.002*f)
        layers = ()
        if extra == 'lateral':
            layers = (WireBank(frequencies(1.01*hz), .003, 2., 270.),)
        elif extra == 'duplex':
            layers = (WireBank(frequencies(3.7*hz), .001, 8., 600.),)
        speaking = WireBank(frequencies(hz), .003, 3., 0. if disconnected else 900.)
        return self.mount.assemble(speaking, (.36, .39, .42), WireBank((207., 331.), .020, 0., 0.),
                                   layers=layers, intervals=grid, support_losses=(30., 50.))

    def shift_wire(self, *, hz: int):
        groups = controls()['contacts']
        full, = [r[0] for r in groups if r[0]['hz'] == hz and not r[0]['shift']]
        shifted, isolated = [r[0] for r in groups if r[0]['shift']]
        results, errors, ranges = [], [], []
        for row in (full, shifted, isolated):
            body = self._body(hz, disconnected=row['unlinked'])
            result = self.contact.strike(body, np.zeros(10), PianoHammer(), hz, face(row['shift']), 192)
            results.append(result)
            errors.append(audit(hz, result, row))
            ranges.append(np.ptp(result.impulse_ns[int(row['shift']):]))
        main, omit, off = results
        work = omit.support_j[0]
        energy = body.speaking_energy(omit.state)[0]
        return dict(contacted=int(sum(np.count_nonzero(r.impulse_ns) for r in results)),
                    spread=float(min(ranges)), skipped=float(max(omit.impulse_ns[0], off.impulse_ns[0])),
                    receiver=float(work), balance=float(max(abs(energy+omit.lost_j[0]-work),
                                                           abs(work-shifted['work']))),
                    disconnected=float(body.speaking_energy(off.state)[0]),
                    impulse_error=float(max(x for x, _ in errors)), momentum=float(max(y for _, y in errors)))

    def restrike_course(self, *, pitches_hz: list):
        data = controls()
        errors, ratios, relative, signs, resolved = [], [], [], [], []
        for hz in pitches_hz:
            first, positive, negative = next(g for g in data['contacts'] if g[0]['hz'] == hz)
            body = self._body(hz)
            def strike(state):
                return self.contact.strike(body, state, PianoHammer(), hz, face(False), 192)
            reset = strike(np.zeros(10))
            errors.append(audit(hz, reset, first))
            count = 0
            for row in (positive, negative):
                state = self.contact.release(body, reset.state, row['frame']-192)
                signs.append(state[5:8].mean()*row['speed'] > 0)
                impact = strike(state)
                errors.append(audit(hz, impact, row))
                goal = sum(row['impulse'])
                delta = abs(impact.impulse_ns.sum()-goal)
                old = abs(reset.impulse_ns.sum()-goal)
                if old > 1e-6:
                    count += 1
                    ratios.append(delta/old)
                relative.append(delta/goal)
            resolved.append(count)
        return dict(pairs=len(signs), opposite=all(signs), resolved=min(resolved),
                    error=float(max(x for x, _ in errors)), ratio=float(max(ratios, default=1.)),
                    relative=float(max(relative)), momentum=float(max(y for _, y in errors)),
                    reference_change=data['change'])

    def trace_support(self, *, hz: int):
        errors, gains, measured = [], [], []
        for row in controls()['support']:
            body = self._body(hz, extra=row['extra'], grid=row['grid'], disconnected=row['disconnected'])
            step = self.bridge.compile(body.system)
            n = len(body.system.mass)
            path = np.zeros((9601, 2*n))
            path[0, n+1] = 1.
            for i in range(9600):
                path[i+1] = step.transition @ path[i]
            e = body.speaking_energy(path).sum(axis=1)
            rate = np.log(e[2400:2880].mean()/e[9120:9600].mean())/.28
            work = np.trapezoid(body.receiver_power(path)[:, 0], dx=1/RATE)
            q, v = np.split(path, 2, axis=1)
            total = ((q @ body.system.stiffness)*q+(v @ body.system.mass)*v).sum(axis=1)/2
            gains.append(np.diff(total).max())
            measured.append([rate, work])
            errors.append([abs(rate-row['decay']), abs(work-row['work'])])
        delta = abs(np.array(measured[1:-1])-measured[0])
        return dict(cases=len(measured), decay_error=float(np.max(errors, axis=0)[0]),
                    work_error=float(np.max(errors, axis=0)[1]), gain=float(max(gains)),
                    silent=float(abs(measured[-1][1])), received=float(min(x[1] for x in measured[:-1])),
                    rate_shift=float(min(delta[:3, 0])), work_shift=float(min(delta[:3, 1])),
                    grid_ratio=float(max(delta[-1]/delta[-2])) if np.all(delta[-2]) else 1.)

    def span_scale(self, *, first_plain: int):
        scale = BrokenScale(first_plain, ((24, 2.007), (26, 1.975), (29, 1.91), (33, 1.76),
                                         (36, 1.6), (40, 1.378)), .0494, 1.91)
        errors, sound, counts = [], [], []
        lengths = {}
        for key, f0, b, tension, length, mass, reference, _, peaks in samples()['keys']:
            predicted = scale.length_m(key)
            lengths[key] = length
            line_mass, modes = self.winding.uniform(predicted, tension, f0, b, 16)
            errors.append([abs(predicted-length), abs(line_mass/mass-1), max(cents(modes, reference))])
            n, delta = compare_audio(modes, peaks)
            counts.append(n)
            sound.append(delta)
        smooth = np.interp([40, 41], [39, 42], [lengths[39], lengths[42]])
        return dict(cases=len(sound), length=float(max(x[0] for x in errors)),
                    mass=float(max(x[1] for x in errors)), pitch=float(max(x[2] for x in errors)),
                    jump=scale.length_m(41)-scale.length_m(40),
                    smooth=float(min(abs(smooth-[lengths[40], lengths[41]]))),
                    peaks=min(counts), sound=float(max(sound)))

    def move_jacket(self, *, terms: int, partials: list):
        idx = np.asarray(partials)-1
        shifts, uniform, errors, sound, counts = [], [], [], [], []
        original = {}
        for key, f, b, length, a, d, r, c, modes, _, peaks in samples()['wires']:
            result = self.winding.ratios(WireJacket(length, a, d, r, c), b, 24, terms, 16)
            errors.append(max(cents(result[idx], np.array(modes)[idx])))
            if key in original:
                shifts.append(max(cents(result[idx], original[key][idx])))
                n = idx+1
                uniform.append(max(cents(np.array(modes)[idx], n*np.sqrt((1+b*n**2)/(1+b)))))
            else:
                original[key] = result
            n, delta = compare_audio(f*result, peaks)
            counts.append(n)
            sound.append(delta)
        require(len(shifts) == len(original) == 3, 'Expected paired winding setbacks')
        return dict(cases=len(errors), cents=float(max(errors)), shift=float(min(shifts)),
                    uniform=float(max(uniform)), peaks=min(counts), sound=float(max(sound)))


def samples():
    raw = (Path(__file__).resolve().parents[1]/'fixtures/unison/hosts.json').read_bytes()
    require(sha256(raw).hexdigest() ==
            '9b1b371e1b776a7e0302be1a39eb0bd2e405896b5312293950d5d8ed239f392f',
            'Changed piano sample observations')
    return json.loads(raw)


def cents(actual, reference):
    return abs(1200*np.log2(actual/reference))


def compare_audio(modes, peaks):
    errors = [cents(m, p) for m, p in zip(modes, peaks) if p is not None]
    require(len(errors) >= 4, 'Missing sounding partials')
    return len(errors), np.median(errors)
