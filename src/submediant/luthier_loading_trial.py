"""L2-G02. Passive bridge conductance versus quadrature work."""
from dataclasses import replace
from hashlib import sha256
import json

from .component_model import require
from .guitar_candidate import GuitarPhysicsModel
from .guitar_scale import BridgeLoad, BridgeMode
from .luthier_loading_study import PROTOCOL, LoadingMeasurement
from .luthier_scale_trial import study_scale


def study_load():
    return BridgeLoad(tuple(BridgeMode(**row) for row in PROTOCOL['modes']))


class LoadingTrial:
    def __init__(self, measurement: LoadingMeasurement, load: BridgeLoad):
        self.measurement,self.load = measurement,load

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(),'Inconclusive. Bridge loading replay mismatch')
        base = GuitarPhysicsModel(scale=study_scale())
        after = self.measurement.measure(replace(base,bridge_load=self.load))
        zero = BridgeLoad(tuple(replace(m,shape=(0.,)*6) for m in self.load.modes))
        uncoupled = replace(base,bridge_load=zero)
        compile_modes = self.measurement.compiler.string_modes
        rows = []
        for old,new in zip(before['cases'],after['cases'],strict=True):
            require(all(old[k]==new[k] for k in ('string','fret','target_per_s')) and old['rms_error']>0,
                    'Inconclusive. Changed load reference')
            pitch = base.tuning[new['string']-1]+new['fret']
            voice = f"string-{new['string']}"
            parity = compile_modes(uncoupled,pitch,voice)==compile_modes(base,pitch,voice)
            ratio = new['rms_error']/old['rms_error']
            passed = (parity and new['unchanged_pitch'] and new['min_added']>=0
                      and ratio<=PROTOCOL['max_ratio'] and new['max_error']<=PROTOCOL['max_error_per_s'])
            rows.append(dict(before=old,after=new,zero_parity=parity,reduction=1-ratio,passed=passed))
        return dict(protocol=PROTOCOL,baseline_sha256=sha256(evidence).hexdigest(),cases=rows,
                    model=after['model'],compiler=after['compiler'],
                    verdict='verified' if all(row['passed'] for row in rows) else 'refuted')
