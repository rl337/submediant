"""Unified offline lifecycle with explicit family hypotheses and calibration policies."""
from .string_handling import StringHandlingRenderer
from .sympathetic_resonance import ResonanceProfile,ResonanceOptions,SympatheticResonance
from dataclasses import dataclass, asdict, replace
from pathlib import Path
from hashlib import sha256
import io
import math
import wave
import numpy as np
from scipy.optimize import least_squares
from .component_model import require, integer, number, identifier
from .instrument_description import parse_json, fields, canonical_json
from .sonic_model import SonicModel, SonicNote, digest, evidence, hash_value
from .bar_auto_modeler import ModelRequest, BarAutoModeler, AutoModelerConfig, AutoModelerOptions, AcousticPrior, LOWER, UPPER, PARAMETERS
from .instrument_candidate import InstrumentCandidate, CandidateFactory, CandidatePlaybackOptions, parse_ukulele_profile
from .ukulele_profile import UkuleleProfile
from .struck_string_keyboard import StruckStringKeyboard, StruckStringKeyboardProfile
from .guitar_candidate import CedarGuitarModel,GuitarPhysicsModel,GuitarCandidateFactory,GuitarPhysicsCompiler,GuitarCandidateOptions
from .guitar_modeling import GuitarModelingAdapter
from .equipment_dsp import GuitarFactory,GuitarStringFactory
from .ukulele_calibration import UkuleleCalibrationRenderer, UkuleleCalibrationFeatures
from .ukulele_dsp import UkuleleOptions, UkuleleFactory, UkuleleStringCompiler, UkuleleBodyFactory
from .instrument_timbre import InstrumentTimbreAnalyzer


def merge_overrides(base, overrides):
    require(isinstance(overrides,dict), 'Overrides must be an object')
    result=parse_json(canonical_json(base))
    for key,value in overrides.items():
        require(key in result and key not in ('format','version','derivation','identity'), 'Unsupported override field: '+key)
        if isinstance(value,dict):
            require(isinstance(result[key],dict),'Cannot merge an object into a scalar or array')
            result[key]=merge_overrides(result[key],value)
        else:result[key]=value # Arrays are replaced completely, never merged by index.
    return result


def resolve_overrides(base,overrides):
    # Each optional guitar extension can be introduced only as a complete,
    # independently validated profile. Do not make arbitrary new keys mergeable.
    patch=overrides.get('hypothesis',{}) if isinstance(overrides,dict) else {}
    profile=patch.get('profile',{}) if isinstance(patch,dict) else {}
    if (base['hypothesis']['family']=='physical-guitar' and isinstance(profile,dict)
        and 'handling' in profile and 'handling' not in base['hypothesis']['profile']):
        from .string_handling import StringHandlingProfile
        extension=StringHandlingProfile.parse(profile['handling'])
        base=parse_json(canonical_json(base));base['hypothesis']['profile']['handling']=extension.payload()
    if (base['hypothesis']['family']=='physical-guitar' and isinstance(profile,dict)
        and ('scale' in profile or 'bridge_load' in profile or 'pluck_anchor' in profile)):
        from .guitar_scale import GuitarScale, BridgeLoad
        base=parse_json(canonical_json(base))
        overrides=parse_json(canonical_json(overrides))
        original=base['hypothesis']['profile']
        changes=overrides['hypothesis']['profile']
        if 'pluck_anchor' in changes:
            require(changes['pluck_anchor']=='saddle','Unsupported pluck anchor')
            original['pluck_anchor']=changes.pop('pluck_anchor')
        for name,kind in (('scale',GuitarScale),('bridge_load',BridgeLoad)):
            if name in changes and name not in original:
                # A new extension includes a validated version, never a version patch.
                kind.parse(changes[name])
                original[name]=changes.pop(name)
    if isinstance(overrides,dict) and 'resonance' in overrides and 'resonance' not in base:
        base=parse_json(canonical_json(base));base['resonance']=ResonanceProfile.parse(overrides['resonance']).payload()
    result=merge_overrides(base,overrides)
    if result['hypothesis']['family']=='physical-guitar' and 'scale' in result['hypothesis']['profile']:
        result['hypothesis']['profile']=GuitarPhysicsModel.parse(result['hypothesis']['profile']).payload()
    if result['hypothesis']['family']=='effective-struck-bar':
        model=result['hypothesis']['model']
        model['identity']=digest({k:v for k,v in model.items() if k!='identity'})
    return result


def leaf_values(value,prefix=''):
    if isinstance(value,dict):
        return {k:v for name,item in value.items() for k,v in leaf_values(item,prefix+'.'+name).items()}
    if isinstance(value,list):
        return {k:v for i,item in enumerate(value) for k,v in leaf_values(item,prefix+'['+str(item.get('pitch',item.get('id',i)) if isinstance(item,dict) else i)+']').items()}
    return {prefix:value}


@dataclass(frozen=True)
class ModelDerivation:
    """Immutable evidence of a modeling request's base and explicit overrides.

    The base JSON and identity are pinned before overrides are applied. Derivation
    records provenance; it is not runtime parent lookup, implicit parameter tying,
    or permission to mutate the starting instrument. Arrays are replaced as whole
    values by the request-derivation workflow."""
    base_json: str
    overrides_json: str
    def __post_init__(self):
        base=parse_json(self.base_json);overrides=parse_json(self.overrides_json)
        require(base.get('derivation') is None,'Derivation snapshots must be flattened')
        object.__setattr__(self,'base_json',canonical_json(base))
        object.__setattr__(self,'overrides_json',canonical_json(overrides))
    def payload(self):
        base=parse_json(self.base_json)
        return dict(base_sha256=digest(base),base_request=base,overrides=parse_json(self.overrides_json))


