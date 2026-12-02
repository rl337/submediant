"""Frame-based static presentations, independent of performance/audio definitions."""
from dataclasses import dataclass
from enum import Enum
from .component_model import identifier,text,integer,require,typed_tuple,identity
from .equipment_representation_model import EquipmentViewRequest,RouteOccurrence
from .observation_plan_model import ProductionView


class PlateAudioMode(Enum):
    DURING_AUDIO='during-audio'
    SILENT_INTRO='silent-introduction'
    SILENT_OUTRO='silent-context-outro'


@dataclass(frozen=True)
class FlatPlateOutput:
    width: int
    height: int
    fps: int
    def __post_init__(self):
        integer(self.width,1,3840,'flat plate width');integer(self.height,1,2160,'flat plate height')
        require((self.width,self.height) in ((854,480),(1920,1080),(3840,2160)),'Choose an independent standard flat output size')
        integer(self.fps,1,60,'plate video frame rate')


@dataclass(frozen=True)
class EquipmentPlate:
    id: str
    title: str
    view: ProductionView
    requests: tuple[EquipmentViewRequest,...]
    observation_rate: int
    start_sample: int
    stop_sample: int
    routes: tuple[RouteOccurrence,...]=()
    def __post_init__(self):
        identifier(self.id);text(self.title);require(isinstance(self.view,ProductionView),'Expected production view meaning')
        typed_tuple(self,'requests',EquipmentViewRequest);typed_tuple(self,'routes',RouteOccurrence)
        require(0<len(self.requests)<=256 and len({r.id for r in self.requests})==len(self.requests),'Invalid plate component inventory')
        require(len(self.routes)<=4096,'Plate route inventory exceeds bound')
        require(type(self.observation_rate) is int and self.observation_rate in (24000,48000),'Unsupported native observation clock')
        integer(self.start_sample,0,self.observation_rate*244-1,'static observation start')
        integer(self.stop_sample,self.start_sample+1,self.start_sample+self.observation_rate,'static observation stop')


@dataclass(frozen=True)
class RoomPlate:
    id: str
    title: str
    geometry: str
    capture: str
    def __post_init__(self):
        identifier(self.id);text(self.title);identifier(self.geometry);identifier(self.capture)


@dataclass(frozen=True)
class PlateHold:
    plate: str
    frames: int
    def __post_init__(self):identifier(self.plate);integer(self.frames,1,60*600,'plate hold frames')
    @classmethod
    def seconds(cls,plate,seconds,fps):
        integer(seconds,1,600,'whole hold seconds');integer(fps,1,60,'hold frame rate')
        return cls(plate,seconds*fps)


@dataclass(frozen=True)
class StaticPlatePlan:
    title: str
    audio_stage: str
    plates: tuple[EquipmentPlate|RoomPlate,...]
    holds: tuple[PlateHold,...]
    audio_mode: PlateAudioMode
    audio_start_frame: int
    outro_frames: int=0
    def __post_init__(self):
        text(self.title);identifier(self.audio_stage)
        typed_tuple(self,'plates',(EquipmentPlate,RoomPlate));typed_tuple(self,'holds',PlateHold)
        require(0<len(self.plates)<=64 and len({p.id for p in self.plates})==len(self.plates),'Duplicate/excessive plate definitions')
        require(0<len(self.holds)<=256,'Invalid hold inventory')
        require({h.plate for h in self.holds}=={p.id for p in self.plates},'Every hold must reference a defined plate and every plate must be used')
        require(isinstance(self.audio_mode,PlateAudioMode),'Choose an explicit audio timeline policy')
        integer(self.audio_start_frame,0,60*600,'audio video-frame origin')
        integer(self.outro_frames,0,60*600,'authored outro video frames')
        require((self.outro_frames>0) if self.audio_mode is PlateAudioMode.SILENT_OUTRO else self.outro_frames==0,'Only a silent outro accepts a positive authored outro duration')
        require(self.audio_mode is PlateAudioMode.SILENT_INTRO or self.audio_start_frame==0,'During-audio plates cannot shift the music')
        require(self.audio_mode is not PlateAudioMode.SILENT_INTRO or self.audio_start_frame>0,'A silent introduction requires a positive authored offset')
    @property
    def identity(self):return identity(self)


@dataclass(frozen=True)
class ScheduledPlate:
    plate: str
    start_frame: int
    stop_frame: int


@dataclass(frozen=True)
class CompiledPlateSchedule:
    plan_id: str
    output: FlatPlateOutput
    intervals: tuple[ScheduledPlate,...]
    audio_rate: int
    original_audio_frames: int
    audio_offset_samples: int
    video_frames: int
    outro_video_frames: int=0
    @property
    def performance_video_frames(self):return self.video_frames-self.outro_video_frames
    @property
    def soundtrack_frames(self):return self.original_audio_frames+self.audio_offset_samples
    @property
    def final_frame_extra_samples(self):
        # Rational numerator in audio-sample / fps units, never silently padded PCM.
        return self.performance_video_frames*self.audio_rate-self.soundtrack_frames*self.output.fps


def compile_plate_schedule(plan,output,*,audio_rate,audio_frames):
    require(isinstance(plan,StaticPlatePlan) and isinstance(output,FlatPlateOutput),'Expected typed plate plan/output')
    require(type(audio_rate) is int and audio_rate in (24000,48000),'Unsupported plate soundtrack clock')
    integer(audio_frames,1,audio_rate*246,'soundtrack frames')
    require(plan.audio_start_frame*audio_rate%output.fps==0,'Audio offset is not exactly representable at the sample clock')
    offset=plan.audio_start_frame*audio_rate//output.fps
    performance_count=((audio_frames+offset)*output.fps+audio_rate-1)//audio_rate
    count=performance_count+plan.outro_frames
    require(count<=output.fps*600,'Presentation exceeds duration bound')
    intervals=[];start=0
    for hold in plan.holds:
        intervals.append(ScheduledPlate(hold.plate,start,start+hold.frames));start+=hold.frames
    require(start==count,'Plate holds must cover the complete authored video-frame range exactly')
    if plan.audio_mode is PlateAudioMode.SILENT_OUTRO:
        require(any(h.start_frame==performance_count for h in intervals),'The context outro must start at the first whole video frame after the complete audio')
    return CompiledPlateSchedule(plan.identity,output,tuple(intervals),audio_rate,audio_frames,offset,count,plan.outro_frames)
