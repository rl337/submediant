"""XA20. Keep onset phase sensitivity distinct from local crossing resolution."""
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path

from .component_model import require
from .luthier_envelope_study import EnvelopeMeasurement

REFERENCE = 'e1289628a0d6701cd357834a3f74ac5b2741dda399378df15ea99bfe0d156a93'
PROTOCOL = dict(
    id='XA20-v1', rate_hz=48000, window_frames=48, persistence_windows=3,
    levels_percent=[5,10,20], seeds=[17,29], ramps_ms=[8,18,32,46,60],
    signals=['pressure','dry','hiss'], control_limit_frames=.01,
    hypothesis='Phase scanning reduces crossing error and resolves changes in pressure '
               'to output lag during attacks independently of direct edge hiss.',
    rule='All interpolants in brackets. Reduce summed bracket distance. Require identical '
         'internal pressure, positive output residual, a hiss shift above two frames and '
         'within-attack lag change above four frames at each edge.')


def read_pairs(raw, digest, seeds, ramps):
    require(sha256(raw).hexdigest()==digest, 'Inconclusive. Changed pressure fixture')
    rows = json.loads(raw)
    expected = product((0,100),seeds,ramps,(6,10))
    require([tuple(row[:4]) for row in rows]==list(expected), 'Incomplete pressure grid')
    cases = []
    for aim, seed, ramp, edge, delta, rms, *channels in rows:
        signals = {}
        for name, channel in zip(PROTOCOL['signals'], channels, strict=True):
            observations = []
            for level, (coarse,first,last,left,right) in zip(PROTOCOL['levels_percent'],channel,strict=True):
                require(0<first<=coarse<=last and coarse%48==0 and left<=0<right,
                        'Invalid crossing bracket')
                observations.append(dict(level=level, coarse=coarse, first=first,
                                         spread=last-first, left=left, right=right))
            signals[name] = observations
        cases.append(dict(aim_um=aim,seed=seed,ramp_ms=ramp,edge_mm=edge,
                          pressure_delta_pa=delta,residual_rms=rms,signals=signals))
    return cases


class LagMeasurement:
    def __init__(self, envelope: EnvelopeMeasurement):
        self.envelope = envelope

    def baseline(self):
        origin = self.envelope.baseline()
        raw = Path(__file__).with_name('data').joinpath('luthier','xa20-pajupilli.json').read_bytes()
        cases = read_pairs(raw,REFERENCE,PROTOCOL['seeds'],PROTOCOL['ramps_ms'])
        # Cross-check the original phase-zero 10% observations before changing the clock.
        for group in origin['groups']:
            for old in group['calibration']+group['validation']:
                a = old['target']
                row = next(r for r in cases if (r['aim_um'],r['seed'],r['ramp_ms'],r['edge_mm'])==
                           (group['aim_um'],old['seed'],a['ramp_ms'],a['distance_mm']))
                signal = 'hiss' if group['hiss'] else 'dry'
                require(row['signals'][signal][1]['coarse']==48*a['onset_ms'] and
                        row['signals']['pressure'][1]['coarse']==48*(old['early_ms']+old['growth_ms']),
                        'Inconclusive. Original phase changed')
        controls = [dict(target=t,left=math.expm1(-.02*t),right=math.expm1(.02*(1-t)))
                    for t in (.25,.5,.75)]
        return dict(protocol=PROTOCOL, cases=cases, controls=controls, source=origin['source'],
                    rights=origin['rights'], reference_sha256=REFERENCE,
                    original_sha256=origin['reference_sha256'],
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class LagStudyConfig:
    def get_lag_measurement_class(self): return LagMeasurement
    def get_lag_meter_class(self):
        from .luthier_lag_trial import LagMeter
        return LagMeter

    def get_lag_trial_class(self):
        from .luthier_lag_trial import LagTrial
        return LagTrial

    def configure_lag(self):
        from .luthier_lag_trial import LagMeter, LagTrial
        self.register(LagMeasurement, self.get_lag_measurement_class(), singleton=True)
        self.register(LagMeter, self.get_lag_meter_class(), singleton=True)
        self.register(LagTrial, self.get_lag_trial_class(), singleton=True)