@dataclass(frozen=True)
class ModelingRequest:
    """Strict physical hypothesis plus explicit calibration and evidence policy.

    The hypothesis is one of the currently supported bar, ukulele, Cedar or physical
    guitar types. ``method`` selects a versioned, family-compatible fitting method;
    ``none`` compiles a prior. Derivation retains a flattened base and explicit
    overrides. Descriptive prose never becomes executable physics. Resonance and
    observation settings remain explicit, and unknown geometry stays unknown.
    Use ``parse``/``to_json`` for identity-checked interchange. This closed union
    does not yet include the detailed bowed candidate format.

    Current typed hypotheses also include struck-string keyboards; their supported
    method is explicit in the request validator. Family dispatch remains bounded."""
    id: str
    description: str
    hypothesis: ModelRequest | SonicModel | UkuleleProfile | CedarGuitarModel | GuitarPhysicsModel | StruckStringKeyboardProfile
    physical_evidence: str
    method: str
    observation: str
    max_evaluations: int
    derivation: ModelDerivation | None=None
    resonance: ResonanceProfile | None=None
    def __post_init__(self):
        identifier(self.id);evidence(self.description);evidence(self.physical_evidence)
        require(self.resonance is None or isinstance(self.resonance,ResonanceProfile),'Invalid resonance description')
        if self.resonance is not None:require(self.method=='none','Coupling fit needs interaction recordings and is not implemented')
        require(isinstance(self.hypothesis,(ModelRequest,SonicModel,UkuleleProfile,CedarGuitarModel,GuitarPhysicsModel,StruckStringKeyboardProfile)),'Unsupported physical hypothesis')
        methods=('none','bar-acoustics-v1') if isinstance(self.hypothesis,ModelRequest) else (('none','effective-bar-acoustics-v1') if isinstance(self.hypothesis,SonicModel) else ('none','ukulele-source-v1'))
        if isinstance(self.hypothesis,CedarGuitarModel):methods=('none','cedar-grid-v1')
        elif isinstance(self.hypothesis,GuitarPhysicsModel):methods=('none','guitar-physics-grid-v1')
        elif isinstance(self.hypothesis, StruckStringKeyboardProfile):
            methods = ('none',)
            require(self.resonance is None, 'Struck-string keyboard coupling is not supported')
        require(self.method in methods,'Unsupported family calibration method')
        require(self.observation in ('identity','synth-highpass-190hz'),'Unsupported observation model')
        require(isinstance(self.hypothesis,UkuleleProfile) or self.observation=='identity','This family requires identity observation')
        integer(self.max_evaluations,1,40,'optimizer evaluation limit')
        require(self.derivation is None or isinstance(self.derivation,ModelDerivation),'Expected typed derivation')
        if isinstance(self.hypothesis,ModelRequest):
            require(all(n['reference'] is None for n in self.hypothesis.data['notes']),'References belong in the corpus manifest')
    def payload(self):
        if isinstance(self.hypothesis,ModelRequest):
            hypothesis=dict(family='undercut-elastic-bar',request=self.hypothesis.data)
        elif isinstance(self.hypothesis,SonicModel):
            hypothesis=dict(family='effective-struck-bar',model=parse_json(self.hypothesis.to_json()))
        elif isinstance(self.hypothesis,(CedarGuitarModel,GuitarPhysicsModel)):
            hypothesis=dict(family='cedar-guitar' if isinstance(self.hypothesis,CedarGuitarModel) else 'physical-guitar',profile=self.hypothesis.payload())
        elif isinstance(self.hypothesis, StruckStringKeyboardProfile):
            hypothesis = dict(family='struck-string-keyboard', profile=self.hypothesis.payload())
        else:
            hypothesis=dict(family='effective-plucked-string',dimensions=dict(length_m=None,tension_n=None,linear_density_kg_m=None),profile=asdict(self.hypothesis))
        data=dict(format='submediant.physical-modeling-request',version=1,id=self.id,description=self.description,
            hypothesis=hypothesis,physical_evidence=self.physical_evidence,
            calibration=dict(method=self.method,observation=self.observation,max_evaluations=self.max_evaluations),
            derivation=None if self.derivation is None else self.derivation.payload())
        if self.resonance is not None:data['resonance']=self.resonance.payload()
        return data
    @property
    def identity(self):return digest(self.payload())
    def to_json(self):return canonical_json(self.payload())
    @classmethod
    def parse(cls,payload):
        d=parse_json(payload)
        fields(d,('format','version','id','description','hypothesis','physical_evidence','calibration','derivation')+ (('resonance',) if 'resonance' in d else ()), 'modeling request')
        require(d['format']=='submediant.physical-modeling-request' and type(d['version']) is int and d['version']==1,'Unsupported modeling request')
        h=d['hypothesis'];require(isinstance(h,dict),'Expected physical hypothesis')
        if h.get('family')=='undercut-elastic-bar':
            fields(h,('family','request'),'bar hypothesis');hypothesis=ModelRequest(canonical_json(h['request']))
        elif h.get('family')=='effective-struck-bar':
            fields(h,('family','model'),'effective bar hypothesis');hypothesis=SonicModel.parse(canonical_json(h['model']))
        elif h.get('family')=='effective-plucked-string':
            fields(h,('family','dimensions','profile'),'string hypothesis')
            fields(h['dimensions'],('length_m','tension_n','linear_density_kg_m'),'string dimensions')
            require(all(v is None for v in h['dimensions'].values()),'Dimensional string prediction is not implemented; dimensions must remain unknown')
            hypothesis=parse_ukulele_profile(h['profile'])
        elif h.get('family') in ('cedar-guitar','physical-guitar'):
            fields(h,('family','profile'),'guitar hypothesis')
            hypothesis=(CedarGuitarModel if h['family']=='cedar-guitar' else GuitarPhysicsModel).parse(h['profile'])
        elif h.get('family') == 'struck-string-keyboard':
            fields(h, ('family', 'profile'), 'struck-string keyboard hypothesis')
            hypothesis = StruckStringKeyboardProfile.parse(h['profile'])
        else:raise ValueError('Unsupported physical family')
        fields(d['calibration'],('method','observation','max_evaluations'),'calibration policy')
        derivation=None
        if d['derivation'] is not None:
            origin=d['derivation'];fields(origin,('base_sha256','base_request','overrides'),'derivation')
            derivation=ModelDerivation(canonical_json(origin['base_request']),canonical_json(origin['overrides']))
            require(digest(origin['base_request'])==origin['base_sha256'],'Starting-point snapshot hash mismatch')
            cls.parse(derivation.base_json)
            resolved=resolve_overrides(origin['base_request'],origin['overrides'])
            require(resolved==dict(d,derivation=None),'Resolved request disagrees with starting point and overrides')
        return cls(d['id'],d['description'],hypothesis,d['physical_evidence'],**d['calibration'],derivation=derivation,resonance=ResonanceProfile.parse(d['resonance']) if 'resonance' in d else None)
    def derive(self,overrides):
        base=self.payload();base['derivation']=None
        resolved=resolve_overrides(base,overrides)
        resolved['derivation']=ModelDerivation(canonical_json(base),canonical_json(overrides)).payload()
        return self.parse(canonical_json(resolved))


