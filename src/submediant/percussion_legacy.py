"""Authored tuned percussion families; no claim of a sampled commercial kit."""
from abc import ABC,abstractmethod
from dataclasses import dataclass,field,replace
from typing import ClassVar
from .component_model import *
from .ranged_values import RangedNumber,FixedRange
from .equipment_model import PercussionKitDefinition,DrumKitDefinition,panel,wire
from .skin_model import DRUM_MACHINE,SkinDefinition
from . import equipment_parameters as ep
from .parameter_bindings import *
from .percussion_events import *

DECAY=FixedRange(.02,3,2,3,'s')
RATIO=FixedRange(.1,8,2,3)
AMOUNT=FixedRange(0,1,3,3)

@dataclass(frozen=True)
class Membrane:
    tuning: RangedNumber=147
    decay: RangedNumber=.5
    pitch_drop: RangedNumber=.12
    attack: RangedNumber=.025
    def __post_init__(self):
        for name,spec in (('tuning',ep.MODE_HZ),('decay',DECAY),('pitch_drop',AMOUNT),('attack',AMOUNT)):
            object.__setattr__(self,name,spec.from_dsp(getattr(self,name)))

@dataclass(frozen=True)
class SnareWires:
    gain: RangedNumber=.45
    decay: RangedNumber=.16
    def __post_init__(self):
        object.__setattr__(self,'gain',AMOUNT.from_dsp(self.gain));object.__setattr__(self,'decay',DECAY.from_dsp(self.decay))

@dataclass(frozen=True)
class PercussionPiece(ABC):
    id: str
    label: str
    level: RangedNumber=.5
    polyphony: int=24
    @property
    @abstractmethod
    def purpose(self): ...
    def __post_init__(self):
        identifier(self.id);text(self.label);object.__setattr__(self,'level',ep.LEVEL.from_dsp(self.level));integer(self.polyphony,1,64,'piece polyphony')
    @property
    @abstractmethod
    def tail_frames(self): ...

@dataclass(frozen=True)
class DrumDefinition(PercussionPiece,ABC):
    """A calibrated non-cymbal percussion piece with pitch, damping, and noise controls."""
    body: Membrane=Membrane()
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.body,Membrane),'Expected membrane model')
    @property
    def tail_frames(self): return int(self.body.decay.as_dsp_float()*RATE+.5)

@dataclass(frozen=True)
class HighTomDefinition(DrumDefinition):
    purpose: ClassVar[str]='high-tom'
    body: Membrane=Membrane(147,.48,.1,.018)

@dataclass(frozen=True)
class LowTomDefinition(DrumDefinition):
    purpose: ClassVar[str]='low-tom'
    body: Membrane=Membrane(110,.58,.12,.02)

@dataclass(frozen=True)
class FloorTomDefinition(DrumDefinition):
    purpose: ClassVar[str]='floor-tom'
    body: Membrane=Membrane(73,.7,.14,.025)

@dataclass(frozen=True)
class KickDefinition(DrumDefinition):
    purpose: ClassVar[str]='kick'
    body: Membrane=Membrane(55,.42,.35,.04)

@dataclass(frozen=True)
class SnareDefinition(DrumDefinition,ABC):
    """Calibrated snare piece with the wire topology required by its profile."""
    wires: SnareWires=SnareWires()
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.wires,SnareWires),'Expected snare wires')
    @property
    def tail_frames(self): return max(super().tail_frames,int(self.wires.decay.as_dsp_float()*RATE+.5))

@dataclass(frozen=True)
class RockSnareDefinition(SnareDefinition):
    purpose: ClassVar[str]='snare'
    body: Membrane=Membrane(196,.3,.08,.03)

@dataclass(frozen=True)
class CymbalExcitation:
    zone: StrikeZone
    bell: RangedNumber
    wash: RangedNumber
    decay_ratio: RangedNumber
    def __post_init__(self):
        require(isinstance(self.zone,StrikeZone),'Invalid excitation zone')
        for n in ('bell','wash'): object.__setattr__(self,n,AMOUNT.from_dsp(getattr(self,n)))
        object.__setattr__(self,'decay_ratio',FixedRange(.05,1,3,3).from_dsp(self.decay_ratio))

