"""RE10. Separate the WIND08 ideal reactive null from measurable changes."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_bell_load_study import K, TUBE, X
from .luthier_bell_load_trial import BellLoadTrial


PROTOCOL = dict(id='RE10-v1', scaled_floor=1e-9, max_inlet_relative=1e-10,
                hypothesis='Inverting the inlet preserves the prescribed load above the '
                           'scaled floor. The ideal control independently matches i tan(kL).',
                rule='Retain P62a thresholds and strict improvements except at the ideal '
                     'reactance null, where both old and new errors must stay below the floor.')


class BellResolution:
    def __init__(self, original: BellLoadTrial):
        self.original = original

    def compare(self, raw):
        frozen = self.original.measurement.baseline()
        evidence = (json.dumps(frozen,indent=2,allow_nan=False)+'\n').encode()
        prior = self.original.compare(evidence)
        require(json.loads(raw)==prior, 'RE10 paired report mismatch')
        solver = self.original.solver
        floor = PROTOCOL['scaled_floor']
        rows = []
        for row in prior['cases']:
            kind = row['kind']
            observed,_ = solver.observe(kind,1.,False)
            # Invert the transfer matrix directly, independently of the reflectance meter.
            c,s = np.cos(K*TUBE.length_m), 1j*np.sin(K*TUBE.length_m)
            residual = (c*observed-s)/(c-s*observed)-solver.terminal(kind)
            inversion = float(max(max(abs(residual.real/X**2)),max(abs(residual.imag/X))))
            before, after = prior['controls'][kind],row['after']
            ok = (inversion<=floor and after['peak_reflection']<=1+1e-12 and
                  after['resistance_error']<=.01 and row['delta']['resistance_error']<0)
            analytic = None
            if kind=='release':
                target = 1j*np.tan(K*TUBE.length_m)
                analytic = float(max(abs(observed/target-1)))
                ok &= (analytic<=PROTOCOL['max_inlet_relative'] and
                       max(before['reactance_error'], after['reactance_error'])<=floor)
            else:
                ok &= after['reactance_error']<=.01 and row['delta']['reactance_error']<0
            rows.append(dict(kind=kind,original=row,scaled_inversion_error=inversion,
                             ideal_relative_error=analytic,passed=ok))
        return dict(protocol=PROTOCOL, original_verdict=prior['verdicts']['P62a'],cases=rows,
                    implementation=type(solver).__qualname__,baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(r['passed'] for r in rows) else 'refuted')


class BellResolutionConfig:
    def get_bell_resolution_class(self): return BellResolution

    def configure_bell_resolution(self):
        self.register(BellResolution,self.get_bell_resolution_class(),singleton=True)
