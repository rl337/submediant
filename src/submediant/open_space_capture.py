"""Boundaryless direct capture, compiled into the existing recording runtime.

This acoustic space adds no reflections or reverberant field. It does not remove
acoustics embedded in its sources or add atmospheric/ground/weather modelling.
"""
from dataclasses import dataclass, replace
import json
import math
from pathlib import Path
from pyiv import Config, get_injector
from .component_model import require, identifier, typed_tuple, identity, record
from .microphone_model import MicrophoneDefinition
from .recording_model import RecordingStudioDefinition, AcousticEmitter
from .room_capture import Point3, SourcePosition, MicrophonePosition
from .room_capture_model import PropagationPath, RoomSourceCapture, RoomMicrophoneDefinition


@dataclass(frozen=True)
class OpenSpaceScene:
    """Finite source/receiver inventory in free space, with no enclosing box.

    Uses the existing capture budget: coordinates within +/-100 metres and
    source/receiver separation between .01 and343 metres. Directivity overrides
    beyond the microphone polar pattern are not qualified by this profile.
    """
    id: str
    sources: tuple[SourcePosition,...]
    microphones: tuple[MicrophonePosition,...]
    provenance: str

    def __post_init__(self):
        identifier(self.id);typed_tuple(self,'sources',SourcePosition)
        typed_tuple(self,'microphones',MicrophonePosition)
        require(0<len(self.sources)<=24 and len({s.source for s in self.sources})==len(self.sources),'Invalid source placements')
        require(0<len(self.microphones)<=24 and len({m.id for m in self.microphones})==len(self.microphones),'Invalid microphone placements')
        require(all(s.forward is None for s in self.sources),'Open space source directivity overrides are not supported')
        require(isinstance(self.provenance,str) and 0<len(self.provenance.strip())<=4000,'Expected bounded scene provenance')
        for source in self.sources:
            for mic in self.microphones:
                distance=math.dist(source.position.xyz,mic.position.xyz)
                require(.01<=distance<=343,'Open space source/microphone separation must be .01 to343 metres')

    def payload(self):
        return dict(format='submediant.open-space-scene',version=1,id=self.id,
            sources=[dict(source=[s.source.device,s.source.port],positionM=list(s.position.xyz)) for s in self.sources],
            microphones=[dict(id=m.id,positionM=list(m.position.xyz),forward=list(m.forward.xyz)) for m in self.microphones],
            provenance=self.provenance)

    @classmethod
    def from_dict(cls,d):
        from .equipment_model import Endpoint
        record(d,('format','version','id','sources','microphones','provenance'))
        require(d['format']=='submediant.open-space-scene' and type(d['version']) is int and d['version']==1,'Unsupported open space scene')
        def point(v):
            require(isinstance(v,list) and len(v)==3,'Expected xyz vector');return Point3(*v)
        require(isinstance(d['sources'],list) and 0<len(d['sources'])<=24,'Invalid scene sources')
        require(isinstance(d['microphones'],list) and 0<len(d['microphones'])<=24,'Invalid scene microphones')
        sources=[];mics=[]
        for s in d['sources']:
            record(s,('source','positionM'));sources.append(SourcePosition(Endpoint.decode(s['source']),point(s['positionM'])))
        for m in d['microphones']:
            record(m,('id','positionM','forward'));mics.append(MicrophonePosition(m['id'],point(m['positionM']),point(m['forward'])))
        return cls(d['id'],tuple(sources),tuple(mics),d['provenance'])

    @classmethod
    def load(cls,path):return cls.from_dict(json.loads(Path(path).read_text()))


class OpenSpaceCaptureCompiler:
    """Resolve exactly one direct path per source/receiver; no room-field DSP."""
    implementation_id='submediant.open-space-direct-v1'

    def compile(self,template:RecordingStudioDefinition,scene:OpenSpaceScene):
        require(isinstance(template,RecordingStudioDefinition) and isinstance(scene,OpenSpaceScene),'Expected typed recording and open space scene')
        mics=tuple(m for m in template.devices if isinstance(m,MicrophoneDefinition))
        require(mics and len({e.room for e in template.emitters})==1,'Compiler requires one shared authored-direct capture space')
        require(not any(isinstance(m,RoomMicrophoneDefinition) for m in template.devices),'Compile from original direct-capture template')
        require({s.source for s in scene.sources}=={e.source for e in template.emitters},'Scene must place every emitter exactly once')
        require({m.id for m in scene.microphones}=={m.id for m in mics},'Scene must place every microphone exactly once')
        sources={s.source:s for s in scene.sources};receivers={m.id:m for m in scene.microphones};compiled={}
        for mic in mics:
            receiver=receivers[mic.id];norm=math.hypot(*receiver.forward.xyz);captures=[]
            for arrival in mic.arrivals:
                source=sources[arrival.source]
                direction=tuple(s-r for s,r in zip(source.position.xyz,receiver.position.xyz))
                distance=math.hypot(*direction)
                cosine=sum(d*f for d,f in zip(direction,receiver.forward.xyz))/(distance*norm)
                angle=math.degrees(math.acos(max(-1.,min(1.,cosine))))
                path=PropagationPath(distance,angle,1,(0,)*6,(0,)*3)
                captures.append(RoomSourceCapture(arrival.id,arrival.source,(path,)))
            compiled[mic.id]=RoomMicrophoneDefinition(mic.id,mic.label,mic.model_version,skin=mic.skin,
                power_displays=mic.power_displays,parameter_bindings=mic.parameter_bindings,parameter_projection=mic.parameter_projection,
                room=scene.id,arrivals=tuple(captures),pattern=mic.pattern,sensitivity=mic.sensitivity,
                low_cut_hz=mic.low_cut_hz,high_cut_hz=mic.high_cut_hz,filter_frames=mic.filter_frames,
                scene_id=identity(scene),compiler_id=self.implementation_id)
        return replace(template,devices=tuple(compiled.get(m.id,m) for m in template.devices),
            emitters=tuple(AcousticEmitter(e.source,scene.id) for e in template.emitters))


class OpenSpaceCaptureConfig(Config):
    """Owning composition root; fresh config/injector per compilation."""
    def get_compiler_class(self):return OpenSpaceCaptureCompiler
    def configure(self):
        super().configure();self.register(OpenSpaceCaptureCompiler,self.get_compiler_class(),singleton=True)
    def compile(self,template,scene):return get_injector(self).inject(OpenSpaceCaptureCompiler).compile(template,scene)
