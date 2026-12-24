"""Offline isolated-event hypotheses for the registered multi-family trial batch.

These adapters are not installed equipment or a claim of solved material geometry.
"""
from dataclasses import dataclass,asdict,replace
import math,json
import numpy as np
from scipy import signal,special
from .component_model import require,number,integer,RATE
from .instrument_description import canonical_json,parse_json,fields
from .guitar_candidate import GuitarPhysicsModel,GuitarPhysicsCompiler,GuitarPhysicsBank,GuitarCandidateOptions
from .guitar_modeling import PHYSICS_PARAMETERS
from .equipment_model import FourStringCedarBassDefinition,FourStringSolidWoodBassDefinition
from .equipment_dsp import GuitarFactory
from .guitar_strings import StringVoicing,voiced_strings
from .performance_model import Note
from .percussion_profiles import (ROCK_PROFILES,ProfileEvidence,BandProbeProfile,DensePlateProfile,MembraneBandProfile,KickProfile,SnareProfile)
from .percussion_preparation import AcousticPreparation
from .bowed_equipment import CelloDefinition,BowedSynthesisProfile,BodyMode,CELLO_PROFILE

BASS_TUNING=(28,33,38,43)
PIECES=('kick','snare','high-tom','low-tom','floor-tom','crash','ride','closed-hat','open-hat')
TARGETS=('cedar-bass','solid-wood-bass','cello',*PIECES)
PROFILE_TYPES={'BandProbeProfile':BandProbeProfile,'DensePlateProfile':DensePlateProfile,'MembraneBandProfile':MembraneBandProfile,'KickProfile':KickProfile,'SnareProfile':SnareProfile}
# Explicit format contract; these are data schemas, not implementation registries.
BOUNDS={
 'magnetic-pluck':PHYSICS_PARAMETERS,
 'native-bass':(('decay_seconds',.1,10,1),('pluck_strength',0,.8,2),('pluck_decay_seconds',.01,1,2),('harmonic_decay_seconds',0,10,1),('brightness',0,1,2)),
 'helmholtz-proxy':(('bow_fraction',.04,.3,4),('rolloff',.5,3,3),('body_frequency',80,700,2),('body_t60',.03,.6,4),('body_gain',0,.8,3)),
 'native-cello':(('color',-12,12,1),('body_gain',0,1,3),('bite',0,1,3)),
 'modal-membrane':(('frequency',35,400,2),('t60',.08,2,4),('damping_slope',0,.2,4),('rolloff',.2,3,3),('noise_gain',0,1,3),('noise_t60',.005,.8,4)),
 'modal-plate':(('frequency',180,2000,2),('t60',.1,5,4),('damping_slope',0,.2,4),('rolloff',0,2,3),('noise_gain',0,1,3),('noise_t60',.005,3,4)),
 'native-percussion':(('pitch',-12,12,1),('brightness',-12,12,1),('damping',0,30,1),('noise_gain',0,2,2),('wire_gain',0,2,2))}

def native_profile(target):
    if target=='closed-hat':return ROCK_PROFILES.hat.closed
    if target=='open-hat':return ROCK_PROFILES.hat.opened
    return getattr(ROCK_PROFILES,target.replace('-','_'))

def parse_profile(data):
    require(set(data)=={'type','data'} and data['type'] in PROFILE_TYPES,'Unsupported acoustic profile')
    cls=PROFILE_TYPES[data['type']];payload=dict(data['data']);payload['evidence']=ProfileEvidence(**payload['evidence'])
    fields(payload,tuple(cls.__dataclass_fields__),'acoustic profile')
    return cls(**payload)

def parse_bowed(data):
    fields(data,tuple(BowedSynthesisProfile.__dataclass_fields__),'bowed profile')
    return BowedSynthesisProfile(**dict(data,modes=tuple(BodyMode(**m) for m in data['modes'])))

