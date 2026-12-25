"""REF14. Replay the R01 FIR downstream of the unchanged mechanical model."""
import json
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .equipment_dsp import CabinetToneFilter
from .luthier_holdout_study import HoldoutMeasurement, PROTOCOL, normalized
from .luthier_reference_archive import digest


class FrozenObservation:
    def apply(self, signal, taps):
        require(taps.shape == (2049,) and np.isfinite(taps).all(), 'Invalid R01 filter')
        filtered = CabinetToneFilter(taps).process((),{'in':signal},RATE+2048)
        return filtered.outputs['out'][1024:1024+RATE]


class HoldoutTrial:
    def __init__(self, measurement: HoldoutMeasurement, observation: FrozenObservation):
        self.measurement, self.observation = measurement, observation

    def compare(self, raw, before, samples, profile):
        require(json.loads(raw) == before, 'REF14 baseline mismatch')
        settings = json.loads(profile)
        instrument = before['instrument']
        require(digest(profile) == before['profile_sha256'] and
                settings['instrument'] == instrument and
                settings['target_sha256'] == before['cases'][0]['target_sha256'],
                'Wrong observation profile')
        taps = np.asarray(settings['taps'], dtype=float)
        rows, outputs = [], []
        for row, sample in zip(before['cases'], samples, strict=True):
            require(digest(sample.target) == row['target_sha256'] and
                    digest(normalized(sample.dry)) == row['dry_sha256'], 'Unpaired render')
            corrected = normalized(self.observation.apply(sample.dry, taps))
            if row['calibration']:
                require(digest(corrected) == before['reproduction_sha256'], 'Calibration replay mismatch')
            score = self.measurement.score(sample.target, corrected)
            initial = row['before']['shape']
            limit = PROTOCOL['surface_limit'] if instrument == 'surface' else PROTOCOL['relative_limit']*initial
            rows.append(dict(row, corrected_sha256=digest(corrected), after=score,
                             reduction_points=initial-score['shape'], limit=limit,
                             passed=score['shape']<=limit))
            outputs.append(corrected)
        require(rows[0]['passed'] and len(rows)>1, 'Invalid calibration or no holdouts')
        result = dict(before,cases=rows,baseline_sha256=digest(raw),
                      trial_sha256=digest(Path(__file__).read_bytes()),
                      observation=type(self.observation).__qualname__,
                      verdict='verified' if all(row['passed'] for row in rows[1:]) else 'refuted')
        return result, outputs
