"""RE03. Resolve tied magnitude maxima before pairing by frequency order."""
from hashlib import sha256
import json
import numpy as np
from scipy.signal import find_peaks

from .component_model import require
from .luthier_peak_study import PeakMeasurement, HZ


class PeakEstimator:
    def estimate(self,z):
        a = abs(z)
        require(a.shape==HZ.shape and np.all(np.isfinite(a)), 'Invalid spectrum')
        i = find_peaks(a)[0][:3]
        require(len(i)==3, 'Missing peaks')
        left, mid, right = a[i-1], a[i], a[i+1]
        shift = .5*(left-right)/(left-2*mid+right)
        return HZ[i]+(HZ[1]-HZ[0])*shift


class PeakTrial:
    def __init__(self, measurement: PeakMeasurement, estimator: PeakEstimator):
        self.measurement, self.estimator = measurement, estimator

    def compare(self,raw):
        base = self.measurement.baseline()
        require(json.loads(raw)==base,'Valve evidence mismatch')
        rows = []
        for old, (percent,z,ref,power) in zip(base['cases'],self.measurement.responses(),strict=True):
            require(old['trace']==sha256(z.astype('<c16').tobytes()).hexdigest(),'Changed valve response')
            hz = self.estimator.estimate(z)
            other = self.estimator.estimate(ref)
            pair = float(max(abs(hz-other)))
            passed = pair<.001 and power<=1e-9 and old['l2']<=1e-8
            before = error = offset = None
            if old['analytic_hz']:
                exact = np.array(old['analytic_hz'])
                before = float(max(abs(old['bins_hz']-exact)))
                error = float(max(abs(hz-exact)))
                offset = float(min(abs(hz+.02-exact)))
                passed = passed and error < min(.005,before) and offset >= .005
            rows.append(dict(percent=percent, peaks_hz=hz.tolist(), max_difference_hz=pair,
                             old_error_hz=before,error_hz=error,offset_error_hz=offset,passed=passed))
        return dict(study=base['study'], baseline_sha256=sha256(raw).hexdigest(),
                    estimator=type(self.estimator).__qualname__, cases=rows,
                    verdict='verified' if all(r['passed'] for r in rows) else 'refuted')


class PeakStudyConfig:
    def get_peak_measurement_class(self): return PeakMeasurement
    def get_peak_solver_class(self): return PeakEstimator
    def get_peak_trial_class(self): return PeakTrial

    def configure_peak(self):
        self.register(PeakMeasurement,self.get_peak_measurement_class(),singleton=True)
        self.register(PeakEstimator,self.get_peak_solver_class(),singleton=True)
        self.register(PeakTrial,self.get_peak_trial_class(),singleton=True)
