"""RE21 and RE22 stationary observation. No target-dependent fitting."""
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_holdout_study import normalized
from .luthier_reference_archive import digest
from .luthier_reference_control_trial import StationaryEnvelope
from .luthier_smooth_transfer_study import TransferConfig, TransferMeasurement, PROTOCOL


class TransferTrial:
    def __init__(self, measurement: TransferMeasurement, envelope: StationaryEnvelope):
        self.measurement, self.envelope = measurement, envelope

    def smooth(self, taps):
        require(taps.shape==(2049,) and np.isfinite(taps).all(),'Invalid transfer profile')
        gain = np.maximum(abs(np.fft.rfft(taps,n=4800)),1e-8)
        db = self.envelope.estimate(20*np.log10(gain))
        zero_phase = np.fft.irfft(10**(db/20),n=4800)
        return np.concatenate((zero_phase[-1024:],zero_phase[:1025]))

    def compare(self, archive, captures, raw):
        report, samples, filters = self.measurement.baseline(archive,captures)
        require(json.loads(raw)==report,'Transfer baseline mismatch')
        profiles = {key:self.smooth(taps) for key,taps in filters.items()}
        scores = []
        for row, sample in zip(report['rows'],samples,strict=True):
            signal = self.measurement.observation.apply(sample.dry,profiles[row['key']])
            result = normalized(signal)
            after = self.measurement.meter.score(sample.target,result)
            dry, old = row['dry']['shape'],row['old']['shape']
            limit = min(old,dry*(1-PROTOCOL['reduction']))
            scores.append(dict(key=row['key'],name=row['name'],result=digest(result),after=after,
                               vs_dry=after['shape']-dry,vs_old=after['shape']-old,
                               limit=limit,passed=after['shape']<=limit))
        verdicts = {}
        for key in ('RE21','RE22'):
            passed = [r['passed'] for r in scores if r['key']==key]
            require(len(passed)==6,'Missing transfer control')
            verdicts[key] = 'verified' if all(passed) else 'refuted'
        return dict(report,paired=scores,verdicts=verdicts,baseline=digest(raw),
                    estimator=type(self.envelope).__qualname__,
                    trial=digest(Path(__file__).read_bytes()))


class SmoothTransferConfig(TransferConfig):
    def get_stationary_envelope_class(self): return StationaryEnvelope
    def get_transfer_trial_class(self): return TransferTrial

    def configure(self):
        super().configure()
        self.register(StationaryEnvelope,self.get_stationary_envelope_class(),singleton=True)
        self.register(TransferTrial,self.get_transfer_trial_class(),singleton=True)
