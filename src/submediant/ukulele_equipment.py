"""Native ukulele ownership, fretting and actual per-string panel observations."""
from dataclasses import dataclass,field,replace
from typing import ClassVar
from .equipment_model import EquipmentDefinition,panel,wire
from .component_model import (ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,SignalRef,
    musical_in,audio_in,audio_out,require,InstrumentFamily,Presentation)
from .parameter_bindings import ParameterNode,ParameterSlot,ParameterAddress
from .ranged_values import FixedRange,RangedNumber
from .skin_model import GUITAR
from .ukulele_profile import UkuleleProfile,load_ukulele_profile

LEVEL=FixedRange(0,1,3,3)


@dataclass(frozen=True)
class UkuleleDefinition(EquipmentDefinition):
    """Native fitted four-string ukulele with configured body response and level.

    Use string-family Notes/StrummedChord on ``string-1`` through ``string-4``
    voices. Tuning, playable pitches, bends, damping, and release validation are
    owned by the configured profile; notes do not select a synthesis backend."""
    KIND: ClassVar[str]='ukulele'
    FAMILY_SKIN: ClassVar=GUITAR
    level: RangedNumber=.8
    show_components: bool=False
    body: str='warm'
    profile: UkuleleProfile=field(default_factory=load_ukulele_profile,kw_only=True)
    def __post_init__(self):
        super().__post_init__();object.__setattr__(self,'level',LEVEL.from_dsp(self.level))
        require(type(self.show_components) is bool and isinstance(self.profile,UkuleleProfile),'Invalid ukulele definition')
        require(self.body in ('warm','bright'),'Unknown authored ukulele body')
    @property
    def body_profile(self):
        return self.profile if self.body=='warm' else replace(self.profile,body_modes=tuple(
            replace(m,frequency_hz=m.frequency_hz*1.25) for m in self.profile.body_modes))
    @property
    def family(self):return InstrumentFamily.STRING
    @property
    def tail_frames(self):return self.profile.release_frames+self.profile.body_frames-1
    @property
    def parameter_node(self):return ParameterNode(self.id,(ParameterSlot('level','LEVEL',self.level),),bindings=self.parameter_bindings)
    def with_parameter_values(self,values):return replace(self,level=values[ParameterAddress((self.id,),'level')])
    def validate_events(self,notes):
        from .performance_model import Note
        from .bowed_performance import BowedNote
        require(isinstance(notes,(list,tuple)) and len(notes)<=4096,'Invalid ukulele note inventory')
        require(all(isinstance(n,Note) and not isinstance(n,BowedNote) for n in notes),'Ukulele requires plucked notes')
        require(len({n.id for n in notes})==len(notes),'Duplicate ukulele note ID')
        previous={}
        for n in sorted(notes,key=lambda n:(n.start_frame,n.voice,n.id)):
            require(n.voice in ('string-1','string-2','string-3','string-4'),'Ukulele has four strings')
            opening=self.profile.tuning[int(n.voice[-1])-1]
            require(opening<=n.pitch<=opening+self.profile.frets,'Ukulele pitch outside supported frets')
            require(n.slide_from is None and n.finger_lift,'Unsupported ukulele articulation')
            require(all(opening<=n.pitch+b.semitones<=opening+self.profile.frets for b in n.bends),'Ukulele bend outside supported frets')
            require(previous.get(n.voice,0)<=n.start_frame,'Overlapping authored notes on one ukulele string')
            previous[n.voice]=n.end_frame
    @property
    def component(self):
        from .panel_arrangement import with_readout_bank,RowContainer
        path=(self.id,)
        strings=ComponentDefinition('strings','Four independent plucked strings',
            (musical_in(),audio_out(),*(audio_out(f'string-{i}') for i in range(1,5))),generator=True,
            panel=panel((*path,'strings'),'ENDPOINT DRIVE'))
        body=ComponentDefinition('body','Authored body response',(audio_in(),audio_out()),
            panel=panel((*path,'body'),'ONE-WAY BODY'))
        root=panel(path,self.label,settings=(('tuning','G4 C4 E4 A4'),('frets',self.profile.frets),('body',self.body)),signals=('out',))
        root=ComponentPanel(root.title,(*root.elements,*(DisplayElement(f'string_{i}',f'String {i} / {label}',DisplayKind.LED_STRIP,
            signal=SignalRef((*path,'strings'),f'string-{i}')) for i,label in enumerate(('G4','C4','E4','A4'),1))))
        component=self.project_component(ComponentDefinition(self.id,self.label,(musical_in(),audio_out()),(strings,body),
            (wire(None,'notes','strings','notes'),wire('strings','out','body','in'),wire('body','out',None,'out')),root,
            children_presentation=Presentation.COMPACT,exposed_interface_only=not self.show_components))
        ids=tuple(e.id for e in component.panel.elements if e.id in {f'string_{i}' for i in range(1,5)})
        return with_readout_bank(component,ids,RowContainer,beside=True)
