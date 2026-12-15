"""Portable exact-pitch sonic models. No fitting, corpus or beam-solver imports."""
from dataclasses import dataclass,asdict
from hashlib import sha256
from pyiv import Config
from .component_model import require,integer,number,identifier,typed_tuple
from .instrument_description import parse_json,fields,canonical_json
from .struck_bar_response import EffectiveMode,StruckBarResponse,StruckBarRenderer


def digest(value):return sha256(canonical_json(value).encode()).hexdigest()


def evidence(value):
    require(isinstance(value,str) and 0<len(value.strip())<=2000,'Expected bounded evidence text')
    return value


def hash_value(value):
    require(isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value),'Expected SHA-256')
    return value


@dataclass(frozen=True)
class SonicNote:
    """One MIDI-pitch anchor and its resolved struck-bar response.

    The response contains frequencies, modal gains, decay and contact behavior;
    the note does not contain a score onset or performance velocity. Sparse anchor
    sets remain explicit rather than implying arbitrary-pitch interpolation."""
    pitch: int
    response: StruckBarResponse
    def __post_init__(self):
        integer(self.pitch,0,127,'model MIDI pitch')
        require(isinstance(self.response,StruckBarResponse),'Expected concrete response')
        frequencies=[m.frequency_hz for m in self.response.modes]
        require(all(a<b for a,b in zip(frequencies,frequencies[1:])),'Modes must be ordered')
        require(sum(abs(m.amplitude) for m in self.response.modes)*self.response.level<=.95,'Model lacks conservative strike headroom')


@dataclass(frozen=True)
class SonicModel:
    """Frozen struck-bar note responses with request identity and qualification.

    Each SonicNote binds a MIDI pitch to a concrete modal response. Unknown geometry
    cannot be recovered from this representation. Serialize for corpus-independent
    playback and preserve the request hash when comparing derived models. This
    container is distinct from equipment placement and performance velocity."""
    model_id: str
    notes: tuple[SonicNote,...]
    request_sha256: str
    qualification: str
    def __post_init__(self):
        identifier(self.model_id);typed_tuple(self,'notes',SonicNote)
        require(1<=len(self.notes)<=24 and len({n.pitch for n in self.notes})==len(self.notes),'Expected 1–24 distinct exact pitches')
        object.__setattr__(self,'notes',tuple(sorted(self.notes,key=lambda n:n.pitch)))
        hash_value(self.request_sha256);evidence(self.qualification)
    def payload(self):
        return dict(format='submediant.sonic-model',version=1,sampleRate=24000,
            renderer=StruckBarRenderer.implementation_id,modelId=self.model_id,
            notes=[dict(pitch=n.pitch,response=asdict(n.response)) for n in self.notes],
            requestSha256=self.request_sha256,qualification=self.qualification)
    @property
    def identity(self):return digest(self.payload())
    def to_json(self):return canonical_json(dict(self.payload(),identity=self.identity))
    @classmethod
    def parse(cls,payload):
        data=parse_json(payload)
        fields(data,('format','version','sampleRate','renderer','modelId','notes','requestSha256','qualification','identity'),'sonic model')
        require(data['format']=='submediant.sonic-model' and type(data['version']) is int and data['version']==1
                and type(data['sampleRate']) is int and data['sampleRate']==24000
                and data['renderer']==StruckBarRenderer.implementation_id,'Unsupported sonic model format or renderer')
        require(isinstance(data['notes'],list) and 1<=len(data['notes'])<=24,'Expected bounded notes')
        notes=[]
        for row in data['notes']:
            fields(row,('pitch','response'),'sonic note');r=row['response']
            fields(r,('modes','contact_tau_seconds','evidence','level','version'),'response')
            require(isinstance(r['modes'],list) and 1<=len(r['modes'])<=8,'Expected bounded modes')
            modes=[]
            for m in r['modes']:
                fields(m,('frequency_hz','amplitude','t60_seconds'),'mode');modes.append(EffectiveMode(**m))
            notes.append(SonicNote(row['pitch'],StruckBarResponse(tuple(modes),r['contact_tau_seconds'],r['evidence'],r['level'],r['version'])))
        result=cls(data['modelId'],tuple(notes),data['requestSha256'],data['qualification'])
        require(result.identity==data['identity'],'Sonic model identity mismatch')
        return result


class SonicModelRenderer:
    implementation_id='submediant.sonic-model-renderer-v1'
    def __init__(self,renderer: StruckBarRenderer):self.renderer=renderer
    def implementation_identity(self):
        values=(self.implementation_id,self.renderer.implementation_id)
        require(all(isinstance(v,str) and v.strip() for v in values),'Sonic renderers require implementation identities')
        return values
    def render(self,model,pitch,strength=1.):
        require(isinstance(model,SonicModel),'Expected sonic model');integer(pitch,0,127,'MIDI pitch')
        number(strength,0,1,'strike strength')
        note=next((n for n in model.notes if n.pitch==pitch),None)
        require(note is not None,'Pitch unavailable; this model does not extrapolate')
        return self.renderer.render(note.response).samples*strength


class SonicModelConfig(Config):
    """Compose portable exact-pitch sonic models. no fitting, corpus or beam-solver imports.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_struck_bar_renderer_class()``: ``StruckBarRenderer``.
        * ``get_sonic_model_renderer_class()``: ``SonicModelRenderer``."""
    def get_struck_bar_renderer_class(self):return StruckBarRenderer
    def get_sonic_model_renderer_class(self):return SonicModelRenderer
    def configure(self):
        self.register(StruckBarRenderer,self.get_struck_bar_renderer_class(),singleton=True)
        self.register(SonicModelRenderer,self.get_sonic_model_renderer_class(),singleton=True)
