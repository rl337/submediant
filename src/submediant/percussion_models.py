"""Acoustic percussion families based on calibrated excitation and response data."""
from abc import ABC
from dataclasses import dataclass,field,replace
from typing import ClassVar
from .component_model import *
from .ranged_values import FixedRange,RangedNumber
from .equipment_model import panel,wire
from .parameter_bindings import *
from .percussion_events import *
from .percussion_profiles import *
from . import percussion_legacy as legacy
from . import equipment_parameters as ep

# Explicit version-one serialized kits remain reproducible, not the default.
PocketDrumKitDefinition=legacy.PocketDrumKitDefinition
Membrane=legacy.Membrane
SnareWires=legacy.SnareWires
CymbalExcitation=legacy.CymbalExcitation
EXCITATIONS=legacy.EXCITATIONS
CymbalVoiceSpan=legacy.CymbalVoiceSpan
PercussionPiece=legacy.PercussionPiece

PITCH=FixedRange(-12,12,1,3,'st')
DAMPING=FixedRange(0,30,1,3,'/s')
BRIGHTNESS=FixedRange(-12,12,1,3,'dB')
NOISE_GAIN=FixedRange(0,2,2,3)


@dataclass(frozen=True)
class AcousticControls:
    pitch: RangedNumber=0
    damping: RangedNumber=0
    brightness: RangedNumber=0
    noise_gain: RangedNumber=1
    wire_gain: RangedNumber=1
    def __post_init__(self):
        for name,spec in (('pitch',PITCH),('damping',DAMPING),('brightness',BRIGHTNESS),('noise_gain',NOISE_GAIN),('wire_gain',NOISE_GAIN)):
            object.__setattr__(self,name,spec.from_dsp(getattr(self,name)))


@dataclass(frozen=True)
class AcousticPiece(PercussionPiece,ABC):
    controls: AcousticControls=field(default_factory=AcousticControls,kw_only=True)
    profile: AcousticProfile=field(default=ROCK_PROFILES.high_tom,kw_only=True)
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.profile,AcousticProfile),'Expected typed acoustic response')
        require(isinstance(self.controls,AcousticControls),'Expected typed acoustic controls')
        require(isinstance(self.profile,SnareProfile) or self.controls.wire_gain.as_dsp_float()==1,'Wire gain requires a snare')
    @property
    def tail_frames(self): return self.profile.frames
    @property
    def control_names(self): return ('damping','noise_gain')


@dataclass(frozen=True)
class DrumDefinition(AcousticPiece,ABC):
    """A calibrated non-cymbal percussion piece with pitch, damping, and noise controls."""
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.profile,(MembraneBandProfile,KickProfile,SnareProfile)),'Drum/model mismatch')
        require(self.controls.brightness.as_dsp_float()==0,'Drum brightness is part of its calibrated profile')
        require(not isinstance(self.profile,SnareProfile) or isinstance(self,SnareDefinition),'Snare profile requires wire topology')
    @property
    def control_names(self): return ('pitch','damping','noise_gain')


@dataclass(frozen=True)
class HighTomDefinition(DrumDefinition):
    purpose: ClassVar[str]='high-tom'
    profile: AcousticProfile=field(default=ROCK_PROFILES.high_tom,kw_only=True)


@dataclass(frozen=True)
class LowTomDefinition(DrumDefinition):
    purpose: ClassVar[str]='low-tom'
    profile: AcousticProfile=field(default=ROCK_PROFILES.low_tom,kw_only=True)


@dataclass(frozen=True)
class FloorTomDefinition(DrumDefinition):
    purpose: ClassVar[str]='floor-tom'
    profile: AcousticProfile=field(default=ROCK_PROFILES.floor_tom,kw_only=True)


@dataclass(frozen=True)
class KickDefinition(DrumDefinition):
    purpose: ClassVar[str]='kick'
    profile: AcousticProfile=field(default=ROCK_PROFILES.kick,kw_only=True)


@dataclass(frozen=True)
class SnareDefinition(DrumDefinition,ABC):
    """Calibrated snare piece with the wire topology required by its profile."""
    profile: AcousticProfile=field(default=ROCK_PROFILES.snare,kw_only=True)
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.profile,SnareProfile),'Expected accent/ghost snare profile')
    @property
    def control_names(self): return (*super().control_names,'wire_gain')


@dataclass(frozen=True)
class RockSnareDefinition(SnareDefinition):
    purpose: ClassVar[str]='snare'


