"""Replay transfer from spectral moments, optionally remeasuring private audio."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path

import numpy as np
from scipy.fft import dct
from scipy.io import wavfile

from submediant.component_model import RATE, require
from submediant.filter_transfer import FilterTransfer, SpectrumPair
from submediant.reference_provenance import CapturePreparation, ReferenceLedger
from submediant.spectral_energy import BandEnergyAnalyzer

from .reference import ReferenceSessions


OBSERVATIONS = {
    'filter_probe': ('frames', 'fixed_error', 'tap_error', 'smooth_error', 'change'),
    'filter_scores': ('events', 'anchors', 'passed', 'wrong_labels', 'regressions',
                      'shape_error', 'magnitude_error', 'different_sources'),
}

FIXTURE = Path(__file__).resolve().parents[1]/'fixtures/filters/observations.json'


def checked(raw, digest):
    require(sha256(raw).hexdigest() == digest, 'Changed evidence')
    return raw


class FiltersActions:
    def __init__(self, transfer: FilterTransfer, sessions: ReferenceSessions,
                 energy: BandEnergyAnalyzer, ledger: ReferenceLedger, preparation: CapturePreparation):
        self.transfer, self.sessions, self.energy = transfer, sessions, energy
        self.ledger, self.preparation = ledger, preparation

    def _normalized(self, signal, rate=RATE):
        require(signal.shape == (rate,), 'Invalid reference support')
        pcm = self.preparation.pcm(signal, rate, RATE, .75)
        stream = BytesIO()
        wavfile.write(stream, RATE, pcm)
        return stream.getvalue()

    def filter_probe(self, *, delay: int, fft_size: int):
        # Two symmetric echo pairs have a known real response after centering.
        taps = np.zeros(2*delay+1)
        taps[delay] = 1.
        omega = 2*np.pi*np.arange(fft_size//2+1)/fft_size
        response = np.ones_like(omega)
        for lag, coefficient in ((24, .2), (250, .1)):
            taps[delay-lag] = taps[delay+lag] = coefficient
            response += 2*coefficient*np.cos(omega*lag)
        db = 20*np.log10(response)
        windows = np.lib.stride_tricks.sliding_window_view(np.pad(db, 20, mode='symmetric'), 41)
        median = np.median(windows, axis=1)
        kernel = np.exp(-.5*(np.arange(-32, 33)/8.)**2)
        expected = np.convolve(np.pad(median, 32, mode='symmetric'), kernel/kernel.sum(), 'valid')
        lags = dct(10**(expected/20), type=1)/fft_size
        target = lags[abs(np.arange(-delay, delay+1))]
        # Include impulses at the endpoints to expose lost or shifted tails.
        pulse = np.zeros(fft_size)
        pulse[[0, fft_size//2, -1]] = [1., -.5, .75]
        before = np.convolve(pulse, taps, 'same')
        after = np.convolve(pulse, target, 'same')
        fixed = self.transfer.apply(pulse.copy(), taps.copy())
        smooth = self.transfer.smooth(taps.copy(), fft_size)
        result = self.transfer.apply(pulse.copy(), smooth.copy())
        require(fixed.shape == result.shape == pulse.shape and smooth.shape == taps.shape,
                'Lost filter support')
        return dict(frames=len(result), fixed_error=np.max(abs(fixed-before)),
                    tap_error=np.max(abs(smooth-target)), smooth_error=np.max(abs(result-after)),
                    change=np.max(abs(result-fixed)))

    def filter_scores(self, *, family: str, smooth: bool, controls: list, passing: list,
                      relative_limit: float, absolute_limit: float):
        # Each row contains reference power, candidate power and their magnitude
        # inner product. The independent scores are from the pinned Luthier reports.
        data = json.loads(self.ledger.read(FIXTURE,
                          '3e070e01352eb0ca60ddf2996e2dd04a0d2319b28d6d3f1ae2d359ecebea57e4'))
        group = data['families'][family]
        rows = group['fresh' if smooth else 'held']
        anchor = group['held'][0]
        require(anchor['fixed']['audio'] == group['anchor'], 'Calibration replay mismatch')
        require(len(rows) > 1 and [Path(row['name']).stem for row in rows] == controls
                and len(set(controls)) == len(rows) and set(passing) <= set(controls),
                'Changed transfer controls')
        session = self.sessions.open()
        render = {'piano': session.strike, 'pluck': session.pluck,
                  'bow': session.stroke, 'surface': session.surface}[family]
        dry_audio = [render(**row['parameters']).copy() for row in rows]
        dry_pcm = [self._normalized(audio) for audio in dry_audio]
        require(len(set(dry_pcm)) == len(rows), 'Collapsed native controls')
        for row, wav in zip(rows, dry_pcm, strict=True):
            require(np.isclose(self._power(wav).sum(), row['dry']['power'], rtol=1e-5, atol=0.),
                    'Changed native power')
        root = os.environ.get('SUBMEDIANT_REFERENCE_ROOT')
        if root is not None:
            require(bool(root), 'Empty private capture root')
            self._remeasure(Path(root), data, family, smooth, rows, dry_audio)

        errors, labels = [], []
        regressions = passed = 0
        for i, row in enumerate(rows):
            shapes = []
            for kind in (('dry', 'fixed', 'smooth') if smooth else ('dry', 'fixed')):
                score = row[kind]
                pair = SpectrumPair(row['power'], score['power'], score['overlap'])
                shape, magnitude = self.transfer.errors(pair)
                errors.append((abs(shape-score['shape']), abs(magnitude-score['magnitude'])))
                shapes.append(shape)
            limit = absolute_limit if absolute_limit else relative_limit*shapes[0]
            if smooth:
                limit = min(limit, shapes[1])
            accepted = shapes[-1] <= limit
            labels.append(accepted != (controls[i] in passing))
            if i == 0 and not smooth:
                require(accepted, 'Failed development anchor')
            else:
                passed += int(accepted)
                regressions += int(shapes[-1] > shapes[-2])
        shape, magnitude = np.max(errors, axis=0)
        unique = len({r['source'] for r in rows}) == len({r['target'] for r in rows}) == len(rows)
        return dict(events=len(rows), anchors=int(not smooth), passed=passed,
                    wrong_labels=sum(labels), regressions=regressions,
                    shape_error=shape, magnitude_error=magnitude, different_sources=unique)

    def _power(self, wav):
        samples = wavfile.read(BytesIO(wav))[1].astype(float)/32768
        return self.energy.analyze_samples(samples, sample_rate=RATE).mean_power_spectrum

    def _remeasure(self, root, data, family, smooth, rows, dry_audio):
        """With explicit access require the original capture pairs and native PCM hashes."""
        group = data['families'][family]
        captures = root/('RE21/captures' if smooth else 'REF14/capture')
        for name, digest in data['reports'].items():
            if name.startswith('RE21/' if smooth else f'REF14/{family}-'):
                self.ledger.read(root/name, digest)
        archive = self.ledger.payloads(root/'Luthier2-private-R01.zip', data['archive'])
        profile = json.loads(checked(archive[f'profiles/{family}.json'], group['profile']))
        check = group['held'][0]
        require(profile['instrument'] == family and profile['target_sha256'] == check['target'],
                'Mismatched filter anchor')
        checked(archive[f'prepared/{family}.wav'], check['target'])
        checked(archive[f'reproductions/{family}.wav'], group['anchor'])
        if family != 'surface':
            checked(archive[f'native/{family}.wav'], check['dry']['audio'])
        taps = np.asarray(profile['taps'])
        require(taps.shape == (2049,), 'Unexpected filter length')
        if smooth:
            replacement = self.transfer.smooth(taps.copy(), 4800)
        for row, dry in zip(rows, dry_audio, strict=True):
            name = row['name']
            original = self.ledger.read(captures/'original'/name, row['source'])
            require(original == (captures/'repeat'/name).read_bytes(), 'Changed repeat')
            if family == 'bow':
                rate, stereo = wavfile.read(BytesIO(original))
                require(rate == 48000 and stereo.shape[1] == 2, 'Invalid bow sample')
                source = stereo[:48000, 0]
            else:
                source = np.frombuffer(original, dtype='<f4')
            target = self._normalized(source, 48000)
            reference = self._power(checked(target, row['target']))
            signals = {'dry': dry, 'fixed': self.transfer.apply(dry.copy(), taps.copy())}
            if smooth:
                signals['smooth'] = self.transfer.apply(dry.copy(), replacement.copy())
            for key, signal in signals.items():
                score = row[key]
                candidate = self._power(checked(self._normalized(signal), score['audio']))
                pair = SpectrumPair.measure(reference, candidate)
                np.testing.assert_allclose([pair.reference, pair.candidate, pair.overlap],
                                           [row['power'], score['power'], score['overlap']], rtol=1e-12)
