"""Concrete amp families and independently observed session-mixer channels."""
from dataclasses import dataclass,field,replace
from typing import ClassVar
from .component_model import *
from .equipment_model import (EquipmentDefinition,AmplifierDefinition,MixerDefinition,panel,wire)
from .skin_model import AMP,MIXER,SkinDefinition
from . import equipment_parameters as ep
from .ranged_values import RangedNumber,FixedRange
from .parameter_bindings import *

EQ=FixedRange(-12,12,1,3,'dB')
INPUT_DB=FixedRange(-24,24,1,3,'dB')


@dataclass(frozen=True)
class AmplifierFamilyDefinition(AmplifierDefinition):
    FAMILY_SKIN: ClassVar[SkinDefinition]=AMP
    show_components: bool=False
    @property
    def circuit(self):
        return AmplifierDefinition('circuit','Amplifier circuit',gain=self.gain,drive=self.drive,low_cut_hz=self.low_cut_hz,high_cut_hz=self.high_cut_hz,filter_frames=self.filter_frames)
    @property
    def parameter_node(self):
        names=('gain','drive','low_cut_hz','high_cut_hz')
        child=ParameterNode('circuit',tuple(ParameterSlot(n,n.replace('_',' ').title(),getattr(self,n),NumericControlKind.KNOB if n in ('gain','drive') else NumericControlKind.READOUT) for n in names))
        defaults=tuple(ParameterBinding(ParameterTarget('circuit',n),getattr(self,n),ParameterExposure(n,n.title()) if n in ('gain','drive') else None) for n in names)
        return ParameterNode(self.id,children=(child,),bindings=replace_bindings(defaults,self.parameter_bindings))
    def with_parameter_values(self,values):
        return replace(self,**{n:values[ParameterAddress((self.id,'circuit'),n)] for n in ('gain','drive','low_cut_hz','high_cut_hz')})
    @property
    def component(self):
        return self.project_component(ComponentDefinition(self.id,self.label,(audio_in(),audio_out()),(self.circuit.component,),
            (wire(None,'in','circuit','in'),wire('circuit','out',None,'out')),panel((self.id,),self.label),children_presentation=Presentation.COMPACT))


@dataclass(frozen=True)
class GuitarAmplifierDefinition(AmplifierFamilyDefinition):
    """Guitar amp family with gain/drive controls and fixed 70 Hz / 4.8 kHz cuts."""
    low_cut_hz: RangedNumber=70
    high_cut_hz: RangedNumber=4800
    KIND: ClassVar[str]='guitar-amp'
    def __post_init__(self):
        super().__post_init__()
        require(self.low_cut_hz.as_dsp_float()==70 and self.high_cut_hz.as_dsp_float()==4800,'Guitar amp has fixed 70 Hz / 4.8 kHz cuts')


@dataclass(frozen=True)
class BassAmplifierDefinition(AmplifierFamilyDefinition):
    """Bass amp family with gain/drive controls and fixed 30 Hz / 3.2 kHz cuts."""
    low_cut_hz: RangedNumber=30
    high_cut_hz: RangedNumber=3200
    gain: RangedNumber=1.1
    KIND: ClassVar[str]='bass-amp'
    def __post_init__(self):
        super().__post_init__()
        require(self.low_cut_hz.as_dsp_float()==30 and self.high_cut_hz.as_dsp_float()==3200,'Bass amp has fixed 30 Hz / 3.2 kHz cuts')


@dataclass(frozen=True)
class MixerChannel:
    """One mixer strip: input level in dB, gain/trim, and low/mid/high EQ controls."""
    id: str
    label: str
    gain: RangedNumber=1
    trim: RangedNumber=1
    input_db: RangedNumber=0
    low: RangedNumber=0
    mid: RangedNumber=0
    high: RangedNumber=0
    def __post_init__(self):
        identifier(self.id);text(self.label)
        require(self.id not in ('output','in','out'),'Reserved mixer channel id')
        for name,spec in (('gain',ep.MIX_GAIN),('trim',ep.GAIN),('input_db',INPUT_DB),('low',EQ),('mid',EQ),('high',EQ)):
            object.__setattr__(self,name,spec.from_dsp(getattr(self,name)))
    @property
    def tail_frames(self): return 127 if any(getattr(self,n).as_dsp_float()!=0 for n in ('low','mid','high')) else 0


@dataclass(frozen=True)
class ChannelMixerDefinition(MixerDefinition):
    """Typed channel-strip mixer exposing named input ports and a summed ``out`` port."""
    channels: tuple[MixerChannel,...]=field(default_factory=lambda:(MixerChannel('channel-1','Channel 1'),MixerChannel('channel-2','Channel 2')))
    FAMILY_SKIN: ClassVar[SkinDefinition]=MIXER
    KIND: ClassVar[str]='channel-mixer'
    def __post_init__(self):
        super().__post_init__();typed_tuple(self,'channels',MixerChannel)
        require(1<=len(self.channels)<=12 and len({c.id for c in self.channels})==len(self.channels),'Invalid mixer channels')
    @property
    def tail_frames(self): return max(c.tail_frames for c in self.channels)
    @property
    def parameter_node(self):
        children=tuple(ParameterNode(c.id,tuple(ParameterSlot(n,'Input' if n=='input_db' else 'Calibration' if n=='trim' else n.title(),getattr(c,n),NumericControlKind.SLIDER if n=='gain' else NumericControlKind.KNOB) for n in ('gain','trim','input_db','low','mid','high'))) for c in self.channels)
        output=ParameterNode('output',(ParameterSlot('gain','Master',self.gain,NumericControlKind.SLIDER),))
        defaults=(ParameterBinding(ParameterTarget('output','gain'),self.gain,ParameterExposure('gain','Master')),)
        return ParameterNode(self.id,children=(*children,output),bindings=replace_bindings(defaults,self.parameter_bindings))
    def with_parameter_values(self,values):
        channels=tuple(replace(c,**{n:values[ParameterAddress((self.id,c.id),n)] for n in ('gain','trim','input_db','low','mid','high')}) for c in self.channels)
        return replace(self,channels=channels,gain=values[ParameterAddress((self.id,'output'),'gain')])
    @property
    def component(self):
        path=(self.id,)
        channels=tuple(ComponentDefinition(c.id,c.label,(audio_in(),audio_out()),panel=ComponentPanel(c.label,
            (DisplayElement('out','Post-fader',DisplayKind.METER,signal=SignalRef((*path,c.id),'out')),))) for c in self.channels)
        output=ComponentDefinition('output','Master sum',(audio_in(),audio_out()))
        return self.project_component(ComponentDefinition(self.id,self.label,(*tuple(audio_in(c.id) for c in self.channels),audio_out()),(*channels,output),
            (*tuple(wire(None,c.id,c.id,'in') for c in self.channels),*tuple(wire(c.id,'out','output','in') for c in self.channels),wire('output','out',None,'out')),
            panel(path,self.label),children_presentation=Presentation.STANDARD))
