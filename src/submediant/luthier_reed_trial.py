"""AIR03. Replace one point of contact with continuous engagement."""
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path

from .component_model import require
from .luthier_reed_study import ReedMeasurement, score, simulate


class ProgressiveContact:
    implementation_id = 'reed-continuous-lay-v1'

    def closure(self, drop):
        if drop <= .70:
            return drop
        if drop >= 1.15:
            return (drop+.85)/2
        # Uniform engagement. Force = closure + (closure-.70)^2/.60.
        return .40 + sqrt(.09+.60*(drop-.70))


class ReedTrial:
    def __init__(self, measurement: ReedMeasurement, contact: ProgressiveContact):
        self.measurement = measurement
        self.contact = contact

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(), 'Inconclusive. Reed baseline mismatch')
        control = before['control']
        trial = score(before['target'], simulate(self.contact))
        pairs = []
        for old, new in zip(control['cases'], trial['cases'], strict=True):
            delta = None
            if 'error_db' in old and 'error_db' in new:
                delta = old['error_db']-new['error_db']
            pairs.append(dict(pa=old['pa'], leg=old['leg'], before_state=old['state'],
                              after_state=new['state'], error_reduction_db=delta))
        reduction = None
        if trial['scored'] == control['scored']:
            reduction = control['mae_db']-trial['mae_db']
        gates = {'spectrum': reduction is not None and reduction > before['gate_db']}
        for key in ('failed', 'squeals', 'onset_pa_error', 'extinction_pa_error'):
            gates[key] = trial[key] is not None and trial[key] <= control[key]
        return dict(study=before['study'], implementation=self.contact.implementation_id,
                    baseline_sha256=sha256(evidence).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    trial=trial, pairs=pairs, reduction_db=reduction, gates=gates,
                    verdict='verified' if all(gates.values()) else 'refuted')