@dataclass(frozen=True)
class ZoneVoicing:
    zone: StrikeZone
    contact: float=1
    resonance: float=1
    wash: float=1
    def __post_init__(self):
        require(isinstance(self.zone,StrikeZone),'Expected strike zone')
        for name in ('contact','resonance','wash'): number(getattr(self,name),0,2,'zone voicing')


@dataclass(frozen=True)
class CymbalDefinition(AcousticPiece,ABC):
    """Calibrated cymbal with zone-specific voicing and frame-based choke release."""
    profile: AcousticProfile=field(default=ROCK_PROFILES.crash,kw_only=True)
    zones: tuple[ZoneVoicing,...]=(ZoneVoicing(StrikeZone.BELL,.9,1.35,.25),ZoneVoicing(StrikeZone.BOW,1,1,1),ZoneVoicing(StrikeZone.EDGE,1,.8,1.25))
    choke_frames: int=120
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.profile,(DensePlateProfile,HatPairProfile)),'Cymbal/model mismatch')
        require(self.controls.pitch.as_dsp_float()==0 and self.controls.wire_gain.as_dsp_float()==1,'Unsupported cymbal controls')
        require(not isinstance(self.profile,HatPairProfile) or isinstance(self,HiHatDefinition),'Hat profile requires a coupled assembly')
        typed_tuple(self,'zones',ZoneVoicing);require({v.zone for v in self.zones}==set(StrikeZone) and len(self.zones)==3,'Incomplete cymbal articulation voicings')
        integer(self.choke_frames,24,1200,'choke release')
    @property
    def control_names(self): return ('brightness','damping','noise_gain')


@dataclass(frozen=True)
class CrashDefinition(CymbalDefinition):
    purpose: ClassVar[str]='crash'
    # Dot's crash reference is an edge strike. Other zones are authored voicings.
    zones: tuple[ZoneVoicing,...]=(ZoneVoicing(StrikeZone.BELL,.9,1.35,.25),ZoneVoicing(StrikeZone.BOW,1,.8,.8),ZoneVoicing(StrikeZone.EDGE))


@dataclass(frozen=True)
class RideDefinition(CymbalDefinition):
    purpose: ClassVar[str]='ride'
    profile: AcousticProfile=field(default=ROCK_PROFILES.ride,kw_only=True)


@dataclass(frozen=True)
class HiHatAssembly:
    plates: int=2
    description: str='Coupled two-plate response; contact, ring and wash are observed, not measured individual plates.'
    def __post_init__(self): require(self.plates==2 and type(self.plates) is int,'A hi-hat requires two plates')


@dataclass(frozen=True)
class HiHatDefinition(CymbalDefinition,ABC):
    """Cymbal assembly with persistent open/closed control and calibrated hi-hat profile."""
    profile: AcousticProfile=field(default=ROCK_PROFILES.hat,kw_only=True)
    assembly: HiHatAssembly=HiHatAssembly()
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.profile,HatPairProfile) and isinstance(self.assembly,HiHatAssembly),'Expected coupled hat profiles')


@dataclass(frozen=True)
class RockHiHatDefinition(HiHatDefinition):
    purpose: ClassVar[str]='hi-hat'
    controls: AcousticControls=field(default=AcousticControls(brightness=11.8,damping=.1,noise_gain=.84),kw_only=True)


def selected_profile(piece,event,events):
    if not isinstance(piece,HiHatDefinition): return piece.profile
    state=HatState.CLOSED
    for e in sorted(events,key=event_order):
        if e.frame>event.frame: break
        if e.piece==piece.id and isinstance(e,HatPosition): state=e.state
    return piece.profile.opened if state is HatState.OPEN else piece.profile.closed


def cymbal_voice_span(piece,event,events):
    if not isinstance(piece,AcousticPiece): return legacy.cymbal_voice_span(piece,event,events)
    profile=selected_profile(piece,event,events);frames=profile.frames
    opened=isinstance(piece,HiHatDefinition) and profile is piece.profile.opened
    stops=[e.frame for e in events if e.piece==piece.id and e.frame>event.frame and (isinstance(e,Choke) or opened and isinstance(e,HatPosition) and e.state is HatState.CLOSED)]
    stop=min(stops,default=None)
    if stop is not None: frames=min(frames,stop-event.frame+piece.choke_frames)
    return CymbalVoiceSpan(profile.frames/RATE,frames,stop)