EXCITATIONS=(CymbalExcitation(StrikeZone.BELL,1,.08,.55),CymbalExcitation(StrikeZone.BOW,.52,.32,.8),CymbalExcitation(StrikeZone.EDGE,.2,.65,1))

@dataclass(frozen=True)
class CymbalDefinition(PercussionPiece,ABC):
    """Calibrated cymbal with zone-specific voicing and frame-based choke release."""
    tuning: RangedNumber=450
    decay: RangedNumber=2
    excitations: tuple[CymbalExcitation,...]=EXCITATIONS
    choke_frames: int=120
    def __post_init__(self):
        super().__post_init__();object.__setattr__(self,'tuning',ep.MODE_HZ.from_dsp(self.tuning));object.__setattr__(self,'decay',DECAY.from_dsp(self.decay))
        typed_tuple(self,'excitations',CymbalExcitation);require({e.zone for e in self.excitations}==set(StrikeZone) and len(self.excitations)==3,'Cymbal needs three unique zones')
        integer(self.choke_frames,24,1200,'choke release')
    @property
    def tail_frames(self): return int(self.decay.as_dsp_float()*RATE+.5)

@dataclass(frozen=True)
class CrashDefinition(CymbalDefinition):
    purpose: ClassVar[str]='crash'
    tuning: RangedNumber=340
    decay: RangedNumber=2.4

@dataclass(frozen=True)
class RideDefinition(CymbalDefinition):
    purpose: ClassVar[str]='ride'
    tuning: RangedNumber=450
    decay: RangedNumber=2

@dataclass(frozen=True)
class HiHatDefinition(CymbalDefinition,ABC):
    """Cymbal assembly with persistent open/closed control and calibrated hi-hat profile."""
    closed_decay: RangedNumber=.08
    bottom_ratio: RangedNumber=1.04
    def __post_init__(self):
        super().__post_init__();object.__setattr__(self,'closed_decay',DECAY.from_dsp(self.closed_decay));object.__setattr__(self,'bottom_ratio',FixedRange(.8,1.2,2,3).from_dsp(self.bottom_ratio))
        require(self.closed_decay.as_dsp_float()<=self.decay.as_dsp_float(),'Closed hat decay exceeds open decay')

@dataclass(frozen=True)
class RockHiHatDefinition(HiHatDefinition):
    purpose: ClassVar[str]='hi-hat'
    tuning: RangedNumber=900
    decay: RangedNumber=.9


@dataclass(frozen=True)
class CymbalVoiceSpan:
    seconds: float
    frames: int
    choke_frame: int|None


def cymbal_voice_span(piece,event,events):
    local=tuple(e for e in sorted(events,key=event_order) if e.piece==piece.id)
    state=HatState.CLOSED
    if isinstance(piece,HiHatDefinition):
        for e in local:
            if e.frame>event.frame: break
            if isinstance(e,HatPosition): state=e.state
    excitation=next(e for e in piece.excitations if e.zone is event.zone)
    seconds=(piece.closed_decay.as_dsp_float() if isinstance(piece,HiHatDefinition) and state is HatState.CLOSED else piece.decay.as_dsp_float())*excitation.decay_ratio.as_dsp_float()
    frames=max(1,int(seconds*RATE+.5))
    stops=[e.frame for e in local if e.frame>event.frame and (isinstance(e,Choke) or isinstance(e,HatPosition) and e.state is HatState.CLOSED and state is HatState.OPEN)]
    stop=min(stops,default=None)
    if stop is not None: frames=min(frames,stop-event.frame+piece.choke_frames)
    return CymbalVoiceSpan(seconds,frames,stop)


def rock_pieces():
    return (KickDefinition('kick','Kick'),RockSnareDefinition('snare','Snare'),HighTomDefinition('high-tom','High tom'),
        LowTomDefinition('low-tom','Low tom'),FloorTomDefinition('floor-tom','Floor tom'),RockHiHatDefinition('hi-hat','Hi-hat'),CrashDefinition('crash','Crash'),RideDefinition('ride','Ride'))


