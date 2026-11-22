"""Offline fixed-topology bar compiler; no general graph engine or physics solver.

Free-free Euler–Bernoulli bending is a prior, not an undercut bar model.
The four non-rigid roots solve cos(beta)*cosh(beta)=1. No Ringtrue code is used.
"""
from dataclasses import dataclass, asdict
from hashlib import sha256
import math

from .component_model import RATE, number, require, typed_tuple
from .instrument_description import InstrumentDescription, canonical_json, parse_json, fields

BEAM_ROOTS=(4.730040744862704,7.853204624095838,10.995607838001671,14.137165491257464)


@dataclass(frozen=True)
class BarFamilyArchitecture:
    version: str='free-free-modal-bank-v1'
    primitive: str='finite-damped-sine-v1'
    mode_limit: int=4
    sample_rate: int=RATE
    def __post_init__(self):
        require(self.version=='free-free-modal-bank-v1' and self.primitive=='finite-damped-sine-v1'
                and type(self.mode_limit) is int and self.mode_limit==4
                and type(self.sample_rate) is int and self.sample_rate==RATE,'Unsupported bar architecture')


@dataclass(frozen=True)
class EffectiveBarProfile:
    """Effective coefficients, never substituted for physical measurements.

    source_pins are (recording URL, SHA-256, permission-source URL) tuples.
    Pitch split membership is frozen before fitting; no runtime audio references.
    """
    status: str='unfitted-prior'
    evidence: str='Authored damping/amplitude prior, not measured concert-xylophone physics.'
    gains: tuple[float,...]=(1.,.3,.16,.07)
    t60_seconds: tuple[float,...]=(.5,.25,.16,.1)
    ratios: tuple[float,...]=tuple((b/BEAM_ROOTS[0])**2 for b in BEAM_ROOTS)
    tuning_cents: float=0.
    source_pins: tuple[tuple[str,str,str],...]=()
    train_pitches: tuple[int,...]=()
    validation_pitches: tuple[int,...]=()
    test_pitches: tuple[int,...]=()

    def __post_init__(self):
        require(self.status in ('unfitted-prior','audio-only-fit'),'Unsupported calibration status')
        number(self.tuning_cents,-50,50,'effective tuning cents')
        require(isinstance(self.evidence,str) and 0<len(self.evidence)<=2000,'Missing effective profile qualification')
        for name,lo,hi in (('gains',0,1),('t60_seconds',.02,2),('ratios',1,30)):
            values=getattr(self,name)
            require(isinstance(values,(list,tuple)) and len(values)==4,f'Expected four {name}')
            for v in values: number(v,lo,hi,name)
            object.__setattr__(self,name,tuple(values))
        require(self.gains[0]>0 and self.ratios[0]==1 and all(a<b for a,b in zip(self.ratios,self.ratios[1:])),
                'Expected audible fundamental and increasing modal ratios')
        require(isinstance(self.source_pins,(tuple,list)) and len(self.source_pins)<=128,'Invalid profile sources')
        pins=[]
        for pin in self.source_pins:
            require(isinstance(pin,(tuple,list)) and len(pin)==3,'Expected source URL, SHA-256, permission URL')
            url,digest,permission=pin
            require(all(isinstance(v,str) and 0<len(v)<=2000 for v in pin),'Invalid source pin fields')
            require(len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'Invalid recording SHA-256')
            pins.append(tuple(pin))
        object.__setattr__(self,'source_pins',tuple(pins))
        pitches=[]
        for name in ('train_pitches','validation_pitches','test_pitches'):
            values=getattr(self,name)
            require(isinstance(values,(tuple,list)) and len(values)<=56,'Invalid pitch split')
            require(all(type(p) is int and 53<=p<=108 for p in values) and len(set(values))==len(values),'Invalid split pitch')
            object.__setattr__(self,name,tuple(values));pitches.extend(values)
        require(len(set(pitches))==len(pitches),'Calibration pitch splits overlap')
        if self.status=='audio-only-fit':
            require(self.source_pins and self.train_pitches and self.validation_pitches and self.test_pitches,
                    'Audio-only fit requires source pins and disjoint train/validation/test pitches')
        else:
            require(not self.source_pins and not pitches,'Unfitted prior cannot claim a recording calibration')


@dataclass(frozen=True)
class BarMode:
    frequency_hz: float
    gain: float
    t60_seconds: float
    beta: float


@dataclass(frozen=True)
class CompiledBar:
    id: str
    pitch: int
    predicted_hz: float | None
    target_hz: float
    modes: tuple[BarMode,...]
    frames: int


