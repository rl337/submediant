"""RE02. Apply AIR03's continuous lay and test two independent contact controls."""
from hashlib import sha256
import json
from math import cos, tau
from pathlib import Path

from .component_model import require
from .luthier_reed_resolution_study import PROTOCOL, ReedResolutionMeasurement, grid, static
from . import luthier_reed_trial as air_trial
from .luthier_reed_trial import ProgressiveContact


def adaptive(excess, phase):
    """Refine cells that can touch. The excess load has slope bounded by 0.5."""
    coarse, fine = PROTOCOL['steps'], PROTOCOL['fine_steps']
    h = tau/fine
    total = 0.
    hits = 0
    calls = 0
    for i in range(coarse):
        midpoint = excess+.5*(cos((i+.5)*tau/coarse-phase)-1)
        calls += 1
        if midpoint + .25*tau/coarse <= 0:
            continue
        for j in range(i*fine//coarse, (i+1)*fine//coarse):
            force = max(0., excess+.5*(cos((j+.5)*h-phase)-1))
            calls += 1
            hits += force > 0
            total += force
    return dict(impulse=h*total, duration=h*hits, evaluations=calls)


def quadrature(pulses):
    rows = []
    for row in pulses:
        new = adaptive(row['excess'], row['phase'])
        old_error = abs(row['coarse']['impulse']-row['exact'])
        error = abs(new['impulse']-row['exact'])
        rows.append(dict(**row, adaptive=new, error_reduction=old_error-error,
                         relative_error=error/row['exact'],
                         evaluations_saved=row['fine']['evaluations']-new['evaluations']))
    ok = (all(r['relative_error'] <= PROTOCOL['impulse_limit'] and r['evaluations_saved'] > 0
              for r in rows) and sum(r['error_reduction'] for r in rows)>0)
    return dict(cases=rows, verdict='verified' if ok else 'refuted')


def separation(before, contact):
    pairs = []
    for target, old, new in zip(before['target_gap'], before['control_gap'], static(contact), strict=True):
        error = abs(target['gap']-new['gap'])
        pairs.append(dict(target=target, before=old, after=new, gap_error=error,
                          reduction=abs(target['gap']-old['gap'])-error))
    gates = []
    for dry, wet in zip(pairs[::2], pairs[1::2], strict=True):
        a, b = dry['after'], wet['after']
        drop = a['drop']
        expected = .4*b['leak']*drop/(drop*drop+.0001)**.25
        gates.append(a['gap']==b['gap'] and abs(b['flow']-a['flow']-expected)<1e-12)
        if a['stop_force'] > 0:
            gates.append(a['gap']==a['flow']==0 and b['flow']>0)
    ok = (all(gates) and all(p['gap_error']<=PROTOCOL['gap_tolerance'] for p in pairs)
          and sum(p['reduction'] for p in pairs)>0)
    return dict(cases=pairs, verdict='verified' if ok else 'refuted')


class ReedResolutionTrial:
    def __init__(self, measurement: ReedResolutionMeasurement, contact: ProgressiveContact):
        self.measurement = measurement
        self.contact = contact

    def compare(self, evidence):
        before = json.loads(evidence)
        require(isinstance(before, dict) and before.get('protocol')==PROTOCOL
                and before==self.measurement.baseline(), 'Inconclusive. RE02 baseline mismatch')
        steps = quadrature(before['pulses'])
        gaps = separation(before, self.contact)
        pairs = []
        current = grid(self.contact, PROTOCOL['tolerances'][-1])
        for target, old, new in zip(before['reference'], before['control'], current, strict=True):
            previous = error = delta = None
            if target['state']=='active':
                require(old['state']=='active', 'Inconclusive. Missing control spectrum')
                previous = abs(old['upper_db']-target['upper_db'])
                if new['state']=='active':
                    error = abs(new['upper_db']-target['upper_db'])
                    delta = previous-error
            pairs.append(dict(target=target, before=old, after=new, previous_db=previous,
                              error_db=error, reduction_db=delta, matched=new['state']==target['state']))
        groups = []
        for leak in PROTOCOL['leaks']:
            selected = [p for p in pairs if p['target']['leak']==leak and p['previous_db'] is not None]
            initial = sum(p['previous_db'] for p in selected)/len(selected)
            errors = [p['error_db'] for p in selected if p['error_db'] is not None]
            complete = len(errors)==len(selected)
            final = sum(errors)/len(errors) if complete else None
            worst = max(errors) if complete else None
            groups.append(dict(leak=leak, scored=len(errors), expected=len(selected),
                               previous_mae_db=initial, mae_db=final, maximum_db=worst,
                               passed=complete and final<initial and worst<=PROTOCOL['max_error_db']))
        ok = (gaps['verdict']=='verified' and all(p['matched'] for p in pairs)
              and all(g['passed'] for g in groups))
        verdict = 'verified' if ok else 'refuted'
        if steps['verdict']!='verified':
            verdict = 'inconclusive'
        return dict(study=PROTOCOL['id'], implementation=self.contact.implementation_id,
                    baseline_sha256=sha256(evidence).hexdigest(),
                    air03_trial_sha256=sha256(Path(air_trial.__file__).read_bytes()).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    P71b=steps, P74b=gaps, pairs=pairs, groups=groups, verdict=verdict)
