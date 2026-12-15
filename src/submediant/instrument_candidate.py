"""Portable experimental instruments; playback never imports fitting or a corpus."""
from .string_handling import StringHandlingRenderer
from .sympathetic_resonance import ResonanceProfile,ResonanceOptions,ResonanceControl,SympatheticResonance
from .resonant_instrument import ResonantInstrument,ResonanceDrive
from dataclasses import dataclass, asdict, replace
from hashlib import sha256
import math
import numpy as np
from pyiv import Config
from .audio_component import AudioComponent, DeviceAudio
from .component_model import RATE, require, integer, identifier
from .instrument_playback import CandidatePlaybackOptions
from .instrument_description import parse_json, fields, canonical_json
from .sonic_model import SonicModel, digest, evidence, hash_value
from .struck_bar_response import StruckBarRenderer
from .piano_action import PedalStruckStringKeyboard
from .struck_string_keyboard import CoupledStruckStringKeyboard, StruckStringKeyboard, StruckStringKeyboardProfile
from .ukulele_profile import UkuleleProfile, UkuleleBodyMode
from .guitar_candidate import CedarGuitarModel,GuitarPhysicsModel,GuitarCandidateFactory,GuitarPhysicsCompiler,GuitarCandidateOptions
from .equipment_dsp import GuitarFactory,GuitarStringFactory
from .ukulele_dsp import UkuleleFactory, UkuleleStringCompiler, UkuleleBodyFactory, UkuleleOptions


def parse_ukulele_profile(data):
    fields(data, tuple(UkuleleProfile.__dataclass_fields__), 'effective string parameters')
    require(isinstance(data['body_modes'], list) and 1 <= len(data['body_modes']) <= 8, 'Invalid body mode inventory')
    modes=[]
    for mode in data['body_modes']:
        fields(mode, ('frequency_hz','t60_seconds','weight'), 'body mode')
        modes.append(UkuleleBodyMode(**mode))
    return UkuleleProfile(**dict(data, body_modes=tuple(modes)))