@dataclass(frozen=True)
class CompiledXylophone:
    spec: InstrumentDescription
    family: BarFamilyArchitecture
    profile: EffectiveBarProfile
    policy: str
    level: float
    bars: tuple[CompiledBar,...]
    limitations: tuple[str,...]

    def __post_init__(self):
        require(isinstance(self.spec,InstrumentDescription) and isinstance(self.family,BarFamilyArchitecture)
                and isinstance(self.profile,EffectiveBarProfile),'Expected typed compiler artifacts')
        number(self.level,0,.25,'compiled level')
        require(self.policy in ('require-geometry','pitch-anchored-prior'),'Unsupported generation policy')
        typed_tuple(self,'bars',CompiledBar);typed_tuple(self,'limitations',str)
        # Public construction/replace cannot inject unvalidated executable graph fields.
        expected,limits=generate_bars(self.spec,self.profile,self.policy)
        require(self.bars==expected and self.limitations==limits,'Compiled graph disagrees with its source artifacts')

    @property
    def identity(self): return sha256(self.to_json().encode()).hexdigest()

    def frames_for(self,events,authored_frames):
        from .component_model import integer,MAX_FRAMES
        from .xylophone_runtime import BarStrike
        integer(authored_frames,1,MAX_FRAMES,'authored duration')
        require(isinstance(events,(tuple,list)) and len(events)<=4096 and all(isinstance(e,BarStrike) for e in events),
                'Expected at most 4096 typed strikes')
        by_id={b.id:b for b in self.bars}
        require(all(e.target in by_id and e.frame<authored_frames for e in events),'Strike outside authored duration or unknown target')
        return max([authored_frames,*[e.frame+by_id[e.target].frames for e in events]])

    def to_json(self):
        return canonical_json(dict(format='submediant.experimental-xylophone',version=1,
            spec=parse_json(self.spec.to_json()),family=asdict(self.family),profile=asdict(self.profile),
            policy=self.policy,level=self.level,bars=[asdict(b) for b in self.bars],limitations=self.limitations))

    @classmethod
    def parse(cls,payload):
        data=parse_json(payload)
        fields(data,('format','version','spec','family','profile','policy','level','bars','limitations'),'compiled xylophone')
        require(data['format']=='submediant.experimental-xylophone' and type(data['version']) is int and data['version']==1,
                'Unsupported compiled model format/version')
        fields(data['family'],BarFamilyArchitecture.__dataclass_fields__,'family')
        fields(data['profile'],EffectiveBarProfile.__dataclass_fields__,'profile')
        result=XylophoneCompiler().compile(InstrumentDescription.parse(canonical_json(data['spec'])),
            EffectiveBarProfile(**data['profile']),policy=data['policy'],level=data['level'])
        require(canonical_json(data)==result.to_json(),'Compiled model differs from deterministic recompilation')
        return result


def beam_frequency(bar):
    if not bar.complete: return None
    # Rectangular cross-section I/A = h^2/12. Width cancels in this prior.
    value=BEAM_ROOTS[0]**2/(2*math.pi*bar.length.si**2)*math.sqrt(
        bar.elastic_modulus.si*bar.thickness.si**2/(12*bar.density.si))
    require(math.isfinite(value) and value>0,'Geometry produces invalid beam frequency')
    return value


def generate_bars(spec,profile,policy):
    result=[]
    limitations=['Uniform isotropic free-free rectangular beam prior; no undercut, shear, supports, tube, radiation or shared coupling solver.',
                 'Damping, modal gains and mallet contact are effective coefficients; no measured material loss or absolute SPL.',
                 'Strike coupling uses squared free-free mode shape (colocated excitation/observation approximation).',
                 'Finite T60 cutoff with final 5% taper; independent rings, mono 24 kHz; modes fade at 90–98% of Nyquist.']
    if policy=='pitch-anchored-prior':
        limitations.append('Explicit pitch-anchored prior: musical targets replace unknown or unmatched absolute beam predictions; not matched physical identification.')
    if profile.ratios!=EffectiveBarProfile().ratios:
        limitations.append('Effective frequency ratios override uniform-beam predictions; beam shape coupling is retained as an approximation.')
    for bar in spec.bars:
        predicted=beam_frequency(bar);target=440*2**((bar.pitch-69)/12)
        require(policy=='pitch-anchored-prior' or predicted is not None,
                f'{bar.id}: unknown geometry/material; supply measurements or explicitly choose pitch-anchored-prior')
        f0=(target if policy=='pitch-anchored-prior' else predicted)*2**(profile.tuning_cents/1200)
        require(f0<.9*RATE/2,f'{bar.id}: fundamental exceeds safe Nyquist margin')
        modes=[]
        for beta,ratio,gain,t60 in zip(BEAM_ROOTS,profile.ratios,profile.gains,profile.t60_seconds):
            hz=f0*ratio
            taper=max(0,min(1,(.98*RATE/2-hz)/(.08*RATE/2)))
            if taper and gain:
                modes.append(BarMode(hz,gain*taper,t60,beta))
        require(modes,f'{bar.id}: no audible modes')
        frames=math.ceil(max(m.t60_seconds for m in modes)*RATE)
        result.append(CompiledBar(bar.id,bar.pitch,predicted,target,tuple(modes),frames))
    return tuple(result),tuple(limitations)


class XylophoneCompiler:
    implementation_id='submediant.experimental-bar-compiler-v1'
    def compile(self,spec,profile=None,*,policy='require-geometry',level=.15):
        require(isinstance(spec,InstrumentDescription),'Expected parsed instrument description')
        require(set(spec.mallets)<={'hard','soft'},'This compiler supports only hard/soft mallet approximations')
        profile=profile if profile is not None else EffectiveBarProfile()
        require(isinstance(profile,EffectiveBarProfile),'Expected effective bar profile')
        require(policy in ('require-geometry','pitch-anchored-prior'),'Unsupported generation policy')
        bars,limits=generate_bars(spec,profile,policy)
        return CompiledXylophone(spec,BarFamilyArchitecture(),profile,policy,level,bars,limits)
