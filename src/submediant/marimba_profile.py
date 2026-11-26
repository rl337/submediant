"""Lazy packaged effective marimba model and canonical float64 response pins."""
from dataclasses import dataclass
from importlib.resources import files
import json
import math
from .component_model import require,integer,identifier,typed_tuple,RATE,record


def response_frames(response):
    return max(math.ceil(m.t60_seconds*RATE) for m in response.modes)+max(2,math.ceil(12*response.contact_tau_seconds*RATE))-1


@dataclass(frozen=True)
class MarimbaHitPin:
    pitch: int
    frames: int
    float64le_sha256: str
    def __post_init__(self):
        integer(self.pitch,48,71,'marimba pitch');integer(self.frames,1,96287,'marimba response frames')
        require(isinstance(self.float64le_sha256,str) and len(self.float64le_sha256)==64
            and all(c in '0123456789abcdef' for c in self.float64le_sha256),'Invalid marimba response pin')


@dataclass(frozen=True)
class NativeMarimbaProfile:
    id: str
    model: object
    pins: tuple[MarimbaHitPin,...]
    numpy_version: str
    scipy_version: str
    def __post_init__(self):
        from .sonic_model import SonicModel
        identifier(self.id);require(isinstance(self.model,SonicModel),'Expected typed sonic model')
        typed_tuple(self,'pins',MarimbaHitPin)
        require(tuple(n.pitch for n in self.model.notes)==tuple(range(48,72)) and tuple(p.pitch for p in self.pins)==tuple(range(48,72)),'Expected complete C3–B4 marimba inventory')
        require(all(response_frames(n.response)==p.frames and len(n.response.modes)==3 for n,p in zip(self.model.notes,self.pins)),'Marimba response metadata mismatch')
        require(all(isinstance(v,str) and 0<len(v)<80 for v in (self.numpy_version,self.scipy_version)),'Missing numerical environment')
    def hit(self,pitch):return next(p for p in self.pins if p.pitch==pitch)
    def response(self,pitch):return next(n.response for n in self.model.notes if n.pitch==pitch)


def parse_marimba_profile(raw):
    from .instrument_description import parse_json
    from .sonic_model import SonicModel
    data=parse_json(raw)
    record(data,('format','version','id','model','pins','numpyVersion','scipyVersion','qualification'))
    require(data['format']=='submediant.pinned-marimba-profile' and type(data['version']) is int and data['version']==1,'Unsupported marimba profile')
    require(data['id']=='effective-marimba-register-v2','Unexpected marimba profile')
    require(isinstance(data['pins'],list) and len(data['pins'])==24,'Invalid marimba pin inventory')
    pins=[]
    for pin in data['pins']:
        record(pin,('pitch','frames','float64le_sha256'));pins.append(MarimbaHitPin(**pin))
    return NativeMarimbaProfile(data['id'],SonicModel.parse(json.dumps(data['model'])),tuple(pins),data['numpyVersion'],data['scipyVersion'])


def load_marimba_profile():
    return parse_marimba_profile(files('submediant').joinpath('data/marimba/register-v2.json').read_text())