def piece_node(p):
    own=(ParameterSlot('level','Level',p.level),)
    if isinstance(p,DrumDefinition):
        body=ParameterNode('head',tuple(ParameterSlot(n,n.title(),getattr(p.body,n)) for n in ('tuning','decay','pitch_drop','attack')))
        children=(body,)
        if isinstance(p,SnareDefinition): children+=(ParameterNode('wires',tuple(ParameterSlot(n,'Wires '+n,getattr(p.wires,n)) for n in ('gain','decay'))),)
        published=tuple(ForwardedParameter(n,(ParameterTarget('head',n),)) for n in ('tuning','decay','pitch_drop','attack'))
        if isinstance(p,SnareDefinition): published+=tuple(ForwardedParameter('wires-'+n,(ParameterTarget('wires',n),)) for n in ('gain','decay'))
        return ParameterNode(p.id,own,children,published)
    settings=('tuning','decay','closed_decay','bottom_ratio') if isinstance(p,HiHatDefinition) else ('tuning','decay')
    return ParameterNode(p.id,(*own,*(ParameterSlot(n,n.replace('_',' ').title(),getattr(p,n)) for n in settings)))


def piece_component(p,path):
    ports=(musical_in(),audio_out())
    if isinstance(p,DrumDefinition):
        head=ComponentDefinition('head','Tuned membrane',ports,generator=True,panel=panel((*path,'head'),'Tuned membrane'))
        if isinstance(p,SnareDefinition):
            wires=ComponentDefinition('wires','Snare wires',(musical_in(),audio_in(),audio_out(),audio_out('noise')),panel=panel((*path,'wires'),'Snare wires',signals=('out','noise')))
            children=(head,wires);links=(wire(None,'notes','head','notes'),wire(None,'notes','wires','notes'),wire('head','out','wires','in'),wire('wires','out',None,'out'))
        else: children=(head,);links=(wire(None,'notes','head','notes'),wire('head','out',None,'out'))
        return ComponentDefinition(p.id,p.label,ports,children,links,panel(path,p.label),children_presentation=Presentation.COMPACT)
    if isinstance(p,HiHatDefinition):
        children=tuple(ComponentDefinition(id_,label,ports,generator=True,panel=panel((*path,id_),label)) for id_,label in [('top','Top cymbal'),('bottom','Bottom cymbal')])
        output=ComponentDefinition('sum','Cymbal contact / sum',(audio_in(),audio_out()))
        return ComponentDefinition(p.id,p.label,ports,(*children,output),
            (wire(None,'notes','top','notes'),wire(None,'notes','bottom','notes'),wire('top','out','sum','in'),wire('bottom','out','sum','in'),wire('sum','out',None,'out')),panel(path,p.label),children_presentation=Presentation.COMPACT)
    return ComponentDefinition(p.id,p.label,ports,generator=True,panel=panel(path,p.label))


