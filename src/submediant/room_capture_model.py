"""Immutable compiled shoebox arrivals, independent of the original numeric UI ranges.

These are bounded specular early paths, not a diffuse reverberation model.
"""
from dataclasses import dataclass, field
import math
from typing import ClassVar
from .propagation_profile import propagation_tail,propagation_latency
from .component_model import (RATE, require, number, integer, identifier, typed_tuple,
    ComponentDefinition, ChildLayout, audio_in, audio_out)
from .equipment_model import EquipmentDefinition, Endpoint, panel, wire
from .microphone_model import MicrophonePattern, LOW_CUT, HIGH_CUT, SENSITIVITY
from .ranged_values import RangedNumber
from .room_acoustics import RoomField


@dataclass(frozen=True)
class PropagationPath:
    """One full-precision image-source path with six ordered boundary hit counts."""
    distance_m: float
    angle_degrees: float
    reflection_gain: float
    wall_hits: tuple[int,...]
    image_index: tuple[int,...]

    def __post_init__(self):
        for name,lo,hi in (('distance_m',.01,343),('angle_degrees',0,180),('reflection_gain',0,1)):
            number(getattr(self,name),lo,hi,name)
            object.__setattr__(self,name,float(getattr(self,name)))
        require(isinstance(self.wall_hits,(tuple,list)) and len(self.wall_hits)==6,'Expected six wall hit counts')
        for n in self.wall_hits:integer(n,0,3,'wall hits')
        object.__setattr__(self,'wall_hits',tuple(self.wall_hits))
        require(sum(self.wall_hits)<=3,'Reflection order exceeds three')
        require(isinstance(self.image_index,(tuple,list)) and len(self.image_index)==3,'Expected image cell index')
        for n in self.image_index:integer(n,-3,3,'image cell index')
        object.__setattr__(self,'image_index',tuple(self.image_index))
        expected=[]
        for n in self.image_index:
            extent=abs(n)
            expected.extend((extent//2,extent//2) if extent%2==0 else
                ((extent//2,extent//2+1) if n>0 else (extent//2+1,extent//2)))
        require(tuple(expected)==self.wall_hits,'Inconsistent image boundary hits')
        require(any(self.wall_hits) or self.reflection_gain==1,'Direct path must have unity boundary gain')

    @property
    def delay_frames(self):return self.distance_m*RATE/343.

    def amplitude(self,pattern):
        return self.reflection_gain*pattern.response(self.angle_degrees)/max(.25,self.distance_m)


@dataclass(frozen=True)
class RoomSourceCapture:
    """One emitter input, containing its direct path followed by reflected paths."""
    id: str
    source: Endpoint
    paths: tuple[PropagationPath,...]
    field: RoomField | None = field(default=None, metadata={'identity_omit_none':True})

    def __post_init__(self):
        identifier(self.id);require(isinstance(self.source,Endpoint),'Expected emitter endpoint')
        typed_tuple(self,'paths',PropagationPath)
        require(0<len(self.paths)<=63,'Invalid capture path budget')
        require(self.field is None or (isinstance(self.field,RoomField) and
                len(self.field.path_bands)==len(self.paths)),'Room field must describe each path')
        images=tuple(p.image_index for p in self.paths)
        require(images[0]==(0,)*3 and len(set(images))==len(images),'Expected unique images with direct path first')


@dataclass(frozen=True)
class RoomMicrophoneDefinition(EquipmentDefinition):
    """Mono receiver with compiled geometry; display rounding never affects DSP."""
    room: str='live-room'
    arrivals: tuple[RoomSourceCapture,...]=()
    pattern: MicrophonePattern=MicrophonePattern.CARDIOID
    sensitivity: RangedNumber=1
    low_cut_hz: RangedNumber=40
    high_cut_hz: RangedNumber=10000
    filter_frames: int=256
    scene_id: str=''
    compiler_id: str=''
    MODEL_VERSIONS: ClassVar[tuple[str,...]]=('1','2','3')
    KIND: ClassVar[str]='room-microphone'

    def __post_init__(self):
        super().__post_init__();identifier(self.room);typed_tuple(self,'arrivals',RoomSourceCapture)
        require(0<len(self.arrivals)<=24 and len({a.id for a in self.arrivals})==len(self.arrivals),'Invalid room capture inventory')
        require(len({a.source for a in self.arrivals})==len(self.arrivals),'Duplicate emitter capture')
        require(all(a.id not in ('out','sum','capsule') for a in self.arrivals),'Reserved capture id')
        require(isinstance(self.pattern,MicrophonePattern),'Expected microphone pattern')
        require(all((a.field is not None)==(self.model_version=='3') for a in self.arrivals),
                'Resolved room field requires microphone model three')
        for name,spec in (('sensitivity',SENSITIVITY),('low_cut_hz',LOW_CUT),('high_cut_hz',HIGH_CUT)):
            object.__setattr__(self,name,spec.from_dsp(getattr(self,name)))
        low,high=self.low_cut_hz.as_int(),self.high_cut_hz.as_dsp_float()
        require(not high or low<high,'Microphone low cut must be below high cut')
        integer(self.filter_frames,32,512,'filter extent')
        require(isinstance(self.scene_id,str) and len(self.scene_id)==64 and all(c in '0123456789abcdef' for c in self.scene_id),'Expected scene digest')
        require(isinstance(self.compiler_id,str) and 0<len(self.compiler_id)<=160,'Expected compiler identity')

    @property
    def response_frames(self):
        return 1+(bool(self.low_cut_hz.as_int())+bool(self.high_cut_hz.as_dsp_float()))*(self.filter_frames-1)

    @property
    def early_tail_frames(self):
        return max(propagation_tail(path.delay_frames, self.model_version)
                   for arrival in self.arrivals for path in arrival.paths) + self.response_frames - 1

    @property
    def tail_frames(self):
        return max(room_field_extent(a) if a.field else
                   max(propagation_tail(p.delay_frames,self.model_version) for p in a.paths)
                   for a in self.arrivals)+self.response_frames-1

    @property
    def processing_latency_frames(self):return propagation_latency(self.model_version)

    @property
    def component(self):
        path=(self.id,)
        children=tuple(ComponentDefinition(a.id,'Arrival / '+a.id,(audio_in(),audio_out()),
            panel=panel((*path,a.id),'Geometric capture',(('direct',f'{a.paths[0].distance_m:.2f} m / {a.paths[0].angle_degrees:.1f} deg'),
                ('reflections',len(a.paths)-1)))) for a in self.arrivals)
        children+=(ComponentDefinition('sum','Capsule pressure sum',(audio_in(),audio_out())),
            ComponentDefinition('capsule','Microphone response',(audio_in(),audio_out()),panel=panel((*path,'capsule'),'Capsule response',
                (('low_cut',self.low_cut_hz),('high_cut',self.high_cut_hz),('sensitivity',self.sensitivity)))))
        routes=tuple(c for a in self.arrivals for c in (wire(None,a.id,a.id,'in'),wire(a.id,'out','sum','in')))
        routes+=(wire('sum','out','capsule','in'),wire('capsule','out',None,'out'))
        settings=(('pattern',self.pattern.value),('processing_latency',str(self.processing_latency_frames)+' samples'))
        component=self.project_component(ComponentDefinition(self.id,self.label,(*tuple(audio_in(a.id) for a in self.arrivals),audio_out()),
            children,routes,panel(path,self.label,settings),child_layout=ChildLayout.GRID,child_columns=2))
        from .microphone_panel import compact_microphone_component
        return compact_microphone_component(component,
            tuple((a.source.device+'.'+a.source.port,f'Direct approx {a.paths[0].distance_m:.2f} m / {a.paths[0].angle_degrees:.1f} deg; {len(a.paths)-1} reflections') for a in self.arrivals),
            f'Low {self.low_cut_hz.as_int()} Hz / high {self.high_cut_hz.as_dsp_float():g} Hz / sensitivity {self.sensitivity.text}')

    def capture_fields(self):
        """Encode capture fields to merge into the original serialized device envelope."""
        result=dict(kind=self.KIND,
            room=self.room,pattern=self.pattern.value,sensitivity=self.sensitivity.as_dsp_float(),
            lowCutHz=self.low_cut_hz.as_int(),highCutHz=self.high_cut_hz.as_dsp_float(),filterFrames=self.filter_frames,
            sceneId=self.scene_id,compilerId=self.compiler_id,
            arrivals=[dict(id=a.id,source=[a.source.device,a.source.port],paths=[dict(distanceM=p.distance_m,
                angleDegrees=p.angle_degrees,reflectionGain=p.reflection_gain,wallHits=list(p.wall_hits),imageIndex=list(p.image_index)) for p in a.paths]) for a in self.arrivals])
        if self.model_version=='3':
            result['modelVersion']='3'
            for saved,arrival in zip(result['arrivals'],self.arrivals):
                saved['field']=arrival.field.payload()
        return result


def room_field_extent(arrival):
    field = arrival.field
    if field is None:
        raise ValueError('Missing room field')
    early = max(propagation_tail(p.delay_frames,'3') for p in arrival.paths)
    diffuse = field.mix_seconds + max(field.decay_seconds) if field.gain else 0
    if field.coupled_space and field.coupled_space.gain:
        diffuse = max(diffuse,field.coupled_space.delay_seconds+max(field.coupled_space.decay_seconds))
    if field.modes:
        diffuse = max(diffuse,max(t for _,t,_ in field.modes))
    if not diffuse:
        return early
    remaining = math.ceil(arrival.paths[0].delay_frames + diffuse*RATE) + propagation_latency('3')
    return max(early,min(4*RATE-1024,remaining))