@dataclass(frozen=True)
class CorpusEntry:
    """One pinned, onset-aligned recording and its declared training role.

    ``path`` is relative to the manifest root and cannot escape it. ``sha256`` pins
    bytes; pitch is MIDI and fundamental_hz is the measured frequency anchor.
    Voice identifies a physical string or bar, not a logical melody part. Source,
    license, processing and prior exposure are required evidence strings.
    Roles are train, evaluation and reserved; the reader refuses reserved audio."""
    id: str
    path: str
    sha256: str
    pitch: int
    voice: str
    fundamental_hz: float
    role: str
    source: str
    license: str
    processing: str
    exposure: str
    def __post_init__(self):
        identifier(self.id);evidence(self.path);hash_value(self.sha256);integer(self.pitch,0,127,'reference pitch')
        identifier(self.voice);number(self.fundamental_hz,20,2000,'reference anchor Hz')
        require(self.role in ('train','evaluation','reserved'),'Unsupported corpus role')
        for name in ('source','license','processing','exposure'):evidence(getattr(self,name))
        path=Path(self.path)
        require(not path.is_absolute() and '..' not in path.parts,'Corpus paths must stay under the manifest directory')


@dataclass(frozen=True)
class ModelingCorpus:
    """Bounded immutable corpus manifest with role-leakage checks.

    One to 64 entries are accepted. IDs are unique, and identical recording hashes
    cannot appear under different roles. Metadata qualification precedes audio
    access. Parsing a manifest does not grant redistribution rights or make
    previously examined evaluation data fresh validation."""
    entries: tuple[CorpusEntry,...]
    def __post_init__(self):
        require(isinstance(self.entries,(list,tuple)) and 1<=len(self.entries)<=64 and all(isinstance(e,CorpusEntry) for e in self.entries),'Expected bounded corpus entries')
        object.__setattr__(self,'entries',tuple(self.entries))
        require(len({e.id for e in self.entries})==len(self.entries),'Duplicate corpus ID')
        roles={}
        for e in self.entries:
            require(e.sha256 not in roles or roles[e.sha256]==e.role,'Identical recording cannot cross corpus roles')
            roles[e.sha256]=e.role
    def payload(self):return dict(format='submediant.modeling-corpus',version=1,entries=[asdict(e) for e in self.entries])
    @classmethod
    def parse(cls,payload):
        d=parse_json(payload);fields(d,('format','version','entries'),'corpus')
        require(d['format']=='submediant.modeling-corpus' and type(d['version']) is int and d['version']==1,'Unsupported corpus')
        require(isinstance(d['entries'],list) and 1<=len(d['entries'])<=64,'Corpus entry bound exceeded')
        entries=[]
        for e in d['entries']:
            fields(e,tuple(CorpusEntry.__dataclass_fields__),'corpus entry');entries.append(CorpusEntry(**e))
        return cls(tuple(entries))


