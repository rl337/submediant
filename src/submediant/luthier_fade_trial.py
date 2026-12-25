"""CORE05. Retest the unchanged W01 switch under a separate frozen criterion."""
from hashlib import sha256
import json
from pathlib import Path

from .component_model import require
from .luthier_fault_trial import SmoothSwitch
from .luthier_fade_study import FadeMeasurement, PROTOCOL, W01


class FadeTrial:
    def __init__(self, measurement: FadeMeasurement, switch: SmoothSwitch):
        self.measurement, self.switch = measurement, switch

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'Fade evidence mismatch')
        observed = self.measurement.measure(self.switch)
        cases = []
        for a,b in zip(before['cases'],observed,strict=True):
            for k in ('mint_sha256','target_sha256','string','domain','condition'):
                require(a[k]==b[k], 'Unpaired condition')
            comparisons = []
            for old,new in zip(a['positions'],b['positions'],strict=True):
                require(old['start']==new['start'] and old['valid'], 'Unpaired phase')
                comparisons.append(dict(**new, abrupt_fs=old['step_fs'],
                    delta_fs=new['step_fs']-old['step_fs'],
                    ratio_gate=new['step_fs']<=W01['max_ratio']*old['step_fs'],
                    passed=new['valid'] and new['step_fs']<=PROTOCOL['absolute_limit_fs']))
            worst = max(r['step_fs'] for r in comparisons)
            control = max(r['abrupt_fs'] for r in comparisons)
            cases.append(dict(string=a['string'],domain=a['domain'],positions=comparisons,
                              worst_fs=worst,worst_abrupt_fs=control,
                              passed=worst<control and all(r['passed'] for r in comparisons)))
        return dict(protocol=PROTOCOL, cases=cases, baseline_sha256=sha256(raw).hexdigest(),
                    implementation=self.switch.implementation_id,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(row['passed'] for row in cases) else 'refuted')
