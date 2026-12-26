"""Separate portable evidence checks from explicit local calibration replay."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from submediant.component_model import require
from submediant.reference_provenance import CapturePreparation, ReferenceLedger

from .catalog import ROOT


DIRECTORY = ROOT/'tests/fixtures/provenance'
REPORTS = {
    'original': '707a6362d69237449c985e6b97fee4987b7af7066cb65a6f8602125d53918809',
    'rebuilt': '66f86d9822d5d5b5de63ecaa00dd37544760b6f2d1a6d56329a44c24d5965945',
    'pinned': 'a5600405aa6afc1b117350799cfed2ace201b0980fef88a80c66d89d09261299',
}
MANIFEST = 'b6a2cc231bf5b37432765fbc2f1d7d9187aa97897c697eb72b99328a029b2359'
LEGACY = '31975cb935952f609d88a1680395d544ff33f7cc5de55e5c9c4851638d8d7454'
OBSERVATIONS = {
    'source_inventory': ('members', 'pairs', 'frames', 'impulse_match'),
    'compare_builds': ('first_matches', 'restored_matches', 'changed', 'tables', 'restoring_threads'),
    'score_windows': ('windows', 'comparisons', 'error_db', 'train_gain_db', 'holdout_gain_db'),
    'drum_pairs': ('files', 'pairs', 'score_error_db', 'worst_gain_db'),
    'catalogue_locator': ('records', 'page', 'printed', 'back_mm', 'belly_mm', 'over_arch', 'unspecified'),
    'bar_exposure': ('training_reuse', 'prediction_reuse', 'first_test', 'second_test', 'first_status'),
}


class CelloWindow:
    def spectrum(self, midi: int, color: float, seed: int):
        from scripts.fit_cello_reference import generated
        return generated(midi, color, seed)


def private_samples(data, hashes, prepare):
    before = json.loads(data['reports/before.json'])
    paired = json.loads(data['reports/paired.json'])
    require(before['protocol'] == hashes['protocol.json'] and
            paired['baseline'] == hashes['reports/before.json'] and
            before['measurement'] == hashes['controls.py'], 'Broken report link')
    for key, pair in before['sources'].items():
        name = key + ('.wav' if key == 'bow' else '.f32')
        source, target = 'original/'+name, f'prepared/{key}.wav'
        case = paired['cases'][key]
        require(pair == dict(original=hashes[source], prepared=hashes[target])
                and case['profile'] == hashes[f'profiles/{key}.json']
                and case['sample'] == hashes[f'reproductions/{key}.wav'], 'Broken capture link')
        if key != 'surface':
            native = before['cases'][key]
            require(native['sha256'] == hashes[f'native/{key}.wav']
                    and native['error'] == case['before'], 'Broken native link')
        if key == 'bow':
            rate, audio = wavfile.read(BytesIO(data[source]))
            require(rate == 48000 and audio.ndim == 2 and audio.shape[1] == 2, 'Invalid bow capture')
            samples = audio[:48000, 0]
        else:
            samples = np.frombuffer(data[source], dtype='<f4')
        require(samples.shape == (48000,), 'Invalid source duration')
        rate, pcm = wavfile.read(BytesIO(data[target]))
        require(rate == 24000 and pcm.dtype == np.int16 and pcm.shape == (24000,)
                and np.array_equal(pcm, prepare.pcm(samples, 48000, rate, .75)), 'Preparation mismatch')
    require(set(before['sources']) == {'bow', 'piano', 'surface', 'pluck'}, 'Missing source')


class ProvenanceActions:
    def __init__(self, ledger: ReferenceLedger, prepare: CapturePreparation, cello: CelloWindow):
        self.ledger, self.prepare, self.cello = ledger, prepare, cello

    def source_inventory(self, *, archive_sha: str):
        report = json.loads(self.ledger.read(DIRECTORY/'original.json', REPORTS['original']))
        hashes = self.ledger.inventory(self.ledger.read(DIRECTORY/'payloads.sha256', MANIFEST))
        require(report['archive'] == archive_sha and report['verified_payloads'] == len(hashes)
                and report['protocol'] == hashes['protocol.json']
                and report['baseline'] == hashes['reports/before.json'], 'Broken inventory')
        register = (ROOT/'docs/inspiration/luthier2-sources.md').read_text(encoding='utf-8')
        require(archive_sha in register, 'Unregistered archive')
        frames = 0
        for key, row in report['cases'].items():
            name = key + ('.wav' if key == 'bow' else '.f32')
            original, prepared = hashes['original/'+name], hashes[f'prepared/{key}.wav']
            line = f'| {key} | `{original}` | `{prepared}` |'
            require(line in register and row == dict(original=original, prepared=prepared, frames=24000),
                    'Unregistered capture')
            frames += row['frames']
        # At even input positions an ideal half-band resampler preserves relative amplitudes.
        source = np.zeros(128)
        source[32], source[96] = 1., -.5
        target = np.zeros(64, dtype='<i2')
        target[16], target[48] = 24575, -12288
        actual = self.prepare.pcm(source, 48000, 24000, .75)
        if 'SUBMEDIANT_REFERENCE_ROOT' in os.environ:
            root = Path(os.environ['SUBMEDIANT_REFERENCE_ROOT'])
            data = self.ledger.payloads(root/'Luthier2-private-R01.zip', archive_sha)
            require({k: sha256(v).hexdigest() for k, v in data.items()} == hashes, 'Changed inventory')
            private_samples(data, hashes, self.prepare)
        return dict(members=len(hashes), pairs=len(report['cases']), frames=frames,
                    impulse_match=actual.dtype == np.int16 and np.array_equal(actual, target))

    def compare_builds(self, *, tables: dict, retained: str):
        reports = {k: json.loads(self.ledger.read(DIRECTORY/(k+'.json'), digest))
                   for k, digest in REPORTS.items()}
        base = reports['original']
        documented = (ROOT/'docs/inspiration/luthier2-archive.md').read_text(encoding='utf-8')
        local = os.environ.get('SUBMEDIANT_REFERENCE_ROOT')
        for threads, checksum in tables.items():
            label = 'Unset' if threads == 'default' else threads
            require(f'| {label} | `{checksum}` |' in documented, 'Changed table identifier')
            if local is not None:
                self.ledger.read(Path(local)/'REF15'/('num'+threads)/'instrument.inc', checksum)
        matches = {}
        for build, folder in [('rebuilt', 'refs'), ('pinned', 'pinned/refs')]:
            rows = reports[build]['cases']
            require(rows.keys() == base['cases'].keys() and reports[build]['archive'] == base['archive'],
                    'Changed build controls')
            matches[build] = set()
            for key, row in rows.items():
                expected = base['cases'][key]
                same = row['capture'] == expected['original']
                require(row == dict(expected, capture=row['capture'], identity='identical' if same else 'new'),
                        'Incorrect recapture identity')
                if same:
                    matches[build].add(key)
                if local is not None:
                    name = key + ('.wav' if key == 'bow' else '.f32')
                    self.ledger.read(Path(local)/'REF15'/folder/name, row['capture'])
        if local is not None:
            self.ledger.read(Path(local)/'REF15/generated/instrument.inc', tables['1'])
            self.ledger.read(Path(local)/'REF15/num2/piano.f32', base['cases']['piano']['original'])
        changed, = base['cases'].keys() - matches['rebuilt']
        threads, = [k for k, v in tables.items() if v == retained]
        return dict(first_matches=len(matches['rebuilt']), restored_matches=len(matches['pinned']),
                    changed=changed, tables=len(set(tables.values())), restoring_threads=threads)

    def sources(self):
        hashes = json.loads((DIRECTORY/'sources.json').read_bytes())
        require(sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest() == LEGACY,
                'Changed study manifest')
        return {Path(name).name: json.loads(self.ledger.read(ROOT/name, checksum))
                for name, checksum in hashes.items()}

    def score_windows(self, *, colors: list):
        report = self.sources()['cello-reference-fit.json']
        require(colors == [0, 7] and report['controls'] == {'color': colors[1]}
                and report['windowFrames'] == 2048 and report['trainingSeed'] == 337
                and report['validationSeeds'] == [991, 992, 993], 'Changed probe')
        self.ledger.partition([report['trainingSeed']], report['validationSeeds'])
        spectrum = lru_cache(None)(self.cello.spectrum)
        deltas, gains = [], []
        comparisons = windows = 0
        for label, key, seeds, interval in [('train', 'trainingCandidates', [337], [0, 32]),
                                            ('holdout', 'heldoutCandidates', [991, 992, 993], [70, 102])]:
            rows = report[key]
            require(report[label+'Seconds'] == interval and len(rows) == 31
                    and all(interval[0]*24000 <= r['frame'] <= interval[1]*24000-2048
                            and len(r['features']) == 12 for r in rows), 'Changed windows')
            windows += len(rows)
            scores = []
            for stage, color in zip(('Before', 'After'), colors, strict=True):
                generated = np.array([spectrum(r['midi'], color, seed) for r in rows for seed in seeds])
                target = np.repeat([r['features'] for r in rows], len(seeds), axis=0)
                require(generated.shape == target.shape, 'Missing harmonics')
                comparisons += len(target)
                score = float(np.mean(abs(generated-target)))
                scores.append(score)
                deltas.append(abs(score-report[label+stage]))
            gains.append(scores[0]-scores[1])
        return dict(windows=windows, comparisons=comparisons, error_db=float(np.max(deltas)),
                    train_gain_db=gains[0], holdout_gain_db=gains[1])

    def drum_pairs(self, *, expected: dict):
        sources = self.sources()
        files = sources['reference-files.json']['files']
        for column in range(3):
            self.ledger.partition([row[column] for row in files])
        paths = {row[0] for row in files}
        require(Counter(p.split('/')[2] for p in paths) ==
                dict(crash=15, ride=15, htom=32, ltom=80, snare=16), 'Changed drum inventory')
        scores = {}
        for name in ('crash', 'ride'):
            row = sources['test-report.json'][name]
            require(sources['selection-frozen.json'][name] ==
                    dict(cv=row['selection'], selected=row['selected']), 'Changed cymbal selection')
            for mic, repeats in [('mid', range(1, 5)), ('oh', [4])]:
                require(all(f'Samples/{mic}/{name}/{mic}_{name}_{name}_vl{layer}_rr{rr}.flac' in paths
                            for layer in (1, 2, 3) for rr in repeats), 'Missing cymbal control')
                scores[name+'_'+mic] = [row['metrics'][model][mic]['attack_tail_overall_db_mae'][2]
                                        for model in ('fixed', row['selected'])]
        for name in ('htom', 'ltom'):
            row = sources['validation.json'][name+'_center']
            require(all(f'Samples/mid/{name}/mid_{name}_center_vl{layer}.flac' in paths
                        for layer in range(1, 17)) and row['held'] == list(range(2, 16, 2)),
                    'Changed tom controls')
            scores[name] = [row['MAE_all_attack_decay'][stage][0] for stage in ('gain', 'both')]
        require(expected.keys() == scores.keys(), 'Missing drum pair')
        return dict(files=len(paths), pairs=len(scores),
                    score_error_db=max(abs(a-b) for k in scores
                                       for a, b in zip(scores[k], expected[k], strict=True)),
                    worst_gain_db=min(a-b for a, b in scores.values()))

    def catalogue_locator(self, *, instrument: str):
        sources = self.sources()
        dimensions = sources['violin-dimension-references.json']
        errata = sources['violin-dimension-reference-errata.json']
        require(dimensions['units'] == 'mm' and dimensions['version'] == errata['catalogueVersion'],
                'Changed dimensions')
        correction, = errata['corrections']
        records = dimensions['records']
        original, = [r for r in records if r['id'] == instrument]
        require(correction['source'] == dimensions['sources'][original['source']]
                and correction['field'] == 'page', 'Unrelated correction')
        snapshot = original.copy()
        corrected = self.ledger.corrected(original, correction)
        require(original == snapshot and original['page'] == 4 and corrected == dict(snapshot, page=5),
                'Changed original or geometry')
        return dict(records=len(records), page=corrected['page'], printed=correction['printedPage'],
                    back_mm=corrected['bodyLength'], belly_mm=corrected['bellyLengthOverArch'],
                    over_arch=sum(r['lengthConvention'] == 'back over arch' for r in records),
                    unspecified=sum('unspecified' in r['lengthConvention'] for r in records))

    def bar_exposure(self, *, lower: list, upper: list, replacement: list):
        sources = self.sources()
        base = sources['marimba-transfer-v1.protocol.json']
        later = sources['marimba-validation-v1.protocol.json']
        require({v['file']: v['sha256'] for v in base['sources'].values()} == later['sources'],
                'Different marimba sources')
        initial = self.ledger.partition(base['train'], base['validation'], base['test'])
        reused = self.ledger.partition(later['training'], later['prediction'])
        require(initial == reused == set(range(48, 72)) and base['test'] == lower,
                'Changed marimba partition')
        training = sorted(set(lower).intersection(later['training']))
        prediction = sorted(set(lower).intersection(later['prediction']))
        require(training == lower[::2] and prediction == lower[1::2], 'Different pitch reuse')
        v1, v2 = [sources[f'xylophone-mallet-transfer-v{v}.protocol.json'] for v in (1, 2)]
        require(all(v1[k] == v2[k] for k in ('mallets', 'training_pitches',
                                             'validation_pitches', 'candidates')), 'Changed development')
        pitches = self.ledger.partition(v1['training_pitches'], v1['validation_pitches'],
                                        v1['test_pitches'], v2['test_pitches'])
        require(pitches == set(range(65, 96)) and v1['test_pitches'] == upper
                and v2['test_pitches'] == replacement and 'pitch92' in v2['prior_trial']['failure'],
                'Changed xylophone partition')
        return dict(training_reuse=len(training), prediction_reuse=len(prediction),
                    first_test=len(upper), second_test=len(replacement),
                    first_status=v2['prior_trial']['outcome'])
