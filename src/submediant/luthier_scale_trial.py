"""L2-G01. Compare native candidate modal parameters with the frozen grid."""
from hashlib import sha256
import json

from .component_model import require
from .guitar_candidate import GuitarPhysicsModel
from .guitar_scale import GuitarScale, StringCourse
from .luthier_scale_study import PROTOCOL, ScaleMeasurement


def study_scale():
    p = PROTOCOL
    return GuitarScale(tuple(StringCourse(p['length_m'],mass/1000,diameter/1000,
                                           p['young_pa'],p['loss_tangent'])
                             for mass,diameter in zip(p['mass_g_m'],p['core_diameters_mm'],strict=True)))


class ScaleTrial:
    def __init__(self, measurement: ScaleMeasurement, scale: GuitarScale):
        self.measurement,self.scale = measurement,scale

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(),'Inconclusive. Scale replay mismatch')
        model = GuitarPhysicsModel(scale=self.scale,qualification='G01 illustrative pinned string scale')
        after = self.measurement.measure(model)
        p = PROTOCOL
        rows = []
        for old,new in zip(before['cases'],after['cases'],strict=True):
            require(all(old[k]==new[k] for k in ('string','fret','reference_hz')),
                    'Inconclusive. Changed reference')
            ratio = new['rms_cents']/old['rms_cents']
            passed = (ratio <= p['max_ratio'] and new['max_cents'] <= p['max_cents']
                      and new['max_gain'] <= p['max_gain'] and new['max_gamma_s'] <= p['max_gamma_s']
                      and (new['fret']!=0 or abs(new['fundamental_cents'])<=p['open_anchor_cents']))
            rows.append(dict(before=old,after=new,reduction=1-ratio,passed=passed))
        return dict(protocol=p,baseline_sha256=sha256(evidence).hexdigest(),cases=rows,
                    model=after['model'],compiler=self.measurement.compiler.implementation_for(model),
                    verdict='verified' if all(row['passed'] for row in rows) else 'refuted')
