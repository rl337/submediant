"""STR01. Compare the two hand positions on the frozen G01 scale."""
from dataclasses import replace
from hashlib import sha256
import json

from .component_model import require
from .guitar_candidate import GuitarPhysicsModel
from .luthier_hand_study import HandMeasurement, PROTOCOL


class HandTrial:
    def __init__(self, measurement: HandMeasurement):
        self.measurement = measurement

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(),'Inconclusive. STR01 replay mismatch')
        base = GuitarPhysicsModel.parse(before['model'])
        candidate = replace(base,pluck_anchor='saddle')
        after = self.measurement.measure(candidate)
        rows = []
        totals = [0.,0.]
        for old,new in zip(before['cases'],after['cases'],strict=True):
            fret = old['fret']
            require(all(old[k]==new[k] for k in ('string','fret','target','length_m','target_distance_m')),
                    'Inconclusive. Changed pluck reference')
            unchanged = all(old[k]==new[k] for k in ('hz','gamma_s'))
            parity = all(old[k]==new[k] for k in ('observed','pickup'))
            passed = (unchanged and (fret != 0 or parity)
                      and max(new['absolute_error']) < PROTOCOL['max_error']
                      and (fret != 12 or abs(new['observed'][4]) < PROTOCOL['max_error']))
            errors = [sum(r['absolute_error']) for r in (old,new)]
            if fret:
                for i,error in enumerate(errors):
                    totals[i] += error
            rows.append(dict(before=old,after=new,error_delta=errors[1]-errors[0],
                             before_distance_m=old['length_m']*base.pluck_position(fret),
                             after_distance_m=new['length_m']*candidate.pluck_position(fret),
                             passed=passed))
        require(totals[0]>0,'Inconclusive. No baseline error to reduce')
        ratio = totals[1]/totals[0]
        verified = all(r['passed'] for r in rows) and ratio <= PROTOCOL['max_total_ratio']
        return dict(protocol=PROTOCOL,cases=rows,baseline_sha256=sha256(evidence).hexdigest(),
                    measurement_sha256=after['measurement_sha256'],compiler=after['compiler'],
                    model=after['model'],before_total=totals[0],after_total=totals[1],
                    fretted_ratio=ratio,verdict='verified' if verified else 'refuted')
