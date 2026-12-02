"""Explicit authoring compiler for finite shoebox early-reflection capture.

Room scenes are authoring inputs. The returned recording owns full-precision
resolved paths; rendering does not reconstruct geometry from provenance.
"""
from dataclasses import dataclass, replace
from itertools import product
import json
import math
from pathlib import Path
from pyiv import Config, get_injector
from .component_model import require, number, integer, identifier, typed_tuple, identity, text
from .equipment_model import Endpoint
from .microphone_model import MicrophoneDefinition
from .recording_model import RecordingStudioDefinition, AcousticEmitter
from .room_capture_model import PropagationPath, RoomSourceCapture, RoomMicrophoneDefinition


@dataclass(frozen=True)
class Point3:
    """Finite SI coordinates, also used for a nonzero microphone forward vector."""
    x: float
    y: float
    z: float
    def __post_init__(self):
        for k in ('x','y','z'):
            number(getattr(self,k),-100,100,k)
            object.__setattr__(self,k,float(getattr(self,k)))
    @property
    def xyz(self):return (self.x,self.y,self.z)


@dataclass(frozen=True)
class RoomSurface:
    """Effective nontransmitting broadband boundary; alpha is energy absorption."""
    label: str
    absorption: float
    def __post_init__(self):
        text(self.label);number(self.absorption,0,1,'surface absorption')
        object.__setattr__(self,'absorption',float(self.absorption))


@dataclass(frozen=True)
class ShoeboxRoom:
    """Six boundaries ordered x-min/x-max/y-min/y-max/floor/ceiling."""
    size: Point3
    surfaces: tuple[RoomSurface,...]
    def __post_init__(self):
        require(isinstance(self.size,Point3) and all(1<=v<=50 for v in self.size.xyz),'Invalid room dimensions')
        typed_tuple(self,'surfaces',RoomSurface);require(len(self.surfaces)==6,'Expected six room surfaces')
    def contains(self,point):return all(0<v<bound for v,bound in zip(point.xyz,self.size.xyz))


@dataclass(frozen=True)
class SourcePosition:
    """An exposed mono emitter endpoint and its location."""
    source: Endpoint
    position: Point3
    def __post_init__(self):
        require(isinstance(self.source,Endpoint) and isinstance(self.position,Point3),'Invalid source placement')


@dataclass(frozen=True)
class MicrophonePosition:
    """Microphone inventory ID, location and front-axis direction (normalized by compiler)."""
    id: str
    position: Point3
    forward: Point3
    def __post_init__(self):
        identifier(self.id)
        require(isinstance(self.position,Point3) and isinstance(self.forward,Point3),'Invalid microphone placement')
        require(math.hypot(*self.forward.xyz)>1e-12,'Microphone forward vector must be nonzero')


@dataclass(frozen=True)
class RoomScene:
    """Complete immutable arrangement for re-recording one shared room."""
    id: str
    room: ShoeboxRoom
    sources: tuple[SourcePosition,...]
    microphones: tuple[MicrophonePosition,...]
    reflection_order: int
    provenance: str
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.room,ShoeboxRoom),'Expected shoebox room')
        typed_tuple(self,'sources',SourcePosition);typed_tuple(self,'microphones',MicrophonePosition)
        require(0<len(self.sources)<=24 and len({s.source for s in self.sources})==len(self.sources),'Invalid source placements')
        require(0<len(self.microphones)<=24 and len({m.id for m in self.microphones})==len(self.microphones),'Invalid microphone placements')
        require(all(self.room.contains(p.position) for p in (*self.sources,*self.microphones)),'Placements must be inside room boundaries')
        integer(self.reflection_order,0,3,'reflection order')
        require(isinstance(self.provenance,str) and 0<len(self.provenance)<=4000,'Expected scene provenance')

    @classmethod
    def load(cls,path):
        """Load a strict, non-executable scene descriptor with metre coordinates."""
        return cls.from_dict(json.loads(Path(path).read_text()))

    @classmethod
    def from_dict(cls,d):
        """Decode descriptive geometry without constructing any capture processor."""
        from .component_model import record
        record(d,('format','version','id','sizeM','surfaces','sources','microphones','reflectionOrder','provenance'))
        require(d['format']=='submediant.room-scene' and type(d['version']) is int and d['version']==1,'Unsupported room scene')
        def point(v):
            require(isinstance(v,list) and len(v)==3,'Expected xyz vector');return Point3(*v)
        require(isinstance(d['surfaces'],list) and len(d['surfaces'])==6,'Expected six surfaces')
        surfaces=[]
        for s in d['surfaces']:
            record(s,('label','absorption'));surfaces.append(RoomSurface(**s))
        require(isinstance(d['sources'],list) and len(d['sources'])<=24,'Invalid scene sources')
        require(isinstance(d['microphones'],list) and len(d['microphones'])<=24,'Invalid scene microphones')
        sources=[];mics=[]
        for s in d['sources']:
            record(s,('source','positionM'));sources.append(SourcePosition(Endpoint.decode(s['source']),point(s['positionM'])))
        for m in d['microphones']:
            record(m,('id','positionM','forward'));mics.append(MicrophonePosition(m['id'],point(m['positionM']),point(m['forward'])))
        return cls(d['id'],ShoeboxRoom(point(d['sizeM']),tuple(surfaces)),tuple(sources),tuple(mics),d['reflectionOrder'],d['provenance'])


