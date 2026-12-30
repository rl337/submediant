"""Independent DDSP oscillator observations and electric grand bridge forces."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.partial_drift import PartialEnvelope
from submediant.partial_motion import BridgePickup, PartialBank, PartialTracker, ResidualFit, StretchedPartials


DIGESTS = {
    'control.json': '50ad60b1d384055d425d89e18551feea8c254fac9721a7ada40d9c4a8418d031',
    '48.f32': 'ab5b15cfb20d2decf382ab6427d9c72c3eb1c17332dd260deea40200a3bdb5de',
    '60.f32': '385f931827023a6c0fdcee92d9c6a33455c17d8db717ab155e24c09284dcb0db',
    '79.f32': '9fc737f56d2da8f4bb54d4b85e292be6b7ed58429148bbc9d6a806d3b5bb5403',
    'piezo.f64': 'bee01d61367040bd3253c181cb1de0b5446755ae6d7b1ebd0487ae056658d610',
}


def reference(name):
    data = (Path(__file__).resolve().parents[1]/'fixtures/partials'/name).read_bytes()
    require(sha256(data).hexdigest() == DIGESTS[name], 'Changed oscillator or pickup capture')
    return data


def cases(keys):
    rows = json.loads(reference('control.json'))
    require([row[0] for row in rows] == keys, 'Changed key assignment')
    return rows


def envelopes(intensity, extra=0.):
    n = np.arange(1, 7)
    t = np.arange(16000)[:, None]/16000
    damping = 1.1+.08*n+.4*intensity
    peak = intensity**(1+.1*(n-1))/n
    return damping, peak*(-np.expm1(-t/.004))*np.exp(-t*(damping+extra))


def band(signal, low=70, high=6500):
    spectrum = np.fft.rfft(signal)
    spectrum[:low] = spectrum[high+1:] = 0.
    return np.fft.irfft(spectrum)


def rms(x):
    return np.sqrt(np.mean(x*x))


OBSERVATIONS = {
    'recover_stretch': ('keys', 'stiffness', 'first', 'held_cents', 'naive_cents'),
    'compare_bank': ('keys', 'waveform', 'level', 'improvement'),
    'separate_residual': ('partials', 'pitch', 'drift', 'decay', 'gain_error',
                          'drift_ratio', 'damping_ratio', 'retained', 'correct_rms',
                          'drift_rms', 'damping_rms', 'worst_key', 'other_decay'),
    'follow_partials': ('partials', 'pitch', 'drift', 'decay', 'gain_error',
                        'drift_ratio', 'damping_ratio', 'retained'),
    'sense_bridge': ('keys', 'fixed', 'peak_n', 'omitted'),
}


class PartialsActions:
    def __init__(self, stretch: StretchedPartials, bank: PartialBank, tracker: PartialTracker,
                 residual: ResidualFit, pickup: BridgePickup, envelope: PartialEnvelope):
        self.envelope = envelope
        self.stretch, self.bank, self.tracker = stretch, bank, tracker
        self.residual, self.pickup = residual, pickup

    def recover_stretch(self, *, keys: list):
        errors, first, upper, naive = [], [], [], []
        for _, _, b, _, measured, old, _ in cases(keys):
            estimate = self.stretch.estimate(measured[:3])
            hz = self.stretch.frequencies(measured[0], estimate, len(measured))
            errors.append(abs(estimate-b))
            first.append(abs(hz[0]-measured[0]))
            upper.append(max(abs(1200*np.log2(hz[3:]/measured[3:]))))
            naive.append(old)
        return dict(keys=len(keys), stiffness=max(errors), first=float(max(first)),
                    held_cents=float(max(upper)), naive_cents=min(naive))

    def compare_bank(self, *, keys: list):
        errors, levels, ratios = [], [], []
        for key, v, b, drift, measured, _, old in cases(keys):
            host = np.frombuffer(reference(f'{key}.f32'), '<f4').astype(float)
            _, amp = envelopes(v)
            value = self.bank.render(measured[0], b, drift, amp, 16000)
            errors.append(rms(value-host)/rms(host))
            levels.append(abs(rms(value)/rms(host)-1))
            ratios.append(old/max(errors[-1], 1e-15))
        return dict(keys=len(keys), waveform=float(max(errors)), level=float(max(levels)),
                    improvement=float(min(ratios)))

    def separate_residual(self, *, keys: list, seeds: list, noise_rms: list):
        return self._residual(cases(keys), seeds, noise_rms, moving=False)

    def follow_partials(self, *, keys: list, seeds: list, noise_rms: list):
        rows = cases(keys) + [(53, .42, .0005, 4, None, None, None),
                              (71, .71, .0009, -4, None, None, None)]
        result = self._residual(rows, seeds, noise_rms, moving=True)
        return {field: result[field] for field in OBSERVATIONS['follow_partials']}

    def _residual(self, rows, seeds, noise_rms, moving):
        keys = [row[0] for row in rows]
        pitch, drift_errors, decay, gain, retained, fits = [], [], [], [], [], []
        for row, seed, level in zip(rows, seeds, noise_rms, strict=True):
            key, v, b, drift, measured, _, _ = row
            nominal = 440*2**((key-69)/12)
            damping, amp = envelopes(v)
            if measured is None:
                # Closed sum of an exponential frequency sweep, independent of PartialBank.
                n = np.arange(1, 7)
                ratio = 2**(drift/(1200*16000))
                frames = (np.arange(16000)+1)[:, None]
                frequencies = nominal*n*np.sqrt(1+b*n*n)
                cycles = frequencies*np.expm1(frames*np.log(ratio))/(ratio-1)/16000
                clean = band((np.cos(2*np.pi*cycles)*amp).sum(axis=1))
                measured = frequencies
            else:
                clean = band(np.frombuffer(reference(f'{key}.f32'), '<f4').astype(float))
            white = np.random.default_rng(seed).standard_normal(16000)
            basis = np.stack((band(white, 70, 1999), .5*band(white, 2000, 6500)))
            basis *= level/rms(basis.sum(axis=0))
            target = clean + basis.sum(axis=0)
            gains, _ = self.residual.project(target, clean, basis)
            gain.append(max(abs(gains-1)))
            centers = np.linspace(.1, .9, 81)
            tracks = self.tracker.measure(target, 16000, nominal, 6, centers, .128)
            estimates = [track.decay_per_second for track in tracks]
            if moving:
                levels = self.envelope.harmonics(target, 16000, nominal, 6, centers, .128)
                estimates = -np.polyfit(centers, np.log(np.array(levels).T), 1)[0]
            pitch.append(abs(1200*np.log2(tracks[0].initial_hz/measured[0])))
            for track, estimate, rate in zip(tracks, estimates, damping, strict=True):
                drift_errors.append(abs(track.cents_per_second-drift))
                decay.append(abs(estimate-rate))
            errors = []
            for index, (slope, envelope) in enumerate(((drift, amp), (0., amp),
                                                      (drift, envelopes(v, .75)[1]))):
                signal = band(self.bank.render(measured[0], b, slope, envelope, 16000))
                _, fitted = self.residual.project(target, signal, basis)
                errors.append(rms(target-fitted))
                if index:
                    retained.append(errors[-1]/rms(target-signal))
            fits.append(errors)
        correct, fixed, damped = np.array(fits).T
        worst = int(np.argmax(decay))//6
        others = np.delete(np.array(decay).reshape(len(keys), 6), worst, axis=0)
        return dict(partials=len(decay), worst_key=keys[worst], other_decay=float(others.max()),
                    pitch=float(max(pitch)), drift=float(max(drift_errors)),
                    decay=float(max(decay)), gain_error=float(max(gain)),
                    drift_ratio=float(min(fixed/correct)), damping_ratio=float(min(damped/correct)),
                    retained=float(min(retained)), correct_rms=float(max(correct)),
                    drift_rms=float(min(fixed)), damping_rms=float(min(damped)))

    def sense_bridge(self, *, sensitivities: list):
        traces = np.frombuffer(reference('piezo.f64'), '<f8').reshape(2, 3, 512, 4)
        errors, omitted, fixed = [], [], []
        for trials in traces:
            for sample, sensitivity in zip(trials, sensitivities, strict=True):
                vertical, horizontal, axial, target = sample.T
                observed = self.pickup.force(vertical, horizontal, axial, sensitivity)
                errors.append(max(abs(observed-target)))
                fixed.append(np.array_equal(trials[0, :, :3], sample[:, :3]))
            omitted.append(rms(trials[-1, :, 3]-trials[0, :, 3])/rms(trials[-1, :, 3]))
        return dict(keys=len(traces), fixed=all(fixed), peak_n=float(max(errors)),
                    omitted=float(min(omitted)))
