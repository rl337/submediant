"""CORE01. One basis for both active ports with the original mode count."""
from hashlib import sha256
import json
from statistics import median

from .component_model import require
from .luthier_preview_study import CENTERS, COUNT, PreviewMeasurement, run, score


class SharedBasis:
    def select(self,solver,system,first):
        basis = solver.basis(system,CENTERS,COUNT)
        return [basis,basis]


class PreviewTrial:
    def __init__(self, measurement: PreviewMeasurement, basis: SharedBasis):
        self.measurement,self.basis = measurement,basis

    def compare(self,raw):
        base = self.measurement.baseline()
        require(json.loads(raw)==base, 'Preview evidence mismatch')
        rows = []
        system = self.measurement.system()
        for old,(first,switch,target) in zip(base['cases'],self.measurement.cases(),strict=True):
            bases = self.basis.select(self.measurement.solver,system,first)
            require(all(b.shape[1]==COUNT for b in bases),'Changed budget')
            trace,jump = run(self.measurement.solver,system,bases,first,switch)
            rows.append(dict(before=old,jump=jump,jump_delta=jump-old['jump'],**score(trace,target,first)))
        reductions = {k: median(r['before'][k] for r in rows)-median(r[k] for r in rows)
                      for k in ('trace_error','quiet_error')}
        passed = min(reductions.values())>0 and all(r['jump']<1e-12 and r['jump_delta']<0 for r in rows)
        return dict(study=base['study'],cases=rows,median_reduction=reductions,
                    implementation=type(self.basis).__qualname__,baseline_sha256=sha256(raw).hexdigest(),
                    verdict='verified' if passed else 'refuted')


class PreviewStudyConfig:
    def get_preview_measurement_class(self): return PreviewMeasurement
    def get_preview_solver_class(self): return SharedBasis
    def get_preview_trial_class(self): return PreviewTrial

    def configure_preview(self):
        self.register(PreviewMeasurement,self.get_preview_measurement_class(),singleton=True)
        self.register(SharedBasis,self.get_preview_solver_class(),singleton=True)
        self.register(PreviewTrial,self.get_preview_trial_class(),singleton=True)