class CorpusReader:
    """Read qualified aligned PCM under a corpus root without opening reserves.

    Validates path containment, byte budget, digest, mono 24 kHz PCM16/32 encoding,
    declared observation length, clipping and non-silence. Returned samples are
    read-only floating amplitudes. Inject a replacement through
    PhysicalModelerConfig.get_corpus_reader_class; keep qualification semantics."""
    implementation_id='submediant.aligned-pcm-corpus-v1'
    def read(self,entry,root,frames):
        require(entry.role!='reserved','Reserved recordings cannot be opened by modeling')
        root=Path(root).resolve();path=(root/entry.path).resolve()
        require(path.is_relative_to(root),'Corpus symlink escapes manifest directory')
        with path.open('rb') as stream:raw=stream.read(200001)
        require(len(raw)<=200000 and sha256(raw).hexdigest()==entry.sha256,'Corpus byte budget or SHA mismatch')
        with wave.open(io.BytesIO(raw),'rb') as source:
            require(source.getframerate()==24000 and source.getnchannels()==1 and source.getnframes()==frames
                and source.getsampwidth() in (2,4) and source.getcomptype()=='NONE','Expected onset-aligned mono24k PCM16/32 with declared family observation length')
            width=source.getsampwidth();pcm=source.readframes(frames)
        require(len(pcm)==frames*width,'Truncated reference PCM')
        values=np.frombuffer(pcm,dtype='<i2' if width==2 else '<i4').astype(float)/(2**(8*width-1))
        require(np.max(abs(values))<1 and values@values>1e-12,'Clipped or silent reference')
        values.setflags(write=False);return values


@dataclass(frozen=True)
class ModelingOptions:
    """Global residual-evaluation budget for one physical-modeling run.

    ``max_residual_calls`` counts actual residual calls, not optimizer iterations;
    the allowed range is 1–24000. Budget exhaustion must preserve the exact prior
    when no admissible improvement has been selected. This is not a convergence claim.

    Examples:
        >>> ModelingOptions(max_residual_calls=120).max_residual_calls
        120"""
    max_residual_calls: int=1000
    def __post_init__(self):integer(self.max_residual_calls,1,24000,'modeling residual-call budget')