@dataclass(frozen=True)
class BatchTrialModel:
    target: str
    path: str
    mechanism: str
    parameters_json: str
    baseline_json: str
    def __post_init__(self):
        require(self.target in TARGETS and self.path in ('scratch','extended'),'Unsupported batch target/path')
        expected=('magnetic-pluck','native-bass') if self.target.endswith('bass') else ('helmholtz-proxy','native-cello') if self.target=='cello' else ('modal-plate' if self.target in ('crash','ride','closed-hat','open-hat') else 'modal-membrane','native-percussion')
        require(self.mechanism==expected[self.path=='extended'],'Mechanism/path mismatch')
        p=parse_json(self.parameters_json);fields(p,tuple(n for n,*_ in BOUNDS[self.mechanism]),'trial parameters')
        for n,lo,hi,d in BOUNDS[self.mechanism]:number(p[n],lo,hi,n)
        b=parse_json(self.baseline_json)
        if self.mechanism=='magnetic-pluck':
            model=GuitarPhysicsModel.parse(b);require(model.mode_count==64 and model.handling is None and model.scale is None,'Bass prior needs 64 normalized modes without six-string extensions')
            replace(model,**p)
        elif self.mechanism=='native-bass':
            fields(b,('voicing','neck_volume','neck_tone','bridge_volume','bridge_tone'),'bass baseline')
            StringVoicing.from_dict(b['voicing']);self.bass_definition()
        elif self.mechanism=='native-cello':parse_bowed(b)
        elif self.mechanism=='native-percussion':parse_profile(b)
        else:require(b=={},'Scratch mechanism must not inherit fitted coefficients')
        object.__setattr__(self,'parameters_json',canonical_json(p));object.__setattr__(self,'baseline_json',canonical_json(b))
    @property
    def parameters(self):return parse_json(self.parameters_json)
    @property
    def baseline(self):return parse_json(self.baseline_json)
    @property
    def bounds(self):
        bounds=BOUNDS[self.mechanism]
        if self.mechanism!='native-percussion':return bounds
        keys=('brightness','damping','noise_gain') if self.target in ('crash','ride','closed-hat','open-hat') else ('pitch','damping','noise_gain','wire_gain') if self.target=='snare' else ('pitch','damping','noise_gain')
        return tuple(r for r in bounds if r[0] in keys)
    def with_parameters(self,p):return replace(self,parameters_json=canonical_json(p))
    def payload(self):return dict(format='submediant.isolated-trial-model',version=1,target=self.target,path=self.path,mechanism=self.mechanism,parameters=self.parameters,baseline=self.baseline)
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version','target','path','mechanism','parameters','baseline'),'trial model')
        require(d['format']=='submediant.isolated-trial-model' and type(d['version']) is int and d['version']==1,'Unsupported trial version')
        return cls(d['target'],d['path'],d['mechanism'],canonical_json(d['parameters']),canonical_json(d['baseline']))
    def bass_definition(self):
        b=self.baseline;p=self.parameters;v=StringVoicing.from_dict(dict(b['voicing'],**p))
        cls=FourStringCedarBassDefinition if self.target=='cedar-bass' else FourStringSolidWoodBassDefinition
        return cls('trial','Trial',strings=voiced_strings(BASS_TUNING,v),**{k:b[k] for k in b if k!='voicing'})


