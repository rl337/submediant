"""Immutable acoustic algorithm/profile pairs, independent of kit identities."""
from abc import ABC,abstractmethod
from dataclasses import dataclass
from importlib.resources import files
import json
from .component_model import RATE,identifier,number,require,integer


def vector(values,minimum,maximum):
    require(isinstance(values,(tuple,list)),'Expected acoustic coefficient vector')
    result=tuple(values)
    require(result and all(type(v) in (int,float) for v in result),'Invalid acoustic coefficients')
    for value in result: number(value,minimum,maximum,'acoustic coefficient')
    return result


def matrix(values,rows,columns,minimum=-160,maximum=80):
    require(isinstance(values,(tuple,list)) and len(values)==rows,'Invalid acoustic matrix rows')
    result=tuple(vector(row,minimum,maximum) for row in values)
    require(all(len(row)==columns for row in result),'Invalid acoustic matrix columns')
    return result


@dataclass(frozen=True)
class ProfileEvidence:
    source: str
    sha256: str
    qualification: str
    def __post_init__(self):
        require(isinstance(self.source,str) and len(self.source)>0,'Missing profile source')
        require(isinstance(self.sha256,str) and len(self.sha256)==64 and all(c in '0123456789abcdef' for c in self.sha256),'Invalid profile pin')
        require(isinstance(self.qualification,str) and bool(self.qualification),'Missing profile scope')


@dataclass(frozen=True)
class AcousticProfile(ABC):
    id: str
    evidence: ProfileEvidence
    frames: int
    @property
    @abstractmethod
    def algorithm(self): ...
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.evidence,ProfileEvidence),'Expected typed profile evidence')
        integer(self.frames,1200,120000,'procedural preparation frames')


@dataclass(frozen=True)
class BandProbeProfile(AcousticProfile):
    coefficients: tuple[float,...]
    fundamental: float
    algorithm='dot-band-probe-v1'
    def __post_init__(self):
        super().__post_init__();object.__setattr__(self,'coefficients',vector(self.coefficients,-60,60))
        require(len(self.coefficients)==16,'Expected 16 band-probe coefficients')
        require(all(self.coefficients[i]>0 for i in (0,1,2,3)),'Invalid band-probe timing')
        number(self.fundamental,20,(RATE/2-1)/7.51,'plate spectral anchor')


@dataclass(frozen=True)
class HatPairProfile(AcousticProfile):
    closed: BandProbeProfile
    opened: BandProbeProfile
    algorithm='dot-coupled-hat-v2'
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.closed,BandProbeProfile) and isinstance(self.opened,BandProbeProfile),'Expected open and closed hat profiles')
        require(self.closed.id!=self.opened.id,'Hat states need distinct profile identities')
        require(self.frames==max(self.closed.frames,self.opened.frames),'Hat lifetime/profile mismatch')


@dataclass(frozen=True)
class DensePlateProfile(AcousticProfile):
    base: tuple[tuple[float,...],...]
    attack: tuple[float,...]
    decay: tuple[tuple[float,...],...]
    attack_gain: float
    mode_share: tuple[float,...]
    algorithm='dot-dense-plate-v1'
    def __post_init__(self):
        super().__post_init__()
        object.__setattr__(self,'base',matrix(self.base,5,12));object.__setattr__(self,'decay',matrix(self.decay,5,12))
        object.__setattr__(self,'attack',vector(self.attack,-60,60));object.__setattr__(self,'mode_share',vector(self.mode_share,0,1))
        require(len(self.attack)==len(self.mode_share)==5,'Invalid plate bands')
        number(self.attack_gain,0,30,'attack calibration')


@dataclass(frozen=True)
class MembraneBandProfile(AcousticProfile):
    fundamental: float
    intercept: tuple[tuple[float,...],...]
    slope: tuple[tuple[float,...],...]
    gain: tuple[float,...]
    algorithm='dot-membrane-band-v1'
    def __post_init__(self):
        super().__post_init__();number(self.fundamental,20,999,'membrane reference frequency')
        require(self.frames>=14400,'Membrane calibration requires the complete 600 ms window')
        object.__setattr__(self,'intercept',matrix(self.intercept,6,6));object.__setattr__(self,'slope',matrix(self.slope,6,6))
        object.__setattr__(self,'gain',vector(self.gain,-100,100));require(len(self.gain)==2,'Invalid membrane gain calibration')


