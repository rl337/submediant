"""CORE08 and CORE09. Reduce the studio body model and compare paired edits."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

import numpy as np

from .component_model import identity, require
from .luthier_playback_budget_study import (EDITS, PROTOCOL, BudgetEdit, PlaybackBudgetConfig,
                                            PlaybackBudgetMeasurement)


class BudgetReduction:
    def count(self, edit: BudgetEdit):
        return 16 if edit.study == 'CORE08' else 5


def elapsed(timings):
    require(len(timings)==2 and all(len(case)==PROTOCOL['repetitions'] for case in timings),
            'Incomplete playback timing series')
    samples = [sample for case in timings for sample in case]
    for sample in samples:
        require(all(type(t) is int and t>0 for t in sample.values()) and
                sample['total_ns']==sample['build_ns']+sample['render_ns'], 'Invalid playback time')
    return [s['total_ns'] for s in samples]


def relative(estimate, target):
    scale = float(np.linalg.norm(target))
    require(scale>0,'Inconclusive. Missing detailed response or edit')
    return float(np.linalg.norm(estimate-target))/scale


class PlaybackBudgetTrial:
    def __init__(self, measurement: PlaybackBudgetMeasurement, reduction: BudgetReduction):
        self.measurement, self.reduction = measurement, reduction

    def pair(self, edit, group, timings, signals):
        retained = self.reduction.count(edit)
        data, runs, preview = self.measurement.measure(edit, retained, PROTOCOL['repetitions'])
        for old, new in zip(group['cases'],data['cases'],strict=True):
            require(all(old[key]==new[key] for key in ('gesture','frames','value')),
                    'Inconclusive. Unmatched studio controls')
        before, after = elapsed(timings), elapsed(runs)
        signal_error = [relative(x,y) for x,y in zip(preview,signals,strict=True)]
        change, target = preview[1]-preview[0], signals[1]-signals[0]
        edit_error = relative(change,target)
        changed = bool(change.any())
        passed = (changed and retained < edit.full_count and max(after)<=PROTOCOL['limit_ns']
                  and max(signal_error)<PROTOCOL['max_signal_error']
                  and edit_error<PROTOCOL['max_edit_error'])
        return dict(data, timings=runs, retained=retained, full=edit.full_count,
                    signal_error=signal_error, edit_error=edit_error, edit_changed=changed,
                    full_max_ns=max(before), preview_max_ns=max(after),
                    full_median_ns=median(before), preview_median_ns=median(after),
                    delta_ns=[b-a for a,b in zip(before,after,strict=True)],
                    under_one_second=sum(t<1_000_000_000 for t in after), passed=passed)

    def compare(self, raw):
        baseline = json.loads(raw)
        require(baseline.get('timing_sha256')==identity(baseline.get('timings')),
                'Playback timing mismatch')
        current, signals = self.measurement.baseline(repeats=1)
        current.update(timings=baseline['timings'],timing_sha256=baseline['timing_sha256'])
        require(current==baseline,'Playback baseline mismatch')
        paired = [self.pair(*args) for args in zip(EDITS,baseline['groups'],baseline['timings'],
                                                    signals,strict=True)]
        verdicts = {g['study']:'verified' if g['passed'] else 'refuted' for g in paired}
        return dict(baseline,paired=paired,verdicts=verdicts,baseline_sha256=sha256(raw).hexdigest(),
                    implementation=type(self.reduction).__qualname__,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(g['passed'] for g in paired) else 'refuted')


class PlaybackBudgetTrialConfig(PlaybackBudgetConfig):
    def get_budget_reduction_class(self): return BudgetReduction
    def get_playback_budget_trial_class(self): return PlaybackBudgetTrial

    def configure(self):
        super().configure()
        self.register(BudgetReduction,self.get_budget_reduction_class(),singleton=True)
        self.register(PlaybackBudgetTrial,self.get_playback_budget_trial_class(),singleton=True)
