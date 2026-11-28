"""Native mallet instrument hierarchy and validated xylophone interface."""
from abc import ABC,abstractmethod
from dataclasses import dataclass,field,replace
from typing import ClassVar
from .equipment_model import EquipmentDefinition,panel,wire
from .component_model import (ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,SignalRef,
                              DisplayOrientation,InstrumentFamily,musical_in,audio_out,require,Presentation)
from .ranged_values import FixedRange,RangedNumber
from .parameter_bindings import ParameterNode,ParameterSlot,ParameterAddress
from .skin_model import NAVY
from .xylophone_profile import PinnedMalletProfile,DEFAULT_XYLOPHONE_PROFILE
from .performance_model import Note

LEVEL=FixedRange(0,1,3,3)


@dataclass(frozen=True)
class MalletInstrumentDefinition(EquipmentDefinition,ABC):
    """Abstract pitched-percussion contract exposing supported MIDI pitches and event validation."""
    @property
    def family(self):return InstrumentFamily.PERCUSSION
    @property
    @abstractmethod
    def pitches(self): ...
    @abstractmethod
    def validate_events(self,notes): ...


@dataclass(frozen=True)
class XylophoneDefinition(MalletInstrumentDefinition):
    """Native fitted xylophone for MIDI pitches 65–83 inclusive.

    Select ``hardrubber`` or ``rosewood`` mallets. Use pitched percussion Notes
    with voice ``bar-{pitch}``; bends/slides are unsupported. At most two attacks
    can be simultaneous. Each bar rings for its prepared response length rather
    than stopping at the note gate. Level uses an exact ranged control."""
    KIND: ClassVar[str]='xylophone'
    FAMILY_SKIN: ClassVar=NAVY
    level: RangedNumber=.8
    mallet: str='hardrubber'
    show_components: bool=True
    profile: PinnedMalletProfile=field(default=DEFAULT_XYLOPHONE_PROFILE,kw_only=True)
    def __post_init__(self):
        super().__post_init__()
        object.__setattr__(self,'level',LEVEL.from_dsp(self.level))
        require(self.mallet in ('hardrubber','rosewood'),'Unknown xylophone mallet')
        require(type(self.show_components) is bool,'Invalid xylophone component visibility')
        require(isinstance(self.profile,PinnedMalletProfile),'Expected pinned xylophone profile')
    @property
    def pitches(self):return tuple(range(65,84))
    @property
    def tail_frames(self):return max(self.profile.hit(p,self.mallet).frames for p in self.pitches)
    @property
    def parameter_node(self):
        return ParameterNode(self.id,(ParameterSlot('level','LEVEL',self.level),),bindings=self.parameter_bindings)
    def with_parameter_values(self,values):
        return replace(self,level=values[ParameterAddress((self.id,),'level')])
    def validate_events(self,notes):
        require(isinstance(notes,(tuple,list)) and len(notes)<=4096,'Invalid xylophone note inventory')
        require(all(isinstance(n,Note) for n in notes),'Xylophone requires pitched notes')
        from .bowed_performance import BowedNote
        require(not any(isinstance(n,BowedNote) for n in notes),'Xylophone does not support bow techniques')
        require(len({n.id for n in notes})==len(notes),'Duplicate xylophone note')
        attacks={};edges=[];seen=set()
        for n in notes:
            require(n.pitch in self.pitches and n.voice==f'bar-{n.pitch}','Xylophone requires a supported bar voice/pitch')
            require(not n.bends and n.slide_from is None and n.finger_lift,'Unsupported xylophone articulation')
            require((n.start_frame,n.pitch) not in seen,'Duplicate simultaneous bar strike');seen.add((n.start_frame,n.pitch))
            attacks[n.start_frame]=attacks.get(n.start_frame,0)+1
            require(attacks[n.start_frame]<=2,'At most two simultaneous xylophone attacks')
            stop=n.start_frame+self.profile.hit(n.pitch,self.mallet).frames
            edges.extend(((n.start_frame,1),(stop,-1)))
        active=0
        for _,change in sorted(edges):
            active+=change;require(active<=32,'Xylophone exceeds 32 natural rings')
    @property
    def component(self):
        path=(self.id,)
        bank=ComponentDefinition('bars','Prepared modal bar responses',
            (musical_in(),audio_out(),*(audio_out(f'bar-{p}') for p in self.pitches)),
            generator=True,panel=panel((*path,'bars'),'BAR BANK'))
        labels=('C','C#','D','D#','E','F','F#','G','G#','A','A#','B')
        root=panel(path,self.label,settings=(('mallet',self.mallet),('profile',self.profile.id)),signals=('out',))
        root=ComponentPanel(root.title,(*root.elements,*(DisplayElement(f'bar-{p}',f'{labels[p%12]}{p//12-1}',
            DisplayKind.LED_STRIP,signal=SignalRef((*path,'bars'),f'bar-{p}'),orientation=DisplayOrientation.VERTICAL) for p in self.pitches)))
        component=self.project_component(ComponentDefinition(self.id,self.label,(musical_in(),audio_out()),(bank,),
            (wire(None,'notes','bars','notes'),wire('bars','out',None,'out')),root,
            children_presentation=Presentation.COMPACT,exposed_interface_only=not self.show_components))
        from .panel_arrangement import with_readout_bank,ColumnContainer
        ids=tuple(e.id for e in component.panel.elements if e.id in {f'bar-{p}' for p in self.pitches})
        return with_readout_bank(component,ids,ColumnContainer)