@dataclass(frozen=True)
class InstrumentCandidate:
    """Unparented, portable snapshot of a supported sonic model.

    Includes the request identity, runtime implementation identities, qualification
    and optional sympathetic-resonance profile. Serialization resolves complete
    model values; playback needs no runtime parent lookup. Supported families are
    struck bars, effective plucked strings, Cedar, physical guitar and struck-string keyboards. The separate
    detailed-bowed bundles are not yet represented by this type. Constructing or
    auditioning a candidate does not accept it as the native instrument."""
    id: str
    model: SonicModel | UkuleleProfile | CedarGuitarModel | GuitarPhysicsModel | StruckStringKeyboardProfile
    request_identity: str
    runtime_identity: tuple[str,...]
    qualification: str
    resonance: ResonanceProfile | None=None
    def __post_init__(self):
        identifier(self.id);hash_value(self.request_identity);evidence(self.qualification)
        require(self.resonance is None or isinstance(self.resonance,ResonanceProfile),'Invalid resonance profile')
        require(isinstance(self.model,(SonicModel,UkuleleProfile,CedarGuitarModel,GuitarPhysicsModel,StruckStringKeyboardProfile)), 'Unsupported candidate model')
        if isinstance(self.model, StruckStringKeyboardProfile):
            require(self.resonance is None, 'Struck-string keyboard coupling is not supported')
        require(isinstance(self.runtime_identity,(tuple,list)) and 1 <= len(self.runtime_identity) <= 8, 'Missing runtime identity')
        object.__setattr__(self,'runtime_identity',tuple(self.runtime_identity))
        for value in self.runtime_identity:evidence(value)
    @property
    def family(self):
        if isinstance(self.model,CedarGuitarModel):return 'cedar-guitar'
        if isinstance(self.model,GuitarPhysicsModel):return 'physical-guitar'
        if isinstance(self.model, StruckStringKeyboardProfile):return 'struck-string-keyboard'
        return 'struck-bar' if isinstance(self.model,SonicModel) else 'plucked-string'
    def payload(self):
        data=dict(format='submediant.instrument-candidate',version=1,id=self.id,family=self.family,
            model=parse_json(self.model.to_json()) if isinstance(self.model,SonicModel) else (self.model.payload() if isinstance(self.model,(CedarGuitarModel,GuitarPhysicsModel)) else (self.model.payload() if isinstance(self.model, StruckStringKeyboardProfile) else asdict(self.model))),
            request_identity=self.request_identity,runtime_identity=self.runtime_identity,qualification=self.qualification)
        if self.resonance is not None:data['resonance']=self.resonance.payload()
        return data
    @property
    def identity(self):return digest(self.payload())
    def to_json(self):return canonical_json(dict(self.payload(),identity=self.identity))
    @classmethod
    def parse(cls,payload):
        d=parse_json(payload)
        fields(d,('format','version','id','family','model','request_identity','runtime_identity','qualification','identity')+ (('resonance',) if 'resonance' in d else ()), 'candidate')
        require(d['format']=='submediant.instrument-candidate' and type(d['version']) is int and d['version']==1,'Unsupported candidate format')
        require(d['family'] in ('struck-bar','plucked-string','cedar-guitar','physical-guitar','struck-string-keyboard'),'Unsupported candidate family')
        model=SonicModel.parse(canonical_json(d['model'])) if d['family']=='struck-bar' else (parse_ukulele_profile(d['model']) if d['family']=='plucked-string' else None)
        if d['family']=='cedar-guitar':model=CedarGuitarModel.parse(d['model'])
        elif d['family']=='physical-guitar':model=GuitarPhysicsModel.parse(d['model'])
        elif d['family']=='struck-string-keyboard':model=StruckStringKeyboardProfile.parse(d['model'])
        result=cls(d['id'],model,d['request_identity'],d['runtime_identity'],d['qualification'],ResonanceProfile.parse(d['resonance']) if 'resonance' in d else None)
        require(result.identity==d['identity'],'Candidate identity mismatch');return result


class CandidateBarBank(AudioComponent):
    """Sparse exact-pitch bank, independent of any named equipment inventory."""
    implementation_id='submediant.candidate-bar-bank-v1'
    def __init__(self,model,renderer,options):self.model,self.renderer,self.options=model,renderer,options
    def plan(self,notes,frames):
        from .performance_model import Note
        require(isinstance(notes,(tuple,list)) and len(notes)<=self.options.max_events,'Candidate event limit')
        integer(frames,1,self.options.max_frames,'candidate output frames')
        lengths={n.pitch:max(math.ceil(m.t60_seconds*RATE) for m in n.response.modes)+max(2,math.ceil(12*n.response.contact_tau_seconds*RATE))-1 for n in self.model.notes}
        seen=set();ids=set();attacks={};edges=[]
        for n in notes:
            require(type(n) is Note and n.pitch in lengths and n.voice==f'bar-{n.pitch}', 'Unavailable candidate bar or gesture')
            require(not n.bends and n.slide_from is None and n.finger_lift,'Unsupported candidate articulation')
            require(n.id not in ids and (n.start_frame,n.pitch) not in seen,'Duplicate candidate strike')
            ids.add(n.id);seen.add((n.start_frame,n.pitch));attacks[n.start_frame]=attacks.get(n.start_frame,0)+1
            require(attacks[n.start_frame]<=2,'At most two distinct bar attacks')
            end=n.start_frame+lengths[n.pitch];require(end<=frames,'Candidate output truncates natural ring')
            edges.extend(((n.start_frame,1),(end,-1)))
        active=0
        for _,delta in sorted(edges):active+=delta;require(active<=32,'Candidate exceeds 32 natural rings')
        used={n.pitch for n in notes}
        require(sum(lengths[p] for p in used)<=self.options.max_kernel_frames and sum(lengths[n.pitch] for n in notes)<=self.options.max_strike_work,'Candidate preparation/work limit')
        return lengths,used
    def block_state(self,notes,frames):
        _,used=self.plan(notes,frames)
        kernels={n.pitch:self.renderer.render(n.response).samples for n in self.model.notes if n.pitch in used}
        return dict(notes=tuple(sorted(notes,key=lambda n:(n.start_frame,n.pitch,n.id))),kernels=kernels)
    def window(self,state,first,last):
        output=np.zeros(last-first)
        for note in state['notes']:
            kernel=state['kernels'][note.pitch];a=max(first,note.start_frame);b=min(last,note.start_frame+len(kernel))
            if b>a:output[a-first:b-first]+=kernel[a-note.start_frame:b-note.start_frame]*note.velocity
        require(np.isfinite(output).all() and np.max(abs(output),initial=0)<1,'Candidate exceeds headroom')
        return DeviceAudio({'out':output},{})
    def process(self,notes,inputs,frames):
        require(not inputs,'Candidate bars have no audio inputs');state=self.block_state(notes,frames)
        try:return self.window(state,0,frames)
        finally:self.release_block_state(state)
    def process_block(self,notes,inputs,block,state):
        require(not inputs,'Candidate bars have no audio inputs');return self.window(state,block.start,block.end)