class PhysicalModeler:
    """Compile, optionally fit, and analyze a supported physical hypothesis.

    Constructor-injected family compilers, renderers, metrics, reader and options
    own their behavior. ``run`` validates metadata before reading recordings,
    excludes reserved audio, selects on training rows and returns candidate/evidence
    data. No hierarchy placement or native promotion happens here. Family dispatch
    is still closed; introducing a new family requires an explicit adapter contract,
    not assuming it is a ukulele because it is a string instrument.

    Current typed hypotheses also include struck-string keyboards; their supported
    method is explicit in the request validator. Family dispatch remains bounded."""
    implementation_id='submediant.physical-modeler-v1'
    def __init__(self,bars: BarAutoModeler,strings: UkuleleCalibrationRenderer,string_features: UkuleleCalibrationFeatures,
                 timbre: InstrumentTimbreAnalyzer,factory: CandidateFactory,reader: CorpusReader,options: ModelingOptions,guitars: GuitarModelingAdapter):
        self.bars,self.strings,self.string_features=bars,strings,string_features
        self.timbre,self.factory,self.reader,self.options,self.guitars=timbre,factory,reader,options,guitars
    def compile(self,request):
        if isinstance(request.hypothesis,(CedarGuitarModel,GuitarPhysicsModel)):return self.guitars.compile(request.hypothesis)
        if isinstance(request.hypothesis,ModelRequest):return self.bars.compile(request.hypothesis)
        if isinstance(request.hypothesis,SonicModel):
            return request.hypothesis,dict(source='Inherited concrete modal responses',frequency_policy='Preserved concrete frequencies; geometry unknown',
                equations='Sum of damped modal responses through the declared contact kernel; see candidate responses and archived struck_bar_response.py.',
                omitted=['geometry reconstruction','material identification','coupled resonators'])
        if isinstance(request.hypothesis, StruckStringKeyboardProfile) and request.hypothesis.mechanics is not None:
            return request.hypothesis, dict(
                renderer=self.factory.runtime_identity(request.hypothesis)[1],
                runtime=self.factory.runtime_identity(request.hypothesis),
                equations='Piecewise-linear tuning, unison, strike position and temporal-force width by MIDI key. '
                          'Stiff-string modes with fast/slow exponential decay drive a causal finite damped-mode '
                          'soundboard response. Damper attenuation precedes radiation and operates per key.',
                piano_action=('Binary sustain, sostenuto, una corda and silent key gates with bounded one-way '
                              'frequency-matched sympathetic strings.' if request.hypothesis.action is not None else None),
                coherent_radiation=('Fixed-bridge SI force drives a finite phase-aware panel response. '
                                    'The fitted direction is built into its radiation impulse response.'
                                    if request.hypothesis.action and request.hypothesis.action.radiation else None),
                felt_contact=('Finite nonlinear compression against the impedance of two outgoing string waves. '
                              'The resulting normalized force drives causal damped string modes.'
                              if request.hypothesis.action and request.hypothesis.action.hammer else None),
                omitted=['measured bridge admittance', 'two-way coupling', 'half pedal', 'measured felt force'])
        if isinstance(request.hypothesis, StruckStringKeyboardProfile):
            return request.hypothesis, dict(
                renderer=StruckStringKeyboard.implementation_id,
                frequency_policy='Equal-tempered MIDI anchors; f_n = n*f_1*sqrt((1+B*n²)/(1+B)); unisons offset in cents.',
                equations='Hammer position weights sin(pi*n*x); velocity shortens the effective contact duration and scales force. '
                          'Gaussian contact spectrum and broad soundboard magnitude weights shape damped sinusoidal string modes. '
                          'Mode decay uses ln(1000)*(1+slope*(n²-1))/T60. Note-off applies a cosine damper release.',
                omitted=['measured dimensions', 'hammer/string contact simulation', 'two-way bridge coupling',
                         'sympathetic resonance', 'sustain pedal', 'corpus calibration'])
        p=request.hypothesis
        modes={str(pitch):[asdict(m) for m in self.strings.compiler.modes(p,pitch)] for pitch in sorted({s+f for s in p.tuning for f in range(p.frets+1)})}
        return p,dict(compiler=self.strings.compiler.implementation_id,body=self.strings.body.implementation_id,modes=modes,
            equations='Triangle endpoint derivative: 2*sin(n*pi*p)/(pi*n*p*(1-p)); spatial sinc smoothing; gamma=ln(1000)/T60_n; T60_n=T60_1/(1+slope*(n*n-1)); damped release from rest. Separate finite L1-bounded one-way body.',
            frequency_policy='Equal-tempered damped-frequency anchors; no dimensional prediction or reference retuning.',
            omitted=['measured dimensions','two-way bridge coupling','radiation/microphone identification','stiffness','velocity-dependent timbre'])
    def observed(self,request,samples):
        return self.string_features.observe(samples) if request.observation=='synth-highpass-190hz' else samples
    def string_vector(self,request,profile,entry):
        native=self.strings.render(profile,entry.pitch,voice=entry.voice)
        return native,self.observed(request,native)
    def measure(self,request,model,entry,samples):
        if isinstance(model,(CedarGuitarModel,GuitarPhysicsModel)):return self.guitars.measure(model,entry,samples)
        if isinstance(model,SonicModel):
            response=next(n.response for n in model.notes if n.pitch==entry.pitch)
            return self.bars.metrics(response,samples,entry.fundamental_hz)
        native,observed=self.string_vector(request,model,entry)
        ref=self.string_features.measure(samples,entry.fundamental_hz);pred=self.string_features.measure(observed,entry.fundamental_hz)
        residual=pred['vector']-ref['vector']
        def portable(row):return {k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in row.items() if k!='vector'}
        return dict(loss=float(residual@residual),native_peak=float(abs(native).max()),reference=portable(ref),predicted=portable(pred),
            rms_error_db=pred['rms_db']-ref['rms_db'],timbre=self.timbre.compare(samples,observed,sample_rate=24000,
                fundamental_hz=entry.fundamental_hz,partial_ratios=tuple(range(1,13)),anchor_source='Declared corpus anchor; harmonic hypothesis; no reference-conditioned synthesis'))
    def fit_strings(self,request,prior,training,cancel):
        names=('pluck_fraction','contact_width','fundamental_t60_seconds','damping_slope')
        lo=np.array([.08,.01,.2,0.]);hi=np.array([.45,.1,3.,.2]);initial=np.array([getattr(prior,n) for n in names])
        targets=[self.string_features.measure(samples,e.fundamental_hz)['vector'] for e,samples in training]
        def unpack(z):return replace(prior,**{n:float(v) for n,v in zip(names,lo+z*(hi-lo))})
        calls=0;trials=[];selected=prior
        def vector(profile):
            return np.concatenate([(self.string_features.measure(self.string_vector(request,profile,e)[1],e.fundamental_hz)['vector']-target)/math.sqrt(len(training)) for (e,_),target in zip(training,targets)])
        baseline=vector(prior);best=float(baseline@baseline)
        class BudgetExceeded(Exception):pass
        def residual(z):
            nonlocal calls
            if cancel():raise InterruptedError('Model fitting cancelled')
            if calls>=self.options.max_residual_calls:raise BudgetExceeded()
            calls+=1;return vector(unpack(z))
        for start in (initial,np.array([.32,.065,2.5,.008])):
            before=calls
            try:result=least_squares(residual,(start-lo)/(hi-lo),bounds=(np.zeros(4),np.ones(4)),max_nfev=request.max_evaluations,diff_step=.002,ftol=1e-5,xtol=1e-5,gtol=1e-5)
            except BudgetExceeded:
                trials.append(dict(status='budget-exhausted',actual_residual_calls=calls-before));break
            loss=float(result.fun@result.fun)
            trials.append(dict(start=start.tolist(),parameters=asdict(unpack(result.x)),loss=loss,converged=bool(result.success),termination=str(result.message),
                actual_residual_calls=calls-before,nfev=int(result.nfev),bound_contacts=[n for n,z in zip(names,result.x) if z<1e-4 or z>1-1e-4]))
            if result.success and loss<best:selected=unpack(result.x);best=loss
        return selected,dict(method='ukulele-source-v1',parameters=names,lower=lo.tolist(),upper=hi.tolist(),trials=trials,
            actual_residual_calls=calls,actual_residual_renders=calls*len(training),baseline_metric_renders=len(training),
            selection='Lowest converged training loss below exact prior; evaluation data never select. Fixed body and force scale.',
            status='prior-retained' if selected is prior else 'calibrated-in-sample')
    @staticmethod
    def effective_prior(response):
        require(len(response.modes)==3,'Effective bar fitting supports exactly three modes')
        gain=response.modes[0].amplitude
        require(gain>0,'Effective bar fitting needs a positive fundamental amplitude')
        return AcousticPrior(tuple(m.amplitude/gain for m in response.modes),tuple(m.t60_seconds for m in response.modes),response.contact_tau_seconds,gain*response.level)
    def fit_effective_bars(self,request,prior,training,cancel):
        calls=0;rows=[];selected={}
        class BudgetExceeded(Exception):pass
        for e,samples in training:
            old=next(n for n in prior.notes if n.pitch==e.pitch);r=old.response
            initial=self.effective_prior(r).vector()
            frequencies=[m.frequency_hz for m in r.modes]
            reference=self.bars.features.measure(samples,e.fundamental_hz)
            baseline=self.bars.metrics(r,samples,e.fundamental_hz);best=baseline['loss'];chosen=old;trials=[]
            def residual(x):
                nonlocal calls
                if cancel():raise InterruptedError('Model fitting cancelled')
                if calls>=self.options.max_residual_calls:raise BudgetExceeded()
                calls+=1
                predicted=self.bars.features.measure(self.bars.renderer.render(AcousticPrior.from_vector(x).response(frequencies)).samples,e.fundamental_hz)
                return (predicted['vector']-reference['vector'])*self.bars.features.scale
            for start in (initial,np.array([.1,.03,1.,.4,.2,-4.,.15]),np.array([.3,.1,2.,1.,.5,-3.3,.1])):
                before=calls
                try:result=least_squares(residual,start,bounds=(LOWER,UPPER),max_nfev=request.max_evaluations,diff_step=.001,ftol=1e-5,xtol=1e-5,gtol=1e-5)
                except BudgetExceeded:
                    trials.append(dict(status='budget-exhausted',actual_residual_calls=calls-before));break
                loss=float(result.fun@result.fun)
                trials.append(dict(start=start.tolist(),parameters=result.x.tolist(),loss=loss,converged=bool(result.success),termination=str(result.message),
                    nfev=int(result.nfev),actual_residual_calls=calls-before,bound_contacts=[n for n,v,l,h in zip(PARAMETERS,result.x,LOWER,UPPER) if min(abs(v-l),abs(v-h))<1e-4]))
                if result.success and loss<best:
                    best=loss;chosen=SonicNote(e.pitch,AcousticPrior.from_vector(result.x).response(frequencies))
            selected[e.pitch]=chosen;rows.append(dict(pitch=e.pitch,trials=trials,status='prior-retained' if chosen is old else 'calibrated-in-sample'))
        model=SonicModel(prior.model_id,tuple(selected.get(n.pitch,n) for n in prior.notes),prior.request_sha256,prior.qualification)
        return model,dict(method='effective-bar-acoustics-v1',rows=rows,parameters=PARAMETERS,lower=LOWER.tolist(),upper=UPPER.tolist(),
            actual_residual_calls=calls,actual_residual_renders=calls,baseline_metric_renders=len(training),
            selection='Lowest converged training loss per note below exact prior; untrained notes remain unchanged. Fixed concrete frequencies.',
            unfitted_pitches=[n.pitch for n in prior.notes if n.pitch not in selected])
    def run(self,request,corpus=None,root=None,cancel=lambda:False):
        require(isinstance(request,ModelingRequest),'Expected modeling request')
        request=ModelingRequest.parse(request.to_json()) # Validate programmatic derivation too.
        if cancel():raise InterruptedError('Modeling cancelled')
        require(request.resonance is None or corpus is None,'Coupling comparisons require explicit availability and interaction probes; isolated corpus path is unsupported')
        is_keyboard = isinstance(request.hypothesis, StruckStringKeyboardProfile)
        require(not is_keyboard or corpus is None, 'Struck-string keyboard corpus comparison is not supported')
        entries=() if corpus is None else corpus.entries
        active=tuple(e for e in entries if e.role!='reserved')
        # Validate ALL metadata before any corpus contents or DSP are accessed.
        is_guitar=isinstance(request.hypothesis,(CedarGuitarModel,GuitarPhysicsModel))
        is_bar=isinstance(request.hypothesis,(ModelRequest,SonicModel))
        pitches=({n['pitch']:n['fundamentalHz'] for n in request.hypothesis.data['notes']} if isinstance(request.hypothesis,ModelRequest) else
            ({n.pitch:n.response.modes[0].frequency_hz for n in request.hypothesis.notes} if isinstance(request.hypothesis,SonicModel) else {}))
        for e in active:
            if is_guitar:self.guitars.validate_entry(request.hypothesis,e)
            elif is_bar:
                require(e.pitch in pitches and e.voice==f'bar-{e.pitch}' and abs(e.fundamental_hz-pitches[e.pitch])<1e-8,'Reference must match an explicitly declared bar anchor and voice')
            else:
                require(e.voice in ('string-1','string-2','string-3','string-4'),'Reference string assignment required')
                opening=request.hypothesis.tuning[int(e.voice[-1])-1]
                require(60<=e.pitch<=81 and opening<=e.pitch<=opening+request.hypothesis.frets,'Reference outside supported string calibration range')
                require(abs(1200*math.log2(e.fundamental_hz/(440*2**((e.pitch-69)/12))))<=50,'Reference anchor exceeds pitch gate')
        train=tuple(e for e in active if e.role=='train')
        require(request.method=='none' or train,'Requested fitting requires training samples')
        if is_bar:require(len({e.pitch for e in train})==len(train),'Bar method accepts one training clip per pitch')
        if request.method=='effective-bar-acoustics-v1':
            for e in train:
                response=next(n.response for n in request.hypothesis.notes if n.pitch==e.pitch)
                self.effective_prior(response) # Reject unrepresentable seeds before corpus reads or DSP.
        prior,physics=self.compile(request)
        references={e.id:self.reader.read(e,root,48000 if is_bar else 21600) for e in active}
        model=prior;fit=dict(status='uncalibrated-prior',method='none',actual_residual_calls=0)
        if request.method=='bar-acoustics-v1':
            d=request.hypothesis.data;d['notes']=[n for n in d['notes'] if n['pitch'] in {e.pitch for e in train}];d['maxEvaluations']=request.max_evaluations
            fitted,fit=self.bars.fit(ModelRequest(canonical_json(d)),{e.pitch:references[e.id] for e in train},cancel)
            selected={n.pitch:n for n in fitted.notes}
            model=SonicModel(prior.model_id,tuple(selected.get(n.pitch,n) for n in prior.notes),prior.request_sha256,fitted.qualification)
            fit['unfitted_pitches']=[n.pitch for n in prior.notes if n.pitch not in selected]
        elif request.method=='effective-bar-acoustics-v1':model,fit=self.fit_effective_bars(request,prior,[(e,references[e.id]) for e in train],cancel)
        elif request.method in ('cedar-grid-v1','guitar-physics-grid-v1'):
            model,fit=self.guitars.fit(prior,[(e,references[e.id]) for e in train],min(self.options.max_residual_calls,request.max_evaluations*4),cancel)
        elif request.method=='ukulele-source-v1':model,fit=self.fit_strings(request,prior,[(e,references[e.id]) for e in train],cancel)
        starting=None;provenance=[]
        if request.derivation is not None:
            base_request=ModelingRequest.parse(request.derivation.base_json)
            starting,_=self.compile(base_request)
            base_values=leaf_values(base_request.payload()['hypothesis'])
            authored=leaf_values(parse_json(request.derivation.overrides_json).get('hypothesis',{}))
            for path,value in leaf_values(request.payload()['hypothesis']).items():
                provenance.append(dict(path=path,value=value,base_value=base_values.get(path),
                    origin='inherited' if path in base_values and value==base_values[path] and path not in authored else 'authored-override'))
        rows=[]
        for e in active:
            if cancel():raise InterruptedError('Modeling cancelled')
            row=dict(entry=asdict(e),baseline=self.measure(request,prior,e,references[e.id]),candidate=self.measure(request,model,e,references[e.id]))
            if starting is not None:
                available=(e.pitch in {n.pitch for n in starting.notes}) if isinstance(starting,SonicModel) else (starting.tuning[int(e.voice[-1])-1]<=e.pitch<=starting.tuning[int(e.voice[-1])-1]+starting.frets)
                if not available:
                    row['starting_point']=dict(unavailable='Pitch absent from starting model')
                else:row['starting_point']=self.measure(request,starting,e,references[e.id])
            rows.append(row)
        qualifier='Experimental candidate; no automatic acceptance or hierarchy placement. Effective coefficients are not recovered physical measurements. Evaluation rows are descriptive; exposure is recorded, not certified.'
        candidate=InstrumentCandidate(request.id,model,request.identity,self.factory.runtime_identity(model,request.resonance),qualifier,request.resonance)
        if request.resonance is not None:self.factory.create_audio_component(candidate) # Validate stage/topology before publication.
        return candidate,dict(implementation=self.implementation_id,request=request.payload(),candidate_identity=candidate.identity,
            physics=physics,resonance=None if request.resonance is None else dict(profile=request.resonance.payload(),implementation=self.factory.resonance.implementation_id,
                equation='h[k]=(1-r)*r^k*cos(2*pi*f*k/RATE), k=0..ceil(T60*RATE)-1; r=exp(-ln(1000)/(T60*RATE)). Explicit sparse feed-forward observation routes. No backreaction or mechanical energy-conservation claim.'),fit=fit,parameter_provenance=provenance,comparisons=rows,reserved=[asdict(e) for e in entries if e.role=='reserved'],
            corpus_reader=self.reader.implementation_id,diagnostics=self.timbre.implementation_id,
            objective=None if is_keyboard else (self.bars.features.implementation_id if is_bar else self.string_features.implementation_id),
            observation=request.observation,comparison_render_calls=2*len(rows)+sum('starting_point' in row and 'unavailable' not in row['starting_point'] for row in rows),
            options=dict(modeling=asdict(self.options),bar_fit=asdict(self.bars.options),playback=asdict(self.factory.options)),
            qualification=qualifier,limitations=['Aligned isolated-note PCM corpus only; no automatic segmentation or performance transcription.',
                'No corpus means no acoustic validation. Evaluation never changes selection. Reserved paths are not opened.',
                'Bar fit is per-note acoustic calibration at fixed normalized geometry; untrained pitches retain exact priors.',
                'Ukulele fitting changes four shared source coefficients. Guitar methods separately calibrate native Cedar controls or normalized string/pickup coefficients; body fitting and geometry inversion remain separate.',
                'Descriptions document intent; only supported structured fields affect computation. No free-text physics inference.',
                'Reference licensing and measurement provenance are caller declarations; unresolved gaps remain explicit.'])