@dataclass(frozen=True)
class KickProfile(AcousticProfile):
    parameters: tuple[float,...]
    algorithm='dot-learned-kick-v1'
    def __post_init__(self):
        super().__post_init__();object.__setattr__(self,'parameters',vector(self.parameters,0,400))
        require(len(self.parameters)==8,'Invalid kick coefficient count')
        require(self.parameters[0]>0 and self.parameters[1]>0 and self.parameters[5]>0,'Invalid kick frequency/decay')


@dataclass(frozen=True)
class SnareProfile(AcousticProfile):
    accent: tuple[float,...]
    ghost: tuple[float,...]
    algorithm='dot-wired-snare-v1'
    def __post_init__(self):
        super().__post_init__()
        for name in ('accent','ghost'):
            object.__setattr__(self,name,vector(getattr(self,name),.01,4))
            require(len(getattr(self,name))==7,'Invalid snare coefficient count')


@dataclass(frozen=True)
class RockProfiles:
    hat: HatPairProfile
    crash: DensePlateProfile
    ride: DensePlateProfile
    high_tom: MembraneBandProfile
    low_tom: MembraneBandProfile
    floor_tom: MembraneBandProfile
    kick: KickProfile
    snare: SnareProfile


def load_rock_profiles():
    data=json.loads(files('submediant').joinpath('data/percussion/dot-rock-v2.json').read_text())
    def evidence(key,scope):
        source=data['sources'][key];return ProfileEvidence(source['path'],source['sha256'],scope)
    keys=('fast_rt60_s','slow_base_rt60_s','fast_rise_s','slow_rise_s','slow_gain','tick_gain','soft_knock_gain','ring_gain',
          'band_120_450_db','band_350_930_db','band_750_1700_db','band_1400_3100_db','band_2500_5100_db','band_4300_8100_db','band_7000_11300_db','slow_spectral_tilt_octaves')
    hats=[]
    for key,fund in (('closed-hat',1500),('open-hat',970)):
        raw=data['hats'][key]
        hats.append(BandProbeProfile('dot-'+key,evidence('hats','Combined hat sound; balanced closed-hat mic fit; not separate measured plates.'),round(raw['duration']*RATE),tuple(raw['parameters'][k] for k in keys),fund))
    plates=[]
    for key,share in (('crash',(.32,.35,.42,.39,.30)),('ride',(.42,.45,.52,.40,.23))):
        p=data['cymbals'][key]
        plates.append(DensePlateProfile('dot-'+key,evidence('cymbals','Fitted '+key+' response; alternate strike zones are authored adaptations.'),91200,p['base'],p['attack'],p['decay'],p['attack_gain_db_per_u'],share))
    toms=[]
    for key,id_,factor in (('htom_center','high-tom',1),('ltom_center','low-tom',1),('ltom_center','floor-tom',.625)):
        p=data['toms'][key]
        scope='Held-out center-tom response.' if factor==1 else 'Authored floor-tom transposition of the fitted low tom, not an independent measurement.'
        toms.append(MembraneBandProfile('dot-'+id_,evidence('toms',scope),14400,p['fund']*factor,p['intercept'],p['slope'],p['gain']))
    k=data['kick'];ordered=('main_low_hz','main_mid_hz','low_mode_gain','mid_mode_gain','upper_mode_gain','decay_scale','sub_gain','contact_gain')
    return RockProfiles(HatPairProfile('dot-hat-pair',hats[0].evidence,max(h.frames for h in hats),*hats),*plates,*toms,
        KickProfile('dot-kick',evidence('kick','Amen-informed alternate voice; no universal hardware claim.'),6960,tuple(k[n] for n in ordered)),
        SnareProfile('dot-snare',evidence('snare','Amen-informed accent/ghost voices; strength and articulation are separate.'),6240,
            (1.280205,1.738138,.633382,.72727,.629988,1.337359,1.066871),(.888136,1.720982,.610686,.72167,1.042431,1.347897,1.03909)))


ROCK_PROFILES=load_rock_profiles()
