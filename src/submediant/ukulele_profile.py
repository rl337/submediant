"""Authored effective ukulele priors; no measured dimensions or body claim."""
from dataclasses import dataclass
from importlib.resources import files
from .component_model import number,integer,require,typed_tuple,identity
from .instrument_description import parse_json,fields


@dataclass(frozen=True)
class UkuleleBodyMode:
    frequency_hz: float
    t60_seconds: float
    weight: float
    def __post_init__(self):
        number(self.frequency_hz,80,8000,'body frequency');number(self.t60_seconds,.01,.15,'body envelope T60')
        number(self.weight,0,1,'body L1 weight')


@dataclass(frozen=True)
class UkuleleProfile:
    tuning: tuple[int,...]=(67,60,64,69)
    frets: int=12
    modes: int=24
    pluck_fraction: float=.2
    contact_width: float=.035
    fundamental_t60_seconds: float=1.8
    damping_slope: float=.025
    force_scale: float=.014
    release_frames: int=360
    body_frames: int=4096
    body_dry: float=.65
    body_modes: tuple[UkuleleBodyMode,...]=(UkuleleBodyMode(280,.09,.12),UkuleleBodyMode(620,.065,.1),UkuleleBodyMode(1250,.04,.08),UkuleleBodyMode(2450,.025,.05))
    qualification: str='Authored normalized endpoint-force proxy and one-way body filter; unmeasured and uncalibrated. Length, tension, density, bridge coupling and microphone response unknown.'
    def __post_init__(self):
        require(isinstance(self.tuning,(list,tuple)) and tuple(self.tuning)==(67,60,64,69),'Expected reentrant G4 C4 E4 A4 tuning')
        object.__setattr__(self,'tuning',tuple(self.tuning))
        for pitch in self.tuning:integer(pitch,0,127,'open pitch')
        integer(self.frets,1,12,'fret limit');integer(self.modes,1,31,'mode count')
        number(self.pluck_fraction,.08,.45,'relative speaking-length pluck position');number(self.contact_width,.01,.1,'effective spatial smoothing')
        number(self.fundamental_t60_seconds,.2,3,'effective fundamental T60');number(self.damping_slope,0,.2,'damping slope')
        number(self.force_scale,.001,.02,'fixed normalized force scale');integer(self.release_frames,24,720,'release frames')
        integer(self.body_frames,256,4096,'body support');number(self.body_dry,0,1,'body dry weight')
        typed_tuple(self,'body_modes',UkuleleBodyMode)
        require(1<=len(self.body_modes)<=8 and self.body_dry+sum(m.weight for m in self.body_modes)<=1,'Body L1 gain budget exceeded')
        require(isinstance(self.qualification,str) and 0<len(self.qualification)<=2000,'Missing effective-model evidence')
    @property
    def identity(self):return identity(self)


def load_ukulele_profile():
    data=parse_json(files('submediant').joinpath('data/ukulele/effective-v1.json').read_text())
    fields(data,('format','version','dimensions','profile'),'ukulele profile')
    require(data['format']=='submediant.effective-ukulele' and type(data['version']) is int and data['version']==1,'Unsupported ukulele profile')
    fields(data['dimensions'],('length_m','tension_n','linear_density_kg_m'),'physical unknowns')
    require(all(v is None for v in data['dimensions'].values()),'This profile does not infer physical dimensions')
    p=data['profile'];fields(p,tuple(UkuleleProfile.__dataclass_fields__),'effective ukulele parameters')
    require(isinstance(p['body_modes'],list) and 1<=len(p['body_modes'])<=8,'Invalid body modes')
    modes=[]
    for m in p['body_modes']:
        fields(m,('frequency_hz','t60_seconds','weight'),'body mode');modes.append(UkuleleBodyMode(**m))
    return UkuleleProfile(**dict(p,body_modes=tuple(modes)))
