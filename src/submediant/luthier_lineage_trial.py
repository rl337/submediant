"""Offline selection guard. The trusted manifest travels with the intended request."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json

from .component_model import require
from .instrument_candidate import InstrumentCandidate
from .luthier_lineage_study import LineageMeasurement, replay, requests
from .physical_modeler import ModelingRequest, PhysicalModelerConfig
from .ukulele_equipment import UkuleleDefinition


@dataclass(frozen=True)
class Selection:
    request: str
    candidate: str
    assembly: str
    slot: str


class SelectionGuard:
    def matches(self, pin: Selection, request: ModelingRequest, candidate: InstrumentCandidate,
                equipment: UkuleleDefinition):
        return (pin.request == request.identity == candidate.request_identity and
                pin.candidate == candidate.identity and equipment.id == pin.slot and
                pin.assembly == request.hypothesis.identity == candidate.model.identity ==
                equipment.body_profile.identity and equipment.level.as_dsp_float() == 1)


class LineageTrial:
    def __init__(self, measurement: LineageMeasurement, guard: SelectionGuard):
        self.measurement, self.guard = measurement, guard

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw) == base, 'Incompatible provenance evidence')
        inputs = requests()
        built = [self.measurement.build(r) for r in inputs]
        results = []
        for i, (request, row) in enumerate(zip(inputs, base['cases'], strict=True)):
            pin = Selection(row['request'], row['candidate'], row['assembly'], row['slot'])
            candidate, selected = built[i]
            accepted = [self.guard.matches(pin, request, c, d) for c, d in built]
            requests_ok = [self.guard.matches(pin, r, candidate, selected) for r in inputs]
            profiles = [self.guard.matches(pin, request, candidate, d) for _, d in built]
            alternatives = [replace(selected, body='bright'), replace(selected, level=.5),
                            replace(selected, id='other-slot')]
            swaps = [self.guard.matches(pin, request, candidate, d) for d in alternatives]
            observed = replay(self.measurement.service.factory.ukulele.create(selected)) if accepted[i] else None
            expected = [i == j for j in range(len(inputs))]
            passed = (accepted == requests_ok == expected and not any(swaps) and
                      profiles == [r.hypothesis == request.hypothesis for r in inputs]
                      and observed == row['replay'])
            results.append(dict(before=row, accepted=accepted, request_matches=requests_ok,
                                profile_matches=profiles, swaps=swaps, replay=observed, passed=passed))
        return dict(study=base['study'], cases=results, baseline_sha256=sha256(raw).hexdigest(),
                    guard=type(self.guard).__qualname__,
                    verdict='verified' if all(r['passed'] for r in results) else 'refuted')


class LineageConfig(PhysicalModelerConfig):
    def get_selection_guard_class(self): return SelectionGuard
    def get_lineage_measurement_class(self): return LineageMeasurement
    def get_lineage_trial_class(self): return LineageTrial

    def configure(self):
        super().configure()
        self.register(SelectionGuard, self.get_selection_guard_class(), singleton=True)
        self.register(LineageMeasurement, self.get_lineage_measurement_class(), singleton=True)
        self.register(LineageTrial, self.get_lineage_trial_class(), singleton=True)