def prior(target,path):
    b={}
    if target.endswith('bass'):
        if path=='scratch':
            m=GuitarPhysicsModel(mode_count=64);kind='magnetic-pluck';b=m.payload();p={n:getattr(m,n) for n,*_ in BOUNDS[kind]}
        else:
            d=(FourStringCedarBassDefinition if target=='cedar-bass' else FourStringSolidWoodBassDefinition)('prior','Prior');kind='native-bass'
            b=dict(voicing=d.strings[0].voicing.to_dict(),**{k:getattr(d,k).as_dsp_float() for k in ('neck_volume','neck_tone','bridge_volume','bridge_tone')})
            p={n:b['voicing'][n] for n,*_ in BOUNDS[kind]}
    elif target=='cello':
        if path=='scratch':kind='helmholtz-proxy';p=dict(bow_fraction=.12,rolloff=1.2,body_frequency=220,body_t60=.3,body_gain=.4)
        else:
            kind='native-cello';b=asdict(CELLO_PROFILE);d=CelloDefinition('prior','Prior');p={n:getattr(d,n).as_dsp_float() for n,*_ in BOUNDS[kind]}
    elif path=='extended':
        kind='native-percussion';profile=native_profile(target);b=dict(type=type(profile).__name__,data=asdict(profile))
        p=dict(pitch=0,brightness=11.8 if target.endswith('hat') else 0,damping=.1 if target.endswith('hat') else 0,noise_gain=.84 if target.endswith('hat') else 1,wire_gain=1)
    else:
        plate=target in ('crash','ride','closed-hat','open-hat');kind='modal-plate' if plate else 'modal-membrane'
        p=dict(frequency={'kick':65,'snare':180,'high-tom':180,'low-tom':120,'floor-tom':75,'crash':450,'ride':650,'closed-hat':1200,'open-hat':1000}[target],t60=.25 if target=='closed-hat' else 2.5 if plate else .7,damping_slope=.02,rolloff=.8 if plate else 1.2,noise_gain=.6 if plate or target=='snare' else .15,noise_t60=.12 if target=='closed-hat' else .5 if plate else .15)
    return BatchTrialModel(target,path,kind,canonical_json(p),canonical_json(b))


class BatchTrialRenderer:
    implementation_id='submediant.isolated-physics-batch-v1'
    def __init__(self,guitars: GuitarFactory,compiler: GuitarPhysicsCompiler,percussion: AcousticPreparation):
        self.guitars,self.compiler,self.percussion=guitars,compiler,percussion
    def implementation_identity(self):
        return (self.implementation_id,self.guitars.implementation_id,self.guitars.strings.implementation_id,self.compiler.implementation_id,self.percussion.implementation_id)
    def render(self,model,pitch,frames,seed=337,velocity=.56):
        integer(frames,128,120000,'trial frame bound');integer(seed,0,2**31-1,'seed');number(velocity,.01,1,'velocity')
        p=model.parameters;t=np.arange(frames)/RATE
        if model.target.endswith('bass'):
            require(frames<=96000,'Bass observation exceeds native calibration support')
            integer(pitch,28,67,'bass pitch');voice=max(i for i,v in enumerate(BASS_TUNING,1) if v<=pitch);require(pitch<=BASS_TUNING[voice-1]+24,'Bass fret range')
            note=Note('probe',0,48000,pitch,velocity,f'string-{voice}')
            if model.path=='extended':
                out=self.guitars.create(model.bass_definition()).process((note,),{},96000).outputs['out'][:frames]
                require(np.isfinite(out).all() and max(abs(out),default=0)<1,'Invalid native bass output')
                return out
            physical=replace(GuitarPhysicsModel.parse(model.baseline),**p)
            modes=self.compiler.modes(physical,pitch);bank=GuitarPhysicsBank(physical,self.compiler,GuitarCandidateOptions())
            # Explicitly validated four-string isolated prefix, reusing shared modal arithmetic.
            state=dict(entries=((note,modes,min(50400,max(m.frames for m in modes))),),kernel=self.compiler.electrical_kernel(physical))
            out=bank.window(state,0,frames).outputs['out']
        elif model.target=='cello':
            integer(pitch,36,81,'cello pitch')
            if model.path=='extended':
                from .bowed_dsp import BowedStringAudio,PassiveBowedBody
                from .bowed_performance import BowedNote,BowTechnique,BowedPerformer,BowedInterpretationOptions
                from .bowed_amplitude import BowAmplitudeShape
                from .phrase_directions import BeatClock
                d=CelloDefinition('trial','Trial',profile=parse_bowed(model.baseline),seed=seed,**p)
                string=next(s for s in reversed(d.strings) if s.open_pitch.as_int()<=pitch)
                n=BowedNote('probe',0,24000,pitch,velocity,'melody',bow=BowTechnique(string=string.id))
                notes=BowedPerformer(BowedInterpretationOptions(amplitude_shape=BowAmplitudeShape.flat())).resolve(d,(n,),(),BeatClock(120))
                result=BowedStringAudio(d,string).process(notes,{},max(12000,frames)).outputs
                body=PassiveBowedBody(d).process((),{'in':result['pitched']},len(result['pitched'])).outputs['out']
                out=(result['out']+body)[:frames]
            else:
                f0=440*2**((pitch-69)/12);out=np.zeros(frames)
                for n in range(1,65):
                    if n*f0>=.98*RATE/2:break
                    out+=np.sin(2*np.pi*n*f0*t)*np.sin(np.pi*n*p['bow_fraction'])/(n**p['rolloff'])
                out*=.06*velocity*(1-np.exp(-t/.025))
                kernel=np.sin(2*np.pi*p['body_frequency']*t)*np.exp(-math.log(1000)*t/p['body_t60'])
                kernel*=p['body_gain']/max(float(abs(kernel).sum()),1)
                out+=signal.fftconvolve(out,kernel)[:frames]
        elif model.path=='extended':
            profile=parse_profile(model.baseline);parts=self.percussion.render(profile,seed,velocity,pitch=p['pitch'],brightness=p['brightness'])
            parts.scale(np.exp(-np.arange(profile.frames)/RATE*p['damping']))
            for key in ('contact','wash','wires'):getattr(parts,key)[:]*=p['noise_gain']
            parts.wires[:]*=p['wire_gain'];out=np.zeros(frames);a=parts.total();out[:min(frames,len(a))]=a[:frames]
        else:
            rng=np.random.default_rng(seed);out=np.zeros(frames)
            if model.mechanism=='modal-membrane':
                ratios=sorted(float(z) for order in range(4) for z in special.jn_zeros(order,3));ratios=np.asarray(ratios)/ratios[0]
            else:
                # Authored inharmonic cloud, not recovered curved-plate geometry.
                ratios=np.geomspace(1,20,48)*rng.uniform(.97,1.03,48)
            for i,ratio in enumerate(ratios):
                hz=p['frequency']*ratio
                if hz>=.98*RATE/2:continue
                out+=np.sin(2*np.pi*hz*t)*np.exp(-math.log(1000)*t*(1+p['damping_slope']*i*i)/p['t60'])/(i+1)**p['rolloff']
            raw=rng.uniform(-1,1,frames);noise=signal.sosfilt(signal.butter(2,300 if model.mechanism=='modal-membrane' else 2500,fs=RATE,btype='highpass',output='sos'),raw)
            out=(out*.08+noise*p['noise_gain']*.2*np.exp(-math.log(1000)*t/p['noise_t60']))*velocity*(1-np.exp(-t/.0005))
        require(out.shape==(frames,) and np.isfinite(out).all() and max(abs(out),default=0)<1,'Invalid/clipped trial output')
        return out


