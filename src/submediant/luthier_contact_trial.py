"""Paired L2-C01 decision against preserved native evidence."""
from hashlib import sha256
import json

from .component_model import require
from .luthier_contact_study import ContactMeasurement, PROTOCOL, measure
from .luthier_decimation import ContactDesign


class ContactTrial:
    """Evaluate the injected filter design without modifying equipment defaults."""
    def __init__(self, baseline: ContactMeasurement, design: ContactDesign):
        self.baseline, self.design = baseline, design

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.baseline.baseline(), 'Inconclusive. Native replay mismatch')
        rows = []
        for old in before['cases']:
            contact = self.design.create(old['factor'])
            require(contact.resolution.factor == old['factor'] and contact.resolution.lowpass,
                    'Inconclusive. Changed contact clock or bypass')
            new = measure(contact,contact.coefficients())
            reduction = old['worst_stop_db']-new['worst_stop_db']
            passed = (reduction >= PROTOCOL['minimum_reduction_db']
                      and new['delay_frames'] == PROTOCOL['delay_frames']
                      and new['worst_pass_deviation_db'] <= PROTOCOL['max_fir_deviation_db']
                      and all(hit['relative_error'] <= PROTOCOL['max_relative_impulse_error']
                              and hit['extra_bins'] == PROTOCOL['extra_bins'] for hit in new['impulses']))
            rows.append(dict(before=old,after=new,reduction_db=reduction,passed=passed,
                             implementation=contact.implementation_identity()))
        return dict(protocol=PROTOCOL,baseline_sha256=sha256(evidence).hexdigest(),cases=rows,
                    verdict='verified' if all(row['passed'] for row in rows) else 'refuted')
