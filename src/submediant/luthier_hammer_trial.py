"""Opt-in L2-H01 intervention and paired decision. No playback changes."""
from hashlib import sha256
import json

from .luthier_contact import HammerContact, ContactResolution

from .luthier_hammer_study import HammerStudy, PROTOCOL, measure, reference
from .piano_hammer import PianoHammer


class HammerTrial:
    """Check the saved baseline against native replay before paired evaluation."""

    def __init__(self, study: HammerStudy, contact: HammerContact):
        self.contact = contact
        self.study = study

    def compare(self, evidence: bytes):
        if self.contact.resolution != ContactResolution():
            raise ValueError("Inconclusive. Changed contact resolution")
        before = json.loads(evidence)
        if before != self.study.baseline():
            raise ValueError('Inconclusive. Saved baseline differs from unchanged replay')
        hammer = PianoHammer()
        rows = []
        for old in before['cases']:
            hz, velocity = old['hz'], old['velocity']
            new = measure(self.contact.force(hammer, hz, velocity), reference(hammer, hz, velocity))
            ratio = new['force_error']/old['force_error']
            passed = (ratio <= PROTOCOL['maximum_force_error_ratio']
                      and new['impulse_error'] <= PROTOCOL['maximum_impulse_error'])
            rows.append(dict(before=old, after=new, force_error_ratio=ratio,
                             force_delta=new['force_error']-old['force_error'],
                             impulse_delta=new['impulse_error']-old['impulse_error'], passed=passed))
        verdict = 'verified' if all(row['passed'] for row in rows) else 'refuted'
        return dict(protocol=PROTOCOL, baseline_sha256=sha256(evidence).hexdigest(),
                    cases=rows, verdict=verdict)