class PhysicalModelerConfig(AutoModelerConfig):
    """Compose unified offline lifecycle with explicit bar and plucked-string inverse problems.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_modeler_class()``: ``PhysicalModeler``.
        * ``get_modeling_options()``: ``ModelingOptions()``.
        * ``get_auto_modeler_options()``: ``AutoModelerOptions(self.get_modeling_options().max_residual_calls)``.
        * ``get_corpus_reader_class()``: ``CorpusReader``.
        * ``get_candidate_factory_class()``: ``CandidateFactory``.
        * ``get_candidate_playback_options()``: ``CandidatePlaybackOptions()``.
        * ``get_string_compiler_class()``: ``UkuleleStringCompiler``.
        * ``get_string_body_class()``: ``UkuleleBodyFactory``.
        * ``get_string_factory_class()``: ``UkuleleFactory``.
        * ``get_string_renderer_class()``: ``UkuleleCalibrationRenderer``.
        * ``get_string_features_class()``: ``UkuleleCalibrationFeatures``.
        * ``get_string_options()``: ``UkuleleOptions()``.
        * ``get_guitar_modeling_class()``: ``GuitarModelingAdapter``.
        * ``get_guitar_candidate_factory_class()``: ``GuitarCandidateFactory``.
        * ``get_guitar_physics_compiler_class()``: ``GuitarPhysicsCompiler``.
        * ``get_guitar_candidate_options()``: ``GuitarCandidateOptions()``.
        * ``get_string_handling_renderer_class()``: ``StringHandlingRenderer``.
        * ``get_sympathetic_resonance_class()``: ``SympatheticResonance``.
        * ``get_resonance_options()``: ``ResonanceOptions()``.
        * ``get_native_guitar_factory_class()``: ``GuitarFactory``.
        * ``get_native_guitar_string_factory_class()``: ``GuitarStringFactory``.

    Examples:
        >>> config = PhysicalModelerConfig()
        >>> type(config.get_modeling_options()).__name__
        'ModelingOptions'"""
    def get_modeler_class(self):return PhysicalModeler
    def get_modeling_options(self):return ModelingOptions()
    def get_auto_modeler_options(self):return AutoModelerOptions(self.get_modeling_options().max_residual_calls)
    def get_corpus_reader_class(self):return CorpusReader
    def get_candidate_factory_class(self):return CandidateFactory
    def get_candidate_playback_options(self):return CandidatePlaybackOptions()
    def get_string_compiler_class(self):return UkuleleStringCompiler
    def get_string_body_class(self):return UkuleleBodyFactory
    def get_string_factory_class(self):return UkuleleFactory
    def get_string_renderer_class(self):return UkuleleCalibrationRenderer
    def get_string_features_class(self):return UkuleleCalibrationFeatures
    def get_string_options(self):return UkuleleOptions()
    def get_guitar_modeling_class(self):return GuitarModelingAdapter
    def get_guitar_candidate_factory_class(self):return GuitarCandidateFactory
    def get_guitar_physics_compiler_class(self):return GuitarPhysicsCompiler
    def get_guitar_candidate_options(self):return GuitarCandidateOptions()
    def get_string_handling_renderer_class(self):return StringHandlingRenderer
    def get_sympathetic_resonance_class(self):return SympatheticResonance
    def get_resonance_options(self):return ResonanceOptions()
    def get_native_guitar_factory_class(self):return GuitarFactory
    def get_native_guitar_string_factory_class(self):return GuitarStringFactory
    def configure(self):
        super().configure()
        self.register_instance(ResonanceOptions,self.get_resonance_options())
        self.register(SympatheticResonance,self.get_sympathetic_resonance_class(),singleton=True)
        self.register(StringHandlingRenderer,self.get_string_handling_renderer_class(),singleton=True)
        self.register_instance(GuitarCandidateOptions,self.get_guitar_candidate_options())
        self.register(GuitarPhysicsCompiler,self.get_guitar_physics_compiler_class(),singleton=True)
        self.register(GuitarStringFactory,self.get_native_guitar_string_factory_class(),singleton=True)
        self.register(GuitarFactory,self.get_native_guitar_factory_class(),singleton=True)
        self.register(GuitarCandidateFactory,self.get_guitar_candidate_factory_class(),singleton=True)
        self.register(GuitarModelingAdapter,self.get_guitar_modeling_class(),singleton=True)
        self.register_instance(ModelingOptions,self.get_modeling_options())
        self.register_instance(CandidatePlaybackOptions,self.get_candidate_playback_options())
        self.register_instance(UkuleleOptions,self.get_string_options())
        self.register(UkuleleStringCompiler,self.get_string_compiler_class(),singleton=True)
        self.register(UkuleleBodyFactory,self.get_string_body_class(),singleton=True)
        self.register(UkuleleFactory,self.get_string_factory_class(),singleton=True)
        self.register(UkuleleCalibrationRenderer,self.get_string_renderer_class(),singleton=True)
        self.register(UkuleleCalibrationFeatures,self.get_string_features_class(),singleton=True)
        self.register(CandidateFactory,self.get_candidate_factory_class(),singleton=True)
        self.register(CorpusReader,self.get_corpus_reader_class(),singleton=True)
        self.register(PhysicalModeler,self.get_modeler_class(),singleton=True)
