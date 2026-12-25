"""RE04. Predict attack from pressure growth observed on calibration ramps only."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from .component_model import require
from .luthier_envelope_study import EnvelopeMeasurement, PROTOCOL
from .luthier_jet_study import JetAttack, JetMeasurement


@dataclass(frozen=True)
class PressureRise:
    ramp_ms: int
    early_ms: int
    growth_ms: int


class PressureClock:
    def predict(self, training: tuple[PressureRise, PressureRise], ramp_ms: int):
        short, long = training
        require(short.ramp_ms < ramp_ms < long.ramp_ms, 'Pressure extrapolation')
        weight = (ramp_ms-short.ramp_ms)/(long.ramp_ms-short.ramp_ms)
        early = short.early_ms + weight*(long.early_ms-short.early_ms)
        growth = short.growth_ms + weight*(long.growth_ms-short.growth_ms)
        return early, growth


class EnvelopeTrial:
    def __init__(self, measurement: EnvelopeMeasurement, clock: PressureClock, meter: JetMeasurement):
        self.measurement, self.clock, self.meter = measurement, clock, meter

    def group(self, group):
        training = {}
        for mm in PROTOCOL['edges_mm']:
            training[mm] = tuple(PressureRise(r['target']['ramp_ms'], r['early_ms'], r['growth_ms'])
                                 for r in group['calibration'] if r['target']['distance_mm']==mm)
        rows = []
        for row in group['validation']:
            target = JetAttack(**row['target'])
            early, growth = self.clock.predict(training[target.distance_mm], target.ramp_ms)
            score = self.meter.score(target, early+growth, PROTOCOL['proxy_calibration']['peak_hz'])
            rows.append(dict(**row, predicted_early_ms=early, predicted_growth_ms=growth,
                             after=score, reduction_ms=row['before']['error_ms']-score['error_ms']))
        leads = []
        for near, far in zip(rows[::2], rows[1::2], strict=True):
            a, b = near['target'], far['target']
            require((a['distance_mm'], b['distance_mm'])==(6, 10) and
                    a['ramp_ms']==b['ramp_ms'] and near['seed']==far['seed'], 'Unpaired edges')
            actual = a['onset_ms']-b['onset_ms']
            predicted = near['after']['prediction_ms']-far['after']['prediction_ms']
            leads.append(dict(seed=near['seed'], ramp_ms=a['ramp_ms'], observed_ms=actual,
                              predicted_ms=predicted, correct=actual*predicted > 0 if actual else None))
        error = median(r['after']['error_ms'] for r in rows)
        reduction = group['median_ms']-error
        misses = sum(r['after']['register_miss'] for r in rows)
        passed = (reduction > PROTOCOL['bin_ms'] and misses <= group['misses'] and
                  all(pair['correct'] is not False for pair in leads))
        return dict(group, validation=rows, leads=leads, current_ms=error, reduction_ms=reduction,
                    current_misses=misses, passed=passed)

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'RE04 baseline mismatch')
        groups = [self.group(group) for group in before['groups']]
        return dict(before, groups=groups, candidate=type(self.clock).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(g['passed'] for g in groups) else 'refuted')
