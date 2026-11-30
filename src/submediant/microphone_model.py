"""Authored direct acoustic arrivals and ideal first-order microphone receivers.

Polar coefficients follow DPA's first-order pattern equations. These are signed
pressure responses, not measured replicas of named commercial microphones.
"""
from dataclasses import dataclass
from enum import Enum
import math
from typing import ClassVar
from .propagation_profile import propagation_tail,propagation_latency
from .component_model import (ComponentDefinition, ComponentPanel, DisplayElement,
    DisplayKind, SignalRef, audio_in, audio_out, identifier, integer, require, typed_tuple, RATE, ChildLayout)
from .equipment_model import EquipmentDefinition, Endpoint, panel, wire
from .ranged_values import FixedRange, IntegerRange, RangedNumber

DISTANCE=FixedRange(.01,9.99,2,3,'m')
ANGLE=IntegerRange(-180,180,3,'deg')
LOW_CUT=IntegerRange(0,999,3,'Hz')
HIGH_CUT=FixedRange(0,11.9,1,3,'kHz',1000)
SENSITIVITY=FixedRange(0,4,2,3)


class MicrophonePattern(Enum):
    """Ideal first-order signed pressure/gradient pickup patterns."""
    OMNI='omni'
    SUBCARDIOID='subcardioid'
    CARDIOID='cardioid'
    SUPERCARDIOID='supercardioid'
    HYPERCARDIOID='hypercardioid'
    FIGURE_EIGHT='figure-eight'

    @property
    def pressure_fraction(self):
        return {self.OMNI:1.,self.SUBCARDIOID:.7,self.CARDIOID:.5,
                self.SUPERCARDIOID:.37,self.HYPERCARDIOID:.25,self.FIGURE_EIGHT:0.}[self]

    def response(self,angle_degrees):
        from .component_model import number
        number(angle_degrees,-180,180,'incidence angle')
        a=self.pressure_fraction
        return a+(1-a)*math.cos(math.radians(angle_degrees))


@dataclass(frozen=True)
class MicrophoneArrival:
    """One emitter's direct path; 0 degrees faces the capsule, 180 is behind it."""
    id: str
    source: Endpoint
    distance_m: RangedNumber
    angle_degrees: RangedNumber

    def __post_init__(self):
        identifier(self.id)
        require(isinstance(self.source,Endpoint),'Expected acoustic source endpoint')
        object.__setattr__(self,'distance_m',DISTANCE.from_dsp(self.distance_m))
        object.__setattr__(self,'angle_degrees',ANGLE.from_dsp(self.angle_degrees))

    @property
    def delay_frames(self):return self.distance_m.as_dsp_float()*RATE/343.

    def amplitude(self,pattern):
        # Reference amplitude at 1 m; bound the point-source near field at 25 cm.
        return pattern.response(self.angle_degrees.as_dsp_float())/max(.25,self.distance_m.as_dsp_float())


@dataclass(frozen=True)
class MicrophoneDefinition(EquipmentDefinition):
    """A mono receiver with authored arrivals, signed pickup pattern and finite filters.

    Distances are centimetre-precision metres (0.01–9.99); incidence is integral
    degrees relative to the capsule's front. Cutoff zero bypasses that filter.
    Sensitivity is a relative linear gain, not calibrated volts per pascal.
    """
    room: str='live-room'
    arrivals: tuple[MicrophoneArrival,...]=()
    pattern: MicrophonePattern=MicrophonePattern.CARDIOID
    sensitivity: RangedNumber=1
    low_cut_hz: RangedNumber=40
    high_cut_hz: RangedNumber=10000
    filter_frames: int=256
    MODEL_VERSIONS: ClassVar[tuple[str,...]]=('1','2')
    KIND: ClassVar[str]='microphone'

    def __post_init__(self):
        super().__post_init__();identifier(self.room);typed_tuple(self,'arrivals',MicrophoneArrival)
        require(0<len(self.arrivals)<=24 and len({a.id for a in self.arrivals})==len(self.arrivals),'Duplicate or invalid microphone arrivals')
        require(len({a.source for a in self.arrivals})==len(self.arrivals),'Duplicate microphone emitter')
        require(all(a.id not in ('out','sum','capsule') for a in self.arrivals),'Reserved microphone arrival id')
        require(isinstance(self.pattern,MicrophonePattern),'Expected typed microphone pattern')
        for name,spec in (('sensitivity',SENSITIVITY),('low_cut_hz',LOW_CUT),('high_cut_hz',HIGH_CUT)):
            object.__setattr__(self,name,spec.from_dsp(getattr(self,name)))
        low,high=self.low_cut_hz.as_int(),self.high_cut_hz.as_dsp_float()
        require(not high or low<high,'Microphone low cut must be below high cut')
        integer(self.filter_frames,32,512,'microphone filter extent')

    @property
    def response_frames(self):
        stages=bool(self.low_cut_hz.as_int())+bool(self.high_cut_hz.as_dsp_float())
        return 1+stages*(self.filter_frames-1)

    @property
    def tail_frames(self):return max(propagation_tail(a.delay_frames,self.model_version) for a in self.arrivals)+self.response_frames-1

    @property
    def processing_latency_frames(self):return propagation_latency(self.model_version)

    @property
    def component(self):
        path=(self.id,)
        children=tuple(ComponentDefinition(a.id,'Arrival / '+a.id,(audio_in(),audio_out()),panel=panel((*path,a.id),'Acoustic arrival',
            (('distance',a.distance_m),('incidence',a.angle_degrees)))) for a in self.arrivals)
        children+=(ComponentDefinition('sum','Capsule pressure sum',(audio_in(),audio_out())),
                   ComponentDefinition('capsule','Microphone response',(audio_in(),audio_out()),panel=panel((*path,'capsule'),'Capsule response',
                      (('low_cut',self.low_cut_hz),('high_cut',self.high_cut_hz),('sensitivity',self.sensitivity)))))
        routes=tuple(c for a in self.arrivals for c in (wire(None,a.id,a.id,'in'),wire(a.id,'out','sum','in')))
        routes+=(wire('sum','out','capsule','in'),wire('capsule','out',None,'out'))
        settings=(('pattern',self.pattern.value),('processing_latency',str(self.processing_latency_frames)+' samples'))
        root=panel(path,self.label,settings)
        component=self.project_component(ComponentDefinition(self.id,self.label,(*tuple(audio_in(a.id) for a in self.arrivals),audio_out()),children,routes,root,child_layout=ChildLayout.GRID,child_columns=2))
        from .microphone_panel import compact_microphone_component
        return compact_microphone_component(component,
            tuple((a.source.device+'.'+a.source.port,f'{a.distance_m.text} m / {a.angle_degrees.text} deg') for a in self.arrivals),
            f'Low {self.low_cut_hz.as_int()} Hz / high {self.high_cut_hz.as_dsp_float():g} Hz / sensitivity {self.sensitivity.text}')
