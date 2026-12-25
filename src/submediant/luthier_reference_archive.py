"""REF13. Read a pinned private calibration without extracting or executing it."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

from .component_model import require

ARCHIVE = '232ae98c533e2b2855163d7e6c7b97d50555a36ce744d6142278ff9b4ae567b7'
BASELINE = 'e45f2f1942445ad173600e0fb8b0324e2704784abe2f5fb8789caf09a7abdd6d'
PROTOCOL = 'aee956d20e08b4ad6cf13ef642358b55781daaca2d7abb037ae9668ee1ac58da'


def digest(data):
    return sha256(data).hexdigest()


def verified_members(archive):
    names = archive.namelist()
    require(len(names) == len(set(names)), 'Duplicate archive member')
    expected = {}
    for line in archive.read('SHA256SUMS').decode().splitlines():
        checksum, name = line.split('  ', 1)
        require(name not in expected, 'Duplicate manifest entry')
        expected[name] = checksum
    require(set(expected) == set(names) - {'SHA256SUMS'}, 'Incomplete archive manifest')
    for name, checksum in expected.items():
        require(digest(archive.read(name)) == checksum, 'Changed archive member')
    return expected


class ReferencePreparation:
    def pcm(self, original: bytes, stereo: bool):
        if stereo:
            rate, audio = wavfile.read(BytesIO(original))
            require(rate == 48000 and audio.ndim == 2 and audio.shape[1] == 2, 'Invalid bow WAV')
            samples = audio[:48000, 0]
        else:
            samples = np.frombuffer(original, dtype='<f4')
        require(samples.shape == (48000,) and np.isfinite(samples).all(), 'Invalid source')
        mono = resample_poly(samples.astype(float), 1, 2)
        peak = np.max(np.abs(mono))
        require(peak > 0, 'Silent source')
        return np.rint(mono / peak * .75 * 32767).astype('<i2')


class ReferenceArchiveAudit:
    def __init__(self, preparation: ReferencePreparation):
        self.preparation = preparation

    def inspect(self, path: Path, captures: Path | None = None):
        require(path.stat().st_size <= 2**21, 'Unexpected R01 archive size')
        raw = path.read_bytes()
        require(digest(raw) == ARCHIVE, 'R01 archive digest mismatch')
        with ZipFile(BytesIO(raw)) as archive:
            hashes = verified_members(archive)
            before = json.loads(archive.read('reports/before.json'))
            paired = json.loads(archive.read('reports/paired.json'))
            require(hashes['protocol.json'] == before['protocol'] == PROTOCOL and
                    hashes['reports/before.json'] == paired['baseline'] == BASELINE and
                    hashes['controls.py'] == before['measurement'], 'Broken R01 provenance')
            rows = {}
            for key in ('piano', 'pluck', 'bow', 'surface'):
                name = key + ('.wav' if key == 'bow' else '.f32')
                original = 'original/' + name
                prepared = f'prepared/{key}.wav'
                case = paired['cases'][key]
                require(before['sources'][key] == dict(original=hashes[original], prepared=hashes[prepared])
                        and case['profile'] == hashes[f'profiles/{key}.json']
                        and case['sample'] == hashes[f'reproductions/{key}.wav'], 'Broken sample link')
                if key != 'surface':
                    native = before['cases'][key]
                    require(native['sha256'] == hashes[f'native/{key}.wav'] and
                            native['error'] == case['before'], 'Broken native link')
                rate, target = wavfile.read(BytesIO(archive.read(prepared)))
                pcm = self.preparation.pcm(archive.read(original), key == 'bow')
                require(rate == 24000 and target.dtype == np.int16 and target.shape == (24000,)
                        and np.array_equal(target, pcm), 'Preparation mismatch')
                row = dict(original=hashes[original], prepared=hashes[prepared], frames=len(target))
                if captures is not None:
                    fresh = digest((captures / name).read_bytes())
                    row.update(capture=fresh, identity='identical' if fresh == hashes[original] else 'new')
                rows[key] = row
        return dict(id='REF13', archive=ARCHIVE, protocol=PROTOCOL, baseline=BASELINE,
                    verified_payloads=len(hashes), cases=rows, preparation=type(self.preparation).__qualname__,
                    scope='Private calibration identity only', verdict='verified')


class ReferenceArchiveConfig:
    def get_reference_preparation_class(self):
        return ReferencePreparation

    def get_reference_archive_audit_class(self):
        return ReferenceArchiveAudit

    def configure_reference_archive(self):
        self.register(ReferencePreparation, self.get_reference_preparation_class(), singleton=True)
        self.register(ReferenceArchiveAudit, self.get_reference_archive_audit_class(), singleton=True)