@dataclass(frozen=True)
class RockDrumKitDefinition(PercussionKitDefinition):
    """Configured acoustic percussion kit with versioned synthesis profiles and typed pieces."""
    piece_definitions: tuple[PercussionPiece,...]=field(default_factory=rock_pieces)
    level: RangedNumber=.4
    show_components: bool=False
    seed: int=338
    FAMILY_SKIN: ClassVar[SkinDefinition]=DRUM_MACHINE
    KIND: ClassVar[str]='rock-drum-kit'
    @property
    def pieces(self): return self.piece_definitions
    def __post_init__(self):
        super().__post_init__();integer(self.seed,0,2**31-1,'kit seed');typed_tuple(self,'piece_definitions',PercussionPiece)
        require(1<=len(self.pieces)<=16 and len({p.id for p in self.pieces})==len(self.pieces) and all(p.id not in ('output','out','outputs','notes') for p in self.pieces),'Invalid percussion inventory')
        object.__setattr__(self,'level',ep.LEVEL.from_dsp(self.level));require(type(self.show_components) is bool,'Invalid kit presentation')
    @property
    def tail_frames(self): return max(p.tail_frames for p in self.pieces)
    @property
    def parameter_node(self):
        children=tuple(piece_node(p) for p in self.pieces)
        defaults=[]
        if not self.show_components:
            for p,node in zip(self.pieces,children):
                pairs=[('level',p.level)]
                if isinstance(p,DrumDefinition):
                    pairs.extend((n,getattr(p.body,n)) for n in ('tuning','decay','pitch_drop','attack'))
                    if isinstance(p,SnareDefinition): pairs.extend(('wires-'+n,getattr(p.wires,n)) for n in ('gain','decay'))
                else: pairs.extend((n,getattr(p,n)) for n in (('tuning','decay','closed_decay','bottom_ratio') if isinstance(p,HiHatDefinition) else ('tuning','decay')))
                defaults.extend(ParameterBinding(ParameterTarget(p.id,id_),value) for id_,value in pairs)
        branches=tuple(ParameterNode(id_,(ParameterSlot('gain','Kit gain',self.level,NumericControlKind.SLIDER),)) for id_ in ('aggregate',*(f'piece-{i+1}' for i in range(len(self.pieces)))))
        outputs=ParameterNode('outputs',children=branches,published=(ForwardedParameter('level',tuple(ParameterTarget(n.id,'gain') for n in branches)),))
        defaults.append(ParameterBinding(ParameterTarget('outputs','level'),self.level,ParameterExposure('level','Kit level')))
        return ParameterNode(self.id,children=(*children,outputs),bindings=replace_bindings(tuple(defaults),self.parameter_bindings))
    def with_parameter_values(self,values):
        pieces=[]
        for p in self.pieces:
            path=(self.id,p.id);changes={'level':values[ParameterAddress(path,'level')]}
            if isinstance(p,DrumDefinition):
                changes['body']=replace(p.body,**{n:values[ParameterAddress((*path,'head'),n)] for n in ('tuning','decay','pitch_drop','attack')})
                if isinstance(p,SnareDefinition): changes['wires']=replace(p.wires,**{n:values[ParameterAddress((*path,'wires'),n)] for n in ('gain','decay')})
            else:
                for n in (('tuning','decay','closed_decay','bottom_ratio') if isinstance(p,HiHatDefinition) else ('tuning','decay')): changes[n]=values[ParameterAddress(path,n)]
            pieces.append(replace(p,**changes))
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
            require(not isinstance(e,DrumStrike) or e.articulation is DrumArticulation.NORMAL,'Version one does not support explicit stroke articulations')
            require(isinstance(e,EVENT_TYPES) and e.piece in pieces,'Unknown percussion piece/event')
            p=pieces[e.piece]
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


@dataclass(frozen=True)
class PocketDrumKitDefinition(DrumKitDefinition):
    """Versioned adapter: keep original tuning, duration, RNG and bow DSP."""
    FAMILY_SKIN: ClassVar[SkinDefinition]=DRUM_MACHINE
    KIND: ClassVar[str]='pocket-drum-kit'
    cymbal_notes: tuple[int,...]=(42,)
    show_components: bool=False
    def __post_init__(self):
        super().__post_init__()
        require(isinstance(self.cymbal_notes,(tuple,list)) and all(type(n) is int and n in {v.note.as_int() for v in self.voices} for n in self.cymbal_notes),'Invalid legacy cymbal mapping')
        object.__setattr__(self,'cymbal_notes',tuple(self.cymbal_notes))
    @property
    def parameter_node(self):
        children=tuple(ParameterNode(v.id,(ParameterSlot('midi_note','MIDI note',v.note,NumericControlKind.READOUT),)) for v in self.voices)
        return ParameterNode(self.id,(ParameterSlot('level','Kit level',self.level,NumericControlKind.SLIDER),),children,
            bindings=replace_bindings(tuple(ParameterBinding(ParameterTarget(v.id,'midi_note'),v.note) for v in self.voices),self.parameter_bindings))
    def with_parameter_values(self,values):
        voices=tuple(replace(v,note=values[ParameterAddress((self.id,v.id),'midi_note')]) for v in self.voices)
        return replace(self,voices=voices,level=values[ParameterAddress((self.id,),'level')])
    @property
    def component(self):
        base=super().component
        root=ComponentPanel(base.panel.title,(*base.panel.elements,*(DisplayElement(v.id,v.id.title(),DisplayKind.LED_STRIP,signal=SignalRef((self.id,),v.id)) for v in self.voices)))
        return self.project_component(replace(base,panel=root,children_presentation=Presentation.COMPACT,ports=(*base.ports,*(audio_out(v.id) for v in self.voices)),connections=(*base.connections,*(wire(v.id,'out',None,v.id) for v in self.voices))))
    def bow_events(self,notes):
        voices={v.note.as_int():v for v in self.voices}
        return tuple(CymbalStrike(n.id,n.start_frame,voices[n.pitch].id,n.velocity) if n.pitch in self.cymbal_notes else DrumStrike(n.id,n.start_frame,voices[n.pitch].id,n.velocity) for n in notes)
