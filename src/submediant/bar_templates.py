"""Backend-preserving, offline bar snapshots; no inferred geometry or DSP conversion."""
from dataclasses import dataclass
from .component_model import require
from .instrument_description import canonical_json,parse_json,fields
from .sonic_model import digest

BACKENDS=('float-response-bank','integer-wiggle-modal-bank')

def bar_parameters(data):
    require(isinstance(data,dict) and set(data)<={'representation','backend','artifact'},'Unknown bar template parameter')
    if 'representation' in data:require(data['representation']=='struck-modal-response','Unsupported bar representation')
    if 'backend' in data:require(data['backend'] in BACKENDS,'Unsupported bar backend')
    if 'artifact' in data:require(isinstance(data['artifact'],dict),'Expected complete atomic bar artifact')
    return data

@dataclass(frozen=True)
class ResolvedBarTemplate:
    backend: str
    artifact_json: str
    def __post_init__(self):
        require(self.backend in BACKENDS,'Unsupported bar backend')
        object.__setattr__(self,'artifact_json',canonical_json(parse_json(self.artifact_json)))
        self.profile() # Validate native inventory, identities and resource plans before rendering.
    def profile(self):
        if self.backend=='float-response-bank':
            from .marimba_profile import parse_marimba_profile
            return parse_marimba_profile(self.artifact_json)
        from .xylophone_profile import parse_xylophone_profile
        return parse_xylophone_profile(self.artifact_json)
    def payload(self):return dict(representation='struck-modal-response',backend=self.backend,artifact=parse_json(self.artifact_json))
    @property
    def identity(self):return digest(self.payload())
    def modeling_hypothesis(self):
        require(self.backend=='float-response-bank','Integer Wiggle bar supports native audition only; float modeler conversion is unsupported')
        return self.profile().model
    @classmethod
    def parse(cls,data):
        fields(data,('representation','backend','artifact'),'resolved bar template');bar_parameters(data)
        return cls(data['backend'],canonical_json(data['artifact']))
