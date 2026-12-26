"""Verify pinned recording packages and compare exposure across study partitions."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from pyiv import Config
from scipy.signal import resample_poly

from .component_model import require


class ReferenceLedger:
    def read(self, path: Path, expected: str) -> bytes:
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == expected, f'Changed reference {path.name}')
        return raw

    def inventory(self, manifest: bytes) -> dict[str, str]:
        hashes = {}
        for line in manifest.decode().splitlines():
            checksum, name = line.split('  ', 1)
            require(name and name not in hashes and len(checksum) == 64
                    and all(c in '0123456789abcdef' for c in checksum), 'Invalid manifest entry')
            hashes[name] = checksum
        require(bool(hashes), 'Empty manifest')
        return hashes

    def payloads(self, path: Path, expected: str) -> dict[str, bytes]:
        """Only parse a known archive. No member is executed or extracted to disk."""
        with ZipFile(BytesIO(self.read(path, expected))) as archive:
            names = archive.namelist()
            require(len(names) == len(set(names)) and 'SHA256SUMS' in names, 'Invalid archive members')
            hashes = self.inventory(archive.read('SHA256SUMS'))
            require(set(hashes) == set(names) - {'SHA256SUMS'}, 'Incomplete manifest')
            data = {}
            for name, digest in hashes.items():
                raw = archive.read(name)
                require(sha256(raw).hexdigest() == digest, f'Changed payload {name}')
                data[name] = raw
            return data

    def partition(self, *groups: list) -> frozenset:
        """Reject duplicate observations even when repeated within one split."""
        members = [value for group in groups for value in group]
        require(groups and all(groups) and len(set(members)) == len(members),
                'Empty or overlapping reference groups')
        return frozenset(members)

    def corrected(self, record: dict, correction: dict) -> dict:
        field = correction['field']
        require(record['id'] == correction['record'] and record[field] == correction['original'],
                'Correction does not match the original record')
        return {**record, field: correction['corrected']}


class CapturePreparation:
    """Resample a selected mono channel, then peak-normalize to signed 16-bit PCM."""
    def pcm(self, samples: np.ndarray, rate: int, target_rate: int, peak: float) -> np.ndarray:
        require(samples.ndim == 1 and samples.size > 0 and np.isfinite(samples).all()
                and all(type(x) is int and x > 0 for x in (rate, target_rate))
                and 0 < peak <= 1, 'Invalid mono capture')
        mono = resample_poly(samples.astype(float), target_rate, rate)
        level = np.max(np.abs(mono))
        require(np.isfinite(level) and level > 0, 'Invalid capture level')
        return np.rint(mono / level * peak * 32767).astype('<i2')


class ProvenanceConfig(Config):
    def get_reference_ledger_class(self): return ReferenceLedger
    def get_capture_preparation_class(self): return CapturePreparation

    def configure(self):
        super().configure()
        self.register(ReferenceLedger, self.get_reference_ledger_class(), singleton=True)
        self.register(CapturePreparation, self.get_capture_preparation_class(), singleton=True)
