"""Mono channel strips with explicit independent left/right sends and stereo buses."""
from dataclasses import dataclass, replace
from typing import ClassVar
from .component_model import (ComponentDefinition, ComponentPanel, DisplayElement, DisplayKind,
    DisplayOrientation, SignalRef, audio_in, audio_out, typed_tuple, require, ChildLayout)
from .equipment_model import MixerDefinition, panel, wire
from .session_equipment import MixerChannel
from .equipment_parameters import MIX_GAIN
from .ranged_values import RangedNumber
from .parameter_bindings import ParameterNode, ParameterSlot, ParameterAddress, replace_bindings
from .component_model import NumericControlKind
from .panel_arrangement import RowContainer, ColumnContainer, DisplayItem
from .skin_model import MIXER


@dataclass(frozen=True)
class StereoMixerChannel(MixerChannel):
    """A mono gain/EQ/fader strip with independent linear left/right sends."""
    left: RangedNumber=1
    right: RangedNumber=1
    def __post_init__(self):
        super().__post_init__()
        require(self.id not in ('left-bus','right-bus','left','right'),'Reserved stereo channel id')
        for name in ('left','right'):object.__setattr__(self,name,MIX_GAIN.from_dsp(getattr(self,name)))


CHANNEL_PARAMETERS=('gain','trim','input_db','low','mid','high','left','right')


@dataclass(frozen=True)
class StereoMixerDefinition(MixerDefinition):
    """Stereo console with separate channel sends and master L/R level controls."""
    channels: tuple[StereoMixerChannel,...]=()
    left: RangedNumber=1
    right: RangedNumber=1
    KIND: ClassVar[str]='stereo-mixer'
    FAMILY_SKIN: ClassVar=MIXER

    def __post_init__(self):
        super().__post_init__();typed_tuple(self,'channels',StereoMixerChannel)
        require(0<len(self.channels)<=12 and len({c.id for c in self.channels})==len(self.channels),'Invalid stereo channels')
        for name in ('left','right'):object.__setattr__(self,name,MIX_GAIN.from_dsp(getattr(self,name)))

    @property
    def tail_frames(self):return max(c.tail_frames for c in self.channels)

    @property
    def parameter_node(self):
        children=tuple(ParameterNode(c.id,tuple(ParameterSlot(n,n.replace('_',' ').title(),getattr(c,n),
            NumericControlKind.SLIDER if n in ('gain','left','right') else NumericControlKind.KNOB) for n in CHANNEL_PARAMETERS)) for c in self.channels)
        master=tuple(ParameterSlot(n,'Master '+n.title(),getattr(self,n),NumericControlKind.SLIDER) for n in ('gain','left','right'))
        return ParameterNode(self.id,master,children,
                             bindings=replace_bindings((),self.parameter_bindings))

    def with_parameter_values(self,values):
        channels=tuple(replace(c,**{n:values[ParameterAddress((self.id,c.id),n)] for n in CHANNEL_PARAMETERS}) for c in self.channels)
        return replace(self,channels=channels,**{n:values[ParameterAddress((self.id,),n)] for n in ('gain','left','right')})

    @property
    def component(self):
        path=(self.id,)
        def meters(owner):
            return tuple(DisplayElement(p+'-meter',p.upper(),DisplayKind.LED_STRIP,signal=SignalRef(owner,p),orientation=DisplayOrientation.VERTICAL) for p in ('left','right'))
        channels=tuple(ComponentDefinition(c.id,c.label,(audio_in(),audio_out(),audio_out('left'),audio_out('right')),
            panel=ComponentPanel(c.label,meters((*path,c.id)))) for c in self.channels)
        buses=tuple(ComponentDefinition(p+'-bus',p.title()+' master bus',(audio_in(),audio_out())) for p in ('left','right'))
        routes=tuple(cn for c in self.channels for cn in (wire(None,c.id,c.id,'in'),wire(c.id,'left','left-bus','in'),wire(c.id,'right','right-bus','in')))
        routes+=tuple(wire(p+'-bus','out',None,p) for p in ('left','right'))
        component=self.project_component(ComponentDefinition(self.id,self.label,(*tuple(audio_in(c.id) for c in self.channels),audio_out('left'),audio_out('right')),
            (*channels,*buses),routes,ComponentPanel(self.label,meters(path)),child_layout=ChildLayout.GRID,child_columns=2))
        arranged=[]
        for child in component.children:
            if child.id not in {c.id for c in self.channels}:arranged.append(child);continue
            controls=tuple(DisplayItem(e.id) for e in child.panel.elements if e.signal is None)
            rows=(ColumnContainer((DisplayItem('left-meter'),DisplayItem('right-meter'))),)
            rows+=tuple(ColumnContainer(controls[i:i+2]) for i in range(0,len(controls),2))
            arranged.append(replace(child,arrangement=RowContainer(rows)))
        return replace(component,children=tuple(arranged))