class CandidateFactory:
    """Create independent candidate playback components from frozen snapshots.

    Renderer, ukulele factory, guitar factory, resonance service and playback limits
    are constructor-injected. ``create`` preserves optional receiver controls;
    ``create_equipment_definition`` is a narrower capability and rejects conversions
    that would lose coupling or unsupported scratch-guitar behavior. Do not infer
    native-conversion support merely because standalone playback is possible."""
    implementation_id='submediant.instrument-candidate-factory-v1'
    def __init__(self,renderer: StruckBarRenderer,ukulele: UkuleleFactory,options: CandidatePlaybackOptions,guitars: GuitarCandidateFactory,resonance: SympatheticResonance):
        self.renderer,self.ukulele,self.options,self.guitars,self.resonance=renderer,ukulele,options,guitars,resonance
    def runtime_identity(self,model,resonance=None):
        if resonance is not None:return (*self.runtime_identity(model),ResonantInstrument.implementation_id,self.resonance.implementation_id)
        if isinstance(model,(CedarGuitarModel,GuitarPhysicsModel)):return (self.implementation_id,*self.guitars.implementation_identity(model))
        if isinstance(model, StruckStringKeyboardProfile):
            if model.action is not None:
                if model.action.radiation is not None:
                    ids = (self.implementation_id, PedalStruckStringKeyboard.implementation_id,
                           ('submediant.piano-hammer-registers-v1' if model.action.hammer.registers
                            else 'submediant.felt-contact-hammer-v1'), 'submediant.coherent-piano-radiation-v1')
                    if model.action.string_scale:
                        ids = (*ids, 'submediant.piano-wire-scale-v1')
                    if model.action.string_scale and model.action.string_scale.bending_shear:
                        ids = (*ids, 'submediant.piano-bending-shear-v1')
                    if model.action.string_scale and model.action.string_scale.reflected_contact:
                        ids = (*ids, 'submediant.piano-reflected-contact-v1')
                    if model.action.damper_close_frames:
                        ids = (*ids, 'submediant.piano-damper-contact-v1')
                    return ids
                action_id = 'submediant.felt-contact-hammer-v1' if model.action.hammer is not None else None
                ids = (self.implementation_id, PedalStruckStringKeyboard.implementation_id)
                if action_id:
                    ids = (*ids, action_id)
                if model.action.damper_close_frames:
                    ids = (*ids, 'submediant.piano-damper-contact-v1')
                return ids
            renderer = CoupledStruckStringKeyboard if model.mechanics is not None else StruckStringKeyboard
            return (self.implementation_id, renderer.implementation_id)
        return (self.implementation_id,CandidateBarBank.implementation_id,self.renderer.implementation_id) if isinstance(model,SonicModel) else (self.implementation_id,*self.ukulele.implementation_identity())
    def check(self,candidate):
        require(isinstance(candidate,InstrumentCandidate),'Expected instrument candidate')
        require(candidate.runtime_identity==self.runtime_identity(candidate.model,candidate.resonance),'Candidate requires a different runtime implementation')
    def create_audio_component(self,candidate,resonance_controls=(),*,piano_pedals=()):
        require(not piano_pedals or (isinstance(candidate, InstrumentCandidate)
                and isinstance(candidate.model, StruckStringKeyboardProfile)
                and candidate.model.action is not None), 'Piano pedals require a piano action profile')
        self.check(candidate)
        if candidate.resonance is not None:
            base=replace(candidate,resonance=None,runtime_identity=self.runtime_identity(candidate.model))
            dry=self.create_audio_component(base)
            profile=candidate.resonance;model=candidate.model
            if isinstance(model,GuitarPhysicsModel):
                drive=ResonanceDrive('guitar-pre-electrical',self.guitars.create(model),tuple(f'string-{i}' for i in range(1,7)),self.guitars.compiler.electrical_kernel(model),model.tuning)
            elif isinstance(model,UkuleleProfile):
                from .ukulele_dsp import UkuleleStringBank
                definition=self.create_equipment_definition(base,base.id,base.id)
                drive=ResonanceDrive('ukulele-endpoint',UkuleleStringBank(definition,self.ukulele.compiler),tuple(f'string-{i}' for i in range(1,5)),self.ukulele.body.kernel(definition.body_profile),model.tuning)
            else:
                require(isinstance(model,SonicModel),'Resonance supports physical guitar, ukulele or concrete bars')
                drive=ResonanceDrive('bar-output',self.create_audio_component(base),tuple(f'bar-{n.pitch}' for n in model.notes),np.ones(1))
            require(isinstance(resonance_controls,(tuple,list)) and len(resonance_controls)<=4096 and all(type(c) is ResonanceControl for c in resonance_controls),'Invalid availability controls')
            drive.validate(profile,resonance_controls,())
            # Zero weights retain the EXACT native execution, while invalid controls
            # and topology are still rejected when scheduling begins.
            if not profile.active:
                require(not resonance_controls,'Zero coupling accepts no availability controls')
                drive.validate(profile,(),())
                return dry
            return ResonantInstrument(dry,drive,profile,resonance_controls,self.resonance)
        require(not resonance_controls,'Receiver controls need a resonance profile')
        if isinstance(candidate.model,(CedarGuitarModel,GuitarPhysicsModel)):return self.guitars.create(candidate.model)
        if isinstance(candidate.model,SonicModel):return CandidateBarBank(candidate.model,self.renderer,self.options)
        if isinstance(candidate.model, StruckStringKeyboardProfile):
            if candidate.model.action is not None:
                return PedalStruckStringKeyboard(candidate.model, self.options, piano_pedals)
            renderer = CoupledStruckStringKeyboard if candidate.model.mechanics is not None else StruckStringKeyboard
            return renderer(candidate.model, self.options)
        return self.ukulele.create(self.create_equipment_definition(candidate,candidate.id,candidate.id))
    def create_equipment_definition(self,candidate,id,label):
        self.check(candidate)
        require(candidate.resonance is None,'Resonant candidates remain unparented; native adaptation would drop coupling')
        if isinstance(candidate.model,CedarGuitarModel):return candidate.model.definition(id,label)
        require(not isinstance(candidate.model,GuitarPhysicsModel),'Scratch guitar remains an unparented candidate; native equipment adaptation is not yet supported')
        if isinstance(candidate.model,UkuleleProfile):
            from .ukulele_equipment import UkuleleDefinition
            return UkuleleDefinition(id,label,level=1,profile=candidate.model)
        require(not isinstance(candidate.model, StruckStringKeyboardProfile),
                'Struck-string keyboards are available as standalone candidates')
        from .marimba_profile import NativeMarimbaProfile,MarimbaHitPin,response_frames
        from .marimba_equipment import MarimbaDefinition
        import scipy
        model=candidate.model
        require(tuple(n.pitch for n in model.notes)==tuple(range(48,72)) and all(len(n.response.modes)==3 for n in model.notes),
            'Native marimba conversion requires complete C3-B4 three-mode inventory; sparse candidates remain auditionable')
        require(self.renderer.implementation_id==StruckBarRenderer.implementation_id,'Native marimba adapter requires its standard response renderer')
        require(sum(response_frames(n.response) for n in model.notes)<=self.options.max_kernel_frames,'Candidate conversion preparation limit')
        pins=tuple(MarimbaHitPin(n.pitch,response_frames(n.response),sha256(self.renderer.render(n.response).samples.astype('<f8').tobytes()).hexdigest()) for n in model.notes)
        return MarimbaDefinition(id,label,level=1,profile=NativeMarimbaProfile(candidate.id,model,pins,np.__version__,scipy.__version__))