def rock_pieces():
    return (KickDefinition('kick','Kick'),RockSnareDefinition('snare','Snare'),HighTomDefinition('high-tom','High tom'),LowTomDefinition('low-tom','Low tom'),FloorTomDefinition('floor-tom','Floor tom'),RockHiHatDefinition('hi-hat','Hi-hat'),CrashDefinition('crash','Crash'),RideDefinition('ride','Ride'))


def piece_node(piece):
    return ParameterNode(piece.id,(ParameterSlot('level','Level',piece.level),*(ParameterSlot(name,name.replace('_',' ').title(),getattr(piece.controls,name)) for name in piece.control_names)))


def part_names(piece):
    if isinstance(piece.profile,SnareProfile): return ('contact','resonance','wires')
    if isinstance(piece.profile,KickProfile): return ('contact','resonance')
    if isinstance(piece.profile,HatPairProfile): return ('contact','resonance','wash')
    return ('resonance','wash')


def piece_component(piece,path):
    outputs=part_names(piece)
    source=ComponentDefinition('excitation','Prepared procedural excitation',(musical_in(),*(audio_out(p) for p in outputs)),generator=True)
    children=[source];links=[wire(None,'notes','excitation','notes')]
    if isinstance(piece,SnareDefinition):
        head=ComponentDefinition('head','Resonant head',(audio_in(),audio_out()),panel=panel((*path,'head'),'Resonant head'))
        wires=ComponentDefinition('wires','Wire contact and sum',(audio_in('head'),audio_in('excitation'),audio_out(),audio_out('noise')),panel=panel((*path,'wires'),'Wire contact',signals=('out','noise')))
        children.extend((head,wires));links.extend((wire('excitation','resonance','head','in'),wire('head','out','wires','head'),wire('excitation','wires','wires','excitation'),wire('excitation','contact','wires','excitation'),wire('wires','out',None,'out')))
    else:
        for name in outputs:
            children.append(ComponentDefinition(name,name.title(),(audio_in(),audio_out()),panel=panel((*path,name),name.title())))
            links.append(wire('excitation',name,name,'in'))
        children.append(ComponentDefinition('sum','Acoustic sum',(audio_in(),audio_out())))
        links.extend(wire(name,'out','sum','in') for name in outputs);links.append(wire('sum','out',None,'out'))
    return ComponentDefinition(piece.id,piece.label,(musical_in(),audio_out()),tuple(children),tuple(links),panel(path,piece.label),children_presentation=Presentation.COMPACT)