def bass_truncation_capacity(model,pitch):
    """Diagonal modal energy estimate over one second, not coherent waveform energy."""
    m=replace(GuitarPhysicsModel.parse(model.baseline),**model.parameters)
    f0=440*2**((pitch-69)/12);weights=[]
    for n in range(1,math.ceil(.98*RATE/2/f0)):
        omega=2*math.pi*f0*n;gamma=math.log(1000)*(1+m.damping_slope*(n*n-1))/m.fundamental_t60_seconds
        a=2*math.sin(n*math.pi*m.pluck_fraction)/(math.pi**2*n*n*m.pluck_fraction*(1-m.pluck_fraction))
        a*=math.sin(n*math.pi*m.pickup_fraction)*float(np.sinc(n*m.pickup_width/2))
        coefficient=-a*(omega+gamma*gamma/omega)/(2*math.pi*f0)*m.output_scale
        weights.append(coefficient*coefficient/(4*gamma)*(1-math.exp(-2*gamma)))
    return dict(pitch=pitch,retained_modes=min(64,len(weights)),available_modes=len(weights),cutoff_hz=min(64,len(weights))*f0,
        omitted_diagonal_energy_fraction=sum(weights[64:])/max(sum(weights),1e-30),
        qualification='One-second independent-mode energy approximation; not coherent energy, contact-noise bandwidth or corpus fidelity.')
