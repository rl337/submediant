"""RE05. Estimate early and late growth separately, then apply a fixed output lag."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from scipy.interpolate import PchipInterpolator

from .component_model import require
from .luthier_curvature_study import Calibration, CurvatureMeasurement, PROTOCOL
from .luthier_envelope_trial import PressureRise
from .luthier_jet_study import JetAttack, JetMeasurement


class GrowthCurve:
    def predict(self, points: tuple[Calibration, ...], ramp_ms: int):
        times = [p.pressure.ramp_ms for p in points]
        require(times[0] < ramp_ms < times[-1], 'Extrapolation outside calibrated ramps')
        early = [p.pressure.early_ms for p in points]
        growth = [p.pressure.growth_ms for p in points]
        lag = median(p.output_ms-p.pressure.early_ms-p.pressure.growth_ms for p in points)
        return float(PchipInterpolator(times,early)(ramp_ms) +
                     PchipInterpolator(times,growth)(ramp_ms) + lag)


def signed_leads(cases):
    pairs = []
    for near, far in zip(cases[::2], cases[1::2], strict=True):
        target = near['target']['onset_ms']-far['target']['onset_ms']
        row = dict(seed=near['seed'], ramp_ms=near['target']['ramp_ms'], target_ms=target)
        for key in ('previous','output','candidate'):
            lead = near[key]['prediction_ms']-far[key]['prediction_ms']
            row[key] = dict(lead_ms=lead, error_ms=abs(lead-target),
                            wrong=bool(target and target*lead<=0))
        pairs.append(row)
    return pairs


def errors(rows):
    return {key: median(r[key]['error_ms'] for r in rows)
            for key in ('previous','output','candidate')}


class CurvatureTrial:
    def __init__(self, measurement: CurvatureMeasurement, curve: GrowthCurve, meter: JetMeasurement):
        self.measurement, self.curve, self.meter = measurement, curve, meter

    def group(self, group):
        training = {int(mm): tuple(Calibration(PressureRise(**p['pressure']),p['output_ms'])
                                   for p in points) for mm,points in group['training'].items()}
        cases = []
        for row in group['cases']:
            target = JetAttack(**row['target'])
            predicted = self.curve.predict(training[target.distance_mm], target.ramp_ms)
            result = self.meter.score(target,predicted,PROTOCOL['peak_hz'])
            cases.append(dict(row, candidate=result,
                              reduction_ms={k:row[k]['error_ms']-result['error_ms']
                                            for k in ('previous','output')}))
        edges = []
        for mm, limit in zip(PROTOCOL['edges_mm'],PROTOCOL['limits_ms'],strict=True):
            rows = [r for r in cases if r['target']['distance_mm']==mm]
            e = errors(rows)
            misses = sum(r['candidate']['register_miss'] for r in rows)
            passed = (e['candidate']<=limit and e['candidate']<min(e['previous'],e['output'])
                      and misses<=sum(r['output']['register_miss'] for r in rows))
            edges.append(dict(edge_mm=mm, median_ms=e, misses=misses, passed=passed))
        pairs = signed_leads(cases)
        lead = errors(pairs)
        mistakes = {key:sum(p[key]['wrong'] for p in pairs) for key in ('candidate','output')}
        ok = (lead['candidate']<=PROTOCOL['lead_limit_ms'] and lead['candidate']<lead['previous']
              and mistakes['candidate']<=mistakes['output'])
        return dict(group, cases=cases, edges=edges, leads=pairs, lead_error_ms=lead,
                    mistakes=mistakes, lead_pass=ok, passed=ok and all(e['passed'] for e in edges))

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'RE05 baseline mismatch')
        groups = [self.group(g) for g in before['groups']]
        return dict(before, groups=groups, candidate=type(self.curve).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(g['passed'] for g in groups) else 'refuted')
