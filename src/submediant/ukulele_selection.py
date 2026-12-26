"""Offline matching of a trusted ukulele selection to a native equipment slot."""
from dataclasses import dataclass
from pyiv import Config

from .instrument_candidate import InstrumentCandidate
from .physical_modeler import ModelingRequest
from .ukulele_equipment import UkuleleDefinition
from .ukulele_profile import UkuleleProfile


@dataclass(frozen=True)
class UkuleleSelection:
    """Persist these identities from an approved, uncalibrated assembly."""
    request: str
    candidate: str
    profile: str
    slot: str


class UkuleleSelectionGuard:
    """A matching slot and waveform do not identify a modeling request."""
    def matches(self, selection: UkuleleSelection, request: ModelingRequest,
                candidate: InstrumentCandidate, equipment: UkuleleDefinition) -> bool:
        return (isinstance(request.hypothesis, UkuleleProfile)
                and isinstance(candidate.model, UkuleleProfile)
                and request.method == "none" and request.resonance is None and candidate.resonance is None
                and selection.request == request.identity == candidate.request_identity
                and selection.candidate == candidate.identity
                and selection.profile == request.hypothesis.identity == candidate.model.identity
                and selection.profile == equipment.body_profile.identity
                and equipment.id == selection.slot and equipment.body == "warm"
                and equipment.level.as_dsp_float() == 1.)


class UkuleleSelectionConfig(Config):
    def get_ukulele_selection_guard_class(self): return UkuleleSelectionGuard

    def configure(self):
        super().configure()
        self.register(UkuleleSelectionGuard, self.get_ukulele_selection_guard_class(), singleton=True)
