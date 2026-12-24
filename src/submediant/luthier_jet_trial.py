"""AIR02. Change only the transit part of the prescribed onset clock."""
from hashlib import sha256
import json
from statistics import median

from .component_model import require
from .luthier_jet_study import JetAttack, JetMeasurement


class JetTransit:
    def delay_ms(self, distance_mm, speed_m_s, fraction):
        # One millimetre per millisecond equals one metre per second.
        return distance_mm / (fraction * speed_m_s)


class JetTrial:
    def __init__(self, measurement: JetMeasurement, transit: JetTransit):
        self.measurement = measurement
        self.transit = transit

    def compare(self, evidence: bytes):
        baseline = self.measurement.baseline()
        require(json.loads(evidence) == baseline, 'AIR02 baseline replay mismatch')
        groups = []
        fraction = baseline['convection_fraction']
        for group in baseline['groups']:
            calibration = JetAttack(**group['calibration'])
            residual = group['delay_ms'] - self.transit.delay_ms(
                calibration.distance_mm, calibration.speed_m_s, fraction)
            cases = []
            for row in group['cases']:
                a = JetAttack(**row['target'])
                transit = self.transit.delay_ms(a.distance_mm, a.speed_m_s, fraction)
                score = self.measurement.score(a, a.ramp_ms / 2 + residual + transit,
                                               calibration.peak_hz)
                cases.append(dict(target=row['target'], transit_ms=transit, **score,
                                  baseline_error_ms=row['error_ms'],
                                  error_reduction_ms=row['error_ms'] - score['error_ms']))
            error = median(c['error_ms'] for c in cases)
            reduction = group['median_error_ms'] - error
            misses = sum(c['register_miss'] for c in cases)
            groups.append(dict(edge=group['edge'], cases=cases, median_error_ms=error,
                               reduction_ms=reduction, misses=misses, residual_ms=residual,
                               passed=reduction > baseline['onset_bin_ms'] and misses <= group['misses']))
        return dict(study='AIR02-convection-v1', baseline_sha256=sha256(evidence).hexdigest(),
                    implementation=type(self.transit).__qualname__, groups=groups,
                    verdict='verified' if all(g['passed'] for g in groups) else 'refuted')


class JetStudyConfig:
    def get_jet_measurement_class(self): return JetMeasurement
    def get_jet_transit_class(self): return JetTransit
    def get_jet_trial_class(self): return JetTrial

    def configure_jet(self):
        self.register(JetMeasurement, self.get_jet_measurement_class(), singleton=True)
        self.register(JetTransit, self.get_jet_transit_class(), singleton=True)
        self.register(JetTrial, self.get_jet_trial_class(), singleton=True)