class CandidateConfig(Config):
    """Compose portable experimental instruments; playback never imports fitting or a corpus.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_candidate_factory_class()``: ``CandidateFactory``.
        * ``get_candidate_playback_options()``: ``CandidatePlaybackOptions()``.
        * ``get_candidate_renderer_class()``: ``StruckBarRenderer``.
        * ``get_candidate_ukulele_factory_class()``: ``UkuleleFactory``.
        * ``get_candidate_string_compiler_class()``: ``UkuleleStringCompiler``.
        * ``get_candidate_body_factory_class()``: ``UkuleleBodyFactory``.
        * ``get_candidate_ukulele_options()``: ``UkuleleOptions()``.
        * ``get_guitar_candidate_factory_class()``: ``GuitarCandidateFactory``.
        * ``get_guitar_physics_compiler_class()``: ``GuitarPhysicsCompiler``.
        * ``get_guitar_candidate_options()``: ``GuitarCandidateOptions()``.
        * ``get_string_handling_renderer_class()``: ``StringHandlingRenderer``.
        * ``get_sympathetic_resonance_class()``: ``SympatheticResonance``.
        * ``get_resonance_options()``: ``ResonanceOptions()``.
        * ``get_native_guitar_factory_class()``: ``GuitarFactory``.
        * ``get_native_guitar_string_factory_class()``: ``GuitarStringFactory``.

    Examples:
        >>> config = CandidateConfig()
        >>> type(config.get_candidate_playback_options()).__name__
        'CandidatePlaybackOptions'"""
    def get_candidate_factory_class(self):return CandidateFactory
    def get_candidate_playback_options(self):return CandidatePlaybackOptions()
    def get_candidate_renderer_class(self):return StruckBarRenderer
    def get_candidate_ukulele_factory_class(self):return UkuleleFactory
    def get_candidate_string_compiler_class(self):return UkuleleStringCompiler
    def get_candidate_body_factory_class(self):return UkuleleBodyFactory
    def get_candidate_ukulele_options(self):return UkuleleOptions()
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
        self.register_instance(CandidatePlaybackOptions,self.get_candidate_playback_options())
        self.register_instance(UkuleleOptions,self.get_candidate_ukulele_options())
        self.register(StruckBarRenderer,self.get_candidate_renderer_class(),singleton=True)
        self.register(UkuleleStringCompiler,self.get_candidate_string_compiler_class(),singleton=True)
        self.register(UkuleleBodyFactory,self.get_candidate_body_factory_class(),singleton=True)
        self.register(UkuleleFactory,self.get_candidate_ukulele_factory_class(),singleton=True)
        self.register(CandidateFactory,self.get_candidate_factory_class(),singleton=True)