@dataclass(frozen=True)
class RockDrumKitDefinition(legacy.RockDrumKitDefinition):
    """Configured acoustic percussion kit with versioned synthesis profiles and typed pieces."""
    model_version: str='2'
    MODEL_VERSIONS: ClassVar[tuple[str,...]]=('2',)
    piece_definitions: tuple[PercussionPiece,...]=field(default_factory=rock_pieces)
    def __post_init__(self):
        super().__post_init__();require(all(isinstance(p,AcousticPiece) for p in self.pieces),'Rock v2 requires acoustic-profile pieces')
    @property
    def parameter_node(self):
        children=tuple(piece_node(p) for p in self.pieces);defaults=[]
        if not self.show_components:
            for p,node in zip(self.pieces,children):
                defaults.extend(ParameterBinding(ParameterTarget(p.id,s.id),s.value) for s in node.parameters)
        branches=tuple(ParameterNode(id_,(ParameterSlot('gain','Kit gain',self.level,NumericControlKind.SLIDER),)) for id_ in ('aggregate',*(f'piece-{i+1}' for i in range(len(self.pieces)))))
        outputs=ParameterNode('outputs',children=branches,published=(ForwardedParameter('level',tuple(ParameterTarget(n.id,'gain') for n in branches)),))
        defaults.append(ParameterBinding(ParameterTarget('outputs','level'),self.level,ParameterExposure('level','Kit level')))
        return ParameterNode(self.id,children=(*children,outputs),bindings=replace_bindings(tuple(defaults),self.parameter_bindings))
    def with_parameter_values(self,values):
        pieces=[]
        for p in self.pieces:
            path=(self.id,p.id);controls=replace(p.controls,**{n:values[ParameterAddress(path,n)] for n in p.control_names})
            pieces.append(replace(p,level=values[ParameterAddress(path,'level')],controls=controls))
        return replace(self,piece_definitions=tuple(pieces),level=values[ParameterAddress((self.id,'outputs','aggregate'),'gain')])
    @property
    def component(self):
        path=(self.id,);children=tuple(piece_component(p,(*path,p.id)) for p in self.pieces)
        mappings=tuple((p,f'input-{i+1}',f'output-{i+1}',f'piece-{i+1}') for i,p in enumerate(self.pieces))
        branches=(ComponentDefinition('aggregate','Summed output',(audio_in(),audio_out())),*(ComponentDefinition(child,p.label+' output',(audio_in(),audio_out())) for p,inp,out,child in mappings))
        ports=(*tuple(audio_in(inp) for p,inp,out,child in mappings),audio_out(),*tuple(audio_out(out) for p,inp,out,child in mappings))
        output=ComponentDefinition('outputs','Kit output bank',ports,branches,
            (*tuple(wire(None,inp,'aggregate','in') for p,inp,out,child in mappings),wire('aggregate','out',None,'out'),
             *tuple(wire(None,inp,child,'in') for p,inp,out,child in mappings),*tuple(wire(child,'out',None,out) for p,inp,out,child in mappings)),children_presentation=Presentation.COMPACT)
        root=panel(path,self.label)
        root=ComponentPanel(root.title,(*root.elements,*(DisplayElement(p.id,p.label+' out',DisplayKind.LED_STRIP,signal=SignalRef(path,p.id)) for p in self.pieces)))
        return self.project_component(ComponentDefinition(self.id,self.label,(musical_in(),audio_out(),*tuple(audio_out(p.id) for p in self.pieces)),(*children,output),
            (*tuple(wire(None,'notes',p.id,'notes') for p in self.pieces),*tuple(wire(p.id,'out','outputs',inp) for p,inp,out,child in mappings),
             wire('outputs','out',None,'out'),*tuple(wire('outputs',out,None,p.id) for p,inp,out,child in mappings)),
            root,children_presentation=Presentation.COMPACT))

    def validate_events(self,events):
        pieces={p.id:p for p in self.pieces}
        for e in events:
            require(isinstance(e,EVENT_TYPES) and e.piece in pieces,'Unknown percussion piece/event')
            p=pieces[e.piece]
            if isinstance(e,DrumStrike):
                require(e.articulation is not DrumArticulation.GHOST or isinstance(p,SnareDefinition),'Ghost articulation requires a snare')
                require(not isinstance(e,CymbalStrike) or e.articulation is DrumArticulation.NORMAL,'Cymbal articulation uses strike zones')
            if isinstance(e,HatPosition): require(isinstance(p,HiHatDefinition),'Hat position requires a hi-hat')
            elif isinstance(e,Choke): require(isinstance(p,CymbalDefinition),'Choke requires a cymbal')
            elif isinstance(p,CymbalDefinition): require(isinstance(e,CymbalStrike),'Cymbal strike requires a zone')
            else: require(isinstance(e,DrumStrike) and not isinstance(e,CymbalStrike),'Drum cannot accept a cymbal strike')
        for p in self.pieces:
            active=[]
            for e in (e for e in sorted(events,key=event_order) if e.piece==p.id and isinstance(e,DrumStrike)):
                length=cymbal_voice_span(p,e,events).frames if isinstance(p,CymbalDefinition) else p.tail_frames
                active=[end for end in active if end>e.frame];active.append(e.frame+length)
                require(len(active)<=p.polyphony,'Percussion polyphony limit exceeded')



def decode_piece(data):
    record(data,('id','label','role'),('profile','level','polyphony','controls'))
    role=data['role']
    if role=='kick': model=KickDefinition
    elif role=='snare': model=RockSnareDefinition
    elif role=='high-tom': model=HighTomDefinition
    elif role=='low-tom': model=LowTomDefinition
    elif role=='floor-tom': model=FloorTomDefinition
    elif role=='hi-hat': model=RockHiHatDefinition
    elif role=='crash': model=CrashDefinition
    elif role=='ride': model=RideDefinition
    else: raise ValueError('Unknown percussion role')
    controls=data.get('controls',{});record(controls,(),('pitch','damping','brightness','noise_gain','wire_gain'))
    piece=model(data['id'],data['label'],level=data.get('level',.5),polyphony=data.get('polyphony',24))
    require(set(controls)<=set(piece.control_names),'Unsupported piece control')
    piece=replace(piece,controls=replace(piece.controls,**controls))
    require(data.get('profile',piece.profile.id)==piece.profile.id,'Unknown or incompatible acoustic profile')
    return piece


def encode_piece(piece):
    return dict(id=piece.id,label=piece.label,role=piece.purpose,profile=piece.profile.id,level=piece.level.as_dsp_float(),polyphony=piece.polyphony,
                controls={n:getattr(piece.controls,n).as_dsp_float() for n in piece.control_names})
