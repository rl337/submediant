"""Native effective marimba, using the xylophone's navy readout arrangement."""
from dataclasses import dataclass,field,replace
from typing import ClassVar
from .xylophone_equipment import MalletInstrumentDefinition,LEVEL
from .marimba_profile import NativeMarimbaProfile,load_marimba_profile
from .equipment_model import panel,wire
from .component_model import (ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,SignalRef,
    DisplayOrientation,musical_in,audio_out,require,Presentation)
from .parameter_bindings import ParameterNode,ParameterSlot,ParameterAddress
from .ranged_values import RangedNumber
from .skin_model import NAVY
from .performance_model import Note


@dataclass(frozen=True)
class MarimbaDefinition(MalletInstrumentDefinition):
    """Native effective marimba for MIDI pitches 48–71 inclusive.

    Use pitched percussion Notes on ``bar-{pitch}`` voices, without bends or slides.
    At most two attacks can be simultaneous; natural response tails extend the
    score. The configured profile supplies prepared bar responses."""
    KIND: ClassVar[str]='marimba'
    FAMILY_SKIN: ClassVar=NAVY
    level: RangedNumber=.8
    show_components: bool=True
    profile: NativeMarimbaProfile=field(default_factory=load_marimba_profile,kw_only=True)
    def __post_init__(self):
        super().__post_init__();object.__setattr__(self,'level',LEVEL.from_dsp(self.level))
        require(type(self.show_components) is bool and isinstance(self.profile,NativeMarimbaProfile),'Invalid native marimba definition')
    @property
    def pitches(self):return tuple(range(48,72))
    @property
    def tail_frames(self):return max(p.frames for p in self.profile.pins)
    @property
    def parameter_node(self):return ParameterNode(self.id,(ParameterSlot('level','LEVEL',self.level),),bindings=self.parameter_bindings)
    def with_parameter_values(self,values):return replace(self,level=values[ParameterAddress((self.id,),'level')])
    def validate_events(self,notes):
        from .bowed_performance import BowedNote
        require(isinstance(notes,(list,tuple)) and len(notes)<=4096,'Invalid marimba note inventory')
        require(all(isinstance(n,Note) and not isinstance(n,BowedNote) for n in notes),'Marimba requires unbowed pitched notes')
        require(len({n.id for n in notes})==len(notes),'Duplicate marimba note ID')
        counts={};seen=set();edges=[]
        for n in notes:
            require(n.pitch in self.pitches and n.voice==f'bar-{n.pitch}','Marimba requires a supported bar voice/pitch')
            require(not n.bends and n.slide_from is None and n.finger_lift,'Unsupported marimba articulation')
            counts[n.start_frame]=counts.get(n.start_frame,0)+1
            require(counts[n.start_frame]<=2,'At most two simultaneous marimba attacks')
            require((n.start_frame,n.pitch) not in seen,'Duplicate simultaneous bar strike');seen.add((n.start_frame,n.pitch))
            edges.extend(((n.start_frame,1),(n.start_frame+self.profile.hit(n.pitch).frames,-1)))
        active=0
        for _,delta in sorted(edges):active+=delta;require(active<=32,'Marimba exceeds 32 natural rings')
    @property
    def component(self):
        from .panel_arrangement import with_readout_bank,ColumnContainer
        path=(self.id,)
        bank=ComponentDefinition('bars','Prepared effective bar responses',
            (musical_in(),audio_out(),*(audio_out(f'bar-{p}') for p in self.pitches)),generator=True,panel=panel((*path,'bars'),'BAR BANK'))
        root=panel(path,self.label,settings=(('mallet','yarn'),('profile',self.profile.id)),signals=('out',))
        labels=('C','C#','D','D#','E','F','F#','G','G#','A','A#','B')
        root=ComponentPanel(root.title,(*root.elements,*(DisplayElement(f'bar-{p}',f'{labels[p%12]}{p//12-1}',DisplayKind.LED_STRIP,
            signal=SignalRef((*path,'bars'),f'bar-{p}'),orientation=DisplayOrientation.VERTICAL) for p in self.pitches)))
        component=self.project_component(ComponentDefinition(self.id,self.label,(musical_in(),audio_out()),(bank,),
            (wire(None,'notes','bars','notes'),wire('bars','out',None,'out')),root,
            children_presentation=Presentation.COMPACT,exposed_interface_only=not self.show_components))
        ids=tuple(e.id for e in component.panel.elements if e.id in {f'bar-{p}' for p in self.pitches})
        return with_readout_bank(component,ids,ColumnContainer)
