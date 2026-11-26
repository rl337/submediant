"""Immutable procedural recipe inventory; independent of fitting and corpus data."""
from dataclasses import dataclass,field
from importlib.resources import files
import json
from .component_model import identifier,integer,require,record,typed_tuple
from .song_model import Recipe
from .wiggle_vm import normalize_recipe,_plan
from .wire_format import MODAL_ENGINE,canonical_hash


def digest(value):
    require(isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value),'Invalid profile digest')
    return value


@dataclass(frozen=True)
class PinnedBarResponse:
    pitch: int
    mallet: str
    recipe: Recipe=field(metadata={'identity':False})  # verified content hash below owns identity
    recipe_sha256: str
    wav_sha256: str
    frames: int
    work: int
    def __post_init__(self):
        integer(self.pitch,65,83,'validated bar pitch')
        require(self.mallet in ('hardrubber','rosewood'),'Unknown mallet')
        require(isinstance(self.recipe,Recipe) and self.recipe.kind=='sound' and self.recipe.engine==MODAL_ENGINE,'Expected modal sound recipe')
        require(canonical_hash(self.recipe.to_wire())==digest(self.recipe_sha256),'Bar recipe pin mismatch')
        digest(self.wav_sha256)
        budget=[0,0];plan=_plan(self.recipe,{}, {},budget)
        require(self.frames==plan.frames and self.work==budget[1],'Bar planning metadata mismatch')
        integer(self.frames,1,32768,'finite bar response')


@dataclass(frozen=True)
class PinnedMalletProfile:
    id: str
    candidate: str
    source_freeze_sha256: str
    parameter_identity: str
    compiler: str
    hits: tuple[PinnedBarResponse,...]
    def __post_init__(self):
        identifier(self.id);typed_tuple(self,'hits',PinnedBarResponse)
        require(self.candidate=='empirical-tilt' and isinstance(self.compiler,str) and self.compiler,'Invalid effective profile')
        digest(self.source_freeze_sha256);digest(self.parameter_identity)
        require(len(self.hits)==38 and {(h.pitch,h.mallet) for h in self.hits}==
                {(p,m) for p in range(65,84) for m in ('hardrubber','rosewood')},'Incomplete pinned bar inventory')
    def hit(self,pitch,mallet):
        return next(h for h in self.hits if h.pitch==pitch and h.mallet==mallet)


def parse_xylophone_profile(raw):
    from .instrument_description import parse_json
    data=parse_json(raw)
    record(data,('format','version','id','candidate','freezeSha256','bridgeReportSha256','compiler',
                 'parameters','parameterIdentity','hits','qualification'))
    require(data['format']=='submediant.pinned-xylophone-profile' and type(data['version']) is int and data['version']==1,'Unsupported pinned profile')
    require(isinstance(data['hits'],list) and len(data['hits'])==38,'Invalid profile inventory')
    hits=[]
    for h in data['hits']:
        record(h,('pitch','mallet','recipe','recipeSha256','wavSha256'))
        recipe=Recipe.from_normalized(normalize_recipe(h['recipe']))
        budget=[0,0];plan=_plan(recipe,{}, {},budget)
        hits.append(PinnedBarResponse(h['pitch'],h['mallet'],recipe,h['recipeSha256'],h['wavSha256'],plan.frames,budget[1]))
    return PinnedMalletProfile(data['id'],data['candidate'],data['freezeSha256'],data['parameterIdentity'],data['compiler'],tuple(hits))


def load_xylophone_profile():
    return parse_xylophone_profile(files('submediant').joinpath('data/xylophone/effective-tilt-v2.json').read_text())


DEFAULT_XYLOPHONE_PROFILE=load_xylophone_profile()