def axis_images(position,length,order):
    # Unfolded coordinates 2*n*L +/- source. Signed image indices distinguish
    # opposite paths that can share the same pair of boundary hit counts.
    images=[]
    for n in range(-order,order+1):
        for sign in (1,-1):
            low,high=(abs(n),abs(n)) if sign==1 else ((n-1,n) if n>=1 else (1-n,-n))
            if low+high<=order:images.append((2*n*length+sign*position,(low,high),2*n if sign==1 else 2*n-1))
    return images


class RoomCaptureCompiler:
    """Compile geometry into bounded direct/reflected paths, replacing old capture."""
    implementation_id='submediant.shoebox-early-images-v1'

    def compile(self,template: RecordingStudioDefinition,scene: RoomScene):
        require(isinstance(template,RecordingStudioDefinition) and isinstance(scene,RoomScene),'Expected typed recording and room scene')
        mics=tuple(d for d in template.devices if isinstance(d,MicrophoneDefinition))
        require(mics and len({e.room for e in template.emitters})==1,'Compiler requires one shared authored-direct capture room')
        require(not any(isinstance(d,RoomMicrophoneDefinition) for d in template.devices),'Recompile from the original direct-capture template')
        require({s.source for s in scene.sources}=={e.source for e in template.emitters},'Scene must place every emitter exactly once')
        require({m.id for m in scene.microphones}=={m.id for m in mics},'Scene must place every microphone exactly once')
        positions={m.id:m for m in scene.microphones};sources={s.source:s for s in scene.sources}
        compiled={}
        for mic in mics:
            captures=[];receiver=positions[mic.id]
            norm=math.hypot(*receiver.forward.xyz)
            for arrival in mic.arrivals:
                source=sources[arrival.source]
                axes=[axis_images(v,length,scene.reflection_order) for v,length in zip(source.position.xyz,scene.room.size.xyz)]
                paths=[]
                for images in product(*axes):
                    hits=tuple(n for _,pair,_ in images for n in pair)
                    if sum(hits)>scene.reflection_order:continue
                    direction=tuple(image[0]-r for image,r in zip(images,receiver.position.xyz))
                    distance=math.hypot(*direction)
                    require(distance>=.01,'Source and microphone must be at least 1 cm apart')
                    cosine=sum(d*f for d,f in zip(direction,receiver.forward.xyz))/(distance*norm)
                    angle=math.degrees(math.acos(max(-1.,min(1.,cosine))))
                    gain=math.prod((1-s.absorption)**(count/2) for s,count in zip(scene.room.surfaces,hits))
                    paths.append(PropagationPath(distance,angle,gain,hits,tuple(image[2] for image in images)))
                paths.sort(key=lambda p:(sum(p.wall_hits),p.image_index))
                captures.append(RoomSourceCapture(arrival.id,arrival.source,tuple(paths)))
            compiled[mic.id]=RoomMicrophoneDefinition(mic.id,mic.label,mic.model_version,skin=mic.skin,
                power_displays=mic.power_displays,parameter_bindings=mic.parameter_bindings,parameter_projection=mic.parameter_projection,
                room=scene.id,arrivals=tuple(captures),pattern=mic.pattern,sensitivity=mic.sensitivity,
                low_cut_hz=mic.low_cut_hz,high_cut_hz=mic.high_cut_hz,filter_frames=mic.filter_frames,
                scene_id=identity(scene),compiler_id=self.implementation_id)
        return replace(template,devices=tuple(compiled.get(d.id,d) for d in template.devices),
            emitters=tuple(AcousticEmitter(e.source,scene.id) for e in template.emitters))


class RoomCaptureConfig(Config):
    """Fresh authoring composition root; override get_compiler_class for extensions."""
    def get_compiler_class(self):return RoomCaptureCompiler
    def get_illustrator_class(self):
        from .room_illustration import RoomIllustrator
        return RoomIllustrator
    def configure(self):
        from .room_illustration import RoomIllustrator
        super().configure();self.register(RoomCaptureCompiler,self.get_compiler_class(),singleton=True)
        self.register(RoomIllustrator,self.get_illustrator_class(),singleton=True)
    def compile(self,template,scene):
        return get_injector(self).inject(RoomCaptureCompiler).compile(template,scene)

    def illustrate(self,scene,recording,path,*,options=None,protected_inputs=()):
        """Draw a validated compiled arrangement, without synthesizing audio."""
        from .room_illustration import RoomIllustrator,RoomIllustrationOptions
        injector=get_injector(self)
        return injector.inject(RoomIllustrator).render(scene,recording,injector.inject(RoomCaptureCompiler),path,
            options or RoomIllustrationOptions(),protected_inputs=protected_inputs)
