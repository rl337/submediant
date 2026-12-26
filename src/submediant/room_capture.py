"""Explicit authoring compiler for finite shoebox early-reflection capture.

Room scenes are authoring inputs. The returned recording owns full-precision
resolved paths; rendering does not reconstruct geometry from provenance.
"""
from dataclasses import dataclass, field, replace
from itertools import product
import json
import math
from pathlib import Path
from pyiv import Config, get_injector
from .component_model import require, number, integer, identifier, typed_tuple, identity, text
from .propagation_profile import SOUND_SPEED_M_S
from .equipment_model import Endpoint
from .microphone_model import MicrophoneDefinition
from .recording_model import RecordingStudioDefinition, AcousticEmitter
from .room_capture_model import PropagationPath, RoomSourceCapture, RoomMicrophoneDefinition
from .room_acoustics import RoomAcoustics, RoomField, bands, room_modes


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
    forward: Point3 | None = field(default=None, metadata={'identity_omit_none':True})
    directivity: tuple | None = field(default=None, metadata={'identity_omit_none':True})
    def __post_init__(self):
        require(isinstance(self.source,Endpoint) and isinstance(self.position,Point3),'Invalid source placement')
        require((self.forward is None)==(self.directivity is None),'Specify both source forward and directivity')
        if self.forward is not None:
            require(isinstance(self.forward,Point3) and math.hypot(*self.forward.xyz)>0,'Invalid source forward')
            object.__setattr__(self,'directivity',bands(self.directivity))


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
    """Immutable shoebox geometry, source positions and microphone poses.

    Version 1 scenes model broadband early reflections. A version 2 scene
    supplies banded acoustics for early paths, room modes and late decay.
    """
    id: str
    room: ShoeboxRoom
    sources: tuple[SourcePosition,...]
    microphones: tuple[MicrophonePosition,...]
    reflection_order: int
    provenance: str
    acoustics: RoomAcoustics | None = field(default=None, metadata={'identity_omit_none':True})
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.room,ShoeboxRoom),'Expected shoebox room')
        typed_tuple(self,'sources',SourcePosition);typed_tuple(self,'microphones',MicrophonePosition)
        require(0<len(self.sources)<=24 and len({s.source for s in self.sources})==len(self.sources),'Invalid source placements')
        require(0<len(self.microphones)<=24 and len({m.id for m in self.microphones})==len(self.microphones),'Invalid microphone placements')
        require(all(self.room.contains(p.position) for p in (*self.sources,*self.microphones)),'Placements must be inside room boundaries')
        integer(self.reflection_order,0,3,'reflection order')
        require(self.acoustics is None or isinstance(self.acoustics,RoomAcoustics),'Invalid room acoustics')
        require(self.acoustics is not None or all(s.forward is None for s in self.sources),
                'Source directivity requires banded room acoustics')
        require(isinstance(self.provenance,str) and 0<len(self.provenance)<=4000,'Expected scene provenance')

    def payload(self):
        sources=[]
        for p in self.sources:
            source=dict(source=[p.source.device,p.source.port],positionM=list(p.position.xyz))
            if p.forward is not None:
                source.update(forward=list(p.forward.xyz),directivity=list(p.directivity))
            sources.append(source)
        result=dict(format='submediant.room-scene',version=2 if self.acoustics else 1,id=self.id,
                    sizeM=list(self.room.size.xyz),
                    surfaces=[dict(label=s.label,absorption=s.absorption) for s in self.room.surfaces],
                    sources=sources, microphones=[dict(id=m.id,positionM=list(m.position.xyz),
                        forward=list(m.forward.xyz)) for m in self.microphones],
                    reflectionOrder=self.reflection_order,provenance=self.provenance)
        if self.acoustics:
            result['acoustics']=self.acoustics.payload()
        return result

    @classmethod
    def load(cls,path):
        """Load a strict, non-executable scene descriptor with metre coordinates."""
        return cls.from_dict(json.loads(Path(path).read_text()))

    @classmethod
    def from_dict(cls,d):
        """Decode descriptive geometry without constructing any capture processor."""
        from .component_model import record
        record(d,('format','version','id','sizeM','surfaces','sources','microphones','reflectionOrder','provenance'),('acoustics',))
        require(d['format']=='submediant.room-scene' and type(d['version']) is int and d['version'] in (1,2),'Unsupported room scene')
        require(('acoustics' in d)==(d['version']==2),'Acoustics requires scene version two')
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
            record(s,('source','positionM'),('forward','directivity'))
            sources.append(SourcePosition(Endpoint.decode(s['source']),point(s['positionM']),
                                          point(s['forward']) if 'forward' in s else None,s.get('directivity')))
        for m in d['microphones']:
            record(m,('id','positionM','forward'));mics.append(MicrophonePosition(m['id'],point(m['positionM']),point(m['forward'])))
        return cls(d['id'],ShoeboxRoom(point(d['sizeM']),tuple(surfaces)),tuple(sources),tuple(mics),d['reflectionOrder'],d['provenance'],RoomAcoustics.decode(d['acoustics']) if 'acoustics' in d else None)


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

    def emission_position(self, source: Point3, receiver: Point3, velocity_m_s: Point3) -> Point3:
        """Direct-path emission point for constant velocity and a stationary receiver.

        Source coordinates specify position at reception. No Doppler amplitude correction.
        """
        require(math.hypot(*velocity_m_s.xyz) < SOUND_SPEED_M_S, 'Expected subsonic motion')
        point = source
        for _ in range(64):
            delay = math.dist(point.xyz, receiver.xyz)/SOUND_SPEED_M_S
            earlier = Point3(*(p-delay*v for p, v in zip(source.xyz, velocity_m_s.xyz)))
            if math.dist(earlier.xyz, point.xyz) < 1e-13:
                return earlier
            point = earlier
        raise ValueError("Emission position did not converge")

    def compile(self,template: RecordingStudioDefinition,scene: RoomScene):
        require(isinstance(template,RecordingStudioDefinition) and isinstance(scene,RoomScene),'Expected typed recording and room scene')
        mics=tuple(d for d in template.devices if isinstance(d,MicrophoneDefinition))
        require(mics and len({e.room for e in template.emitters})==1,'Compiler requires one shared authored-direct capture room')
        require(not any(isinstance(d,RoomMicrophoneDefinition) for d in template.devices),'Recompile from the original direct-capture template')
        require({s.source for s in scene.sources}=={e.source for e in template.emitters},'Scene must place every emitter exactly once')
        require({m.id for m in scene.microphones}=={m.id for m in mics},'Scene must place every microphone exactly once')
        compiled={m.id:m for m in self.compile_microphones(mics,scene)}
        return replace(template,devices=tuple(compiled.get(d.id,d) for d in template.devices),
            emitters=tuple(AcousticEmitter(e.source,scene.id) for e in template.emitters))

    def compile_microphones(self,microphones,scene: RoomScene):
        """Compile geometry for independently supplied mono emissions.

        This validates endpoint inventory, not PCM existence or an executable
        equipment graph. Audio owners must bind and verify every saved emission.
        """
        require(isinstance(scene,RoomScene),'Expected typed room scene')
        require(isinstance(microphones,(tuple,list)) and 0<len(microphones)<=24,'Invalid microphone inventory')
        mics=tuple(microphones)
        require(all(isinstance(m,MicrophoneDefinition) for m in mics),'Expected original authored microphones')
        require(len({m.id for m in mics})==len(mics),'Duplicate microphones')
        require({m.id for m in mics}=={m.id for m in scene.microphones},'Scene must place every microphone exactly once')
        expected={s.source for s in scene.sources}
        require(all(len(m.arrivals)==len(expected) and {a.source for a in m.arrivals}==expected for m in mics),
                'Every microphone must capture every declared source exactly once')
        require(sum(len(m.arrivals) for m in mics)<=128,'Capture arrival budget exceeded')
        positions={m.id:m for m in scene.microphones};sources={s.source:s for s in scene.sources}
        compiled={}
        acoustics=scene.acoustics
        scene_id=identity(scene)
        size=scene.room.size.xyz
        decay=acoustics.decay(size) if acoustics else None
        for mic in mics:
            captures=[];receiver=positions[mic.id]
            norm=math.hypot(*receiver.forward.xyz)
            for arrival in mic.arrivals:
                source=sources[arrival.source]
                axes=[axis_images(v,length,scene.reflection_order) for v,length in zip(source.position.xyz,scene.room.size.xyz)]
                paths=[]
                path_bands={}
                for images in product(*axes):
                    hits=tuple(n for _,pair,_ in images for n in pair)
                    if sum(hits)>scene.reflection_order:continue
                    direction=tuple(image[0]-r for image,r in zip(images,receiver.position.xyz))
                    distance=math.hypot(*direction)
                    require(distance>=.01,'Source and microphone must be at least 1 cm apart')
                    cosine=sum(d*f for d,f in zip(direction,receiver.forward.xyz))/(distance*norm)
                    angle=math.degrees(math.acos(max(-1.,min(1.,cosine))))
                    gain=math.prod((1-s.absorption)**(count/2) for s,count in zip(scene.room.surfaces,hits))
                    indices=tuple(image[2] for image in images)
                    paths.append(PropagationPath(distance,angle,gain,hits,indices))
                    if acoustics:
                        source_cosine=1.
                        if source.forward is not None:
                            # Unfolded source images have alternating parity on each axis.
                            source_cosine=sum(-d*f*(-1 if i%2 else 1)
                                              for d,f,i in zip(direction,source.forward.xyz,indices))
                            source_cosine=max(-1.,min(1.,source_cosine/(distance*math.hypot(*source.forward.xyz))))
                        path_bands[indices]=tuple(
                            math.prod(((1-a[band])*(1-s))**(count/2)
                                      for a,s,count in zip(acoustics.surface_bands,acoustics.scattering,hits))
                            *(1-(source.directivity[band] if source.directivity else 0.)*(1-source_cosine)/2)
                            for band in range(3))
                paths.sort(key=lambda p:(sum(p.wall_hits),p.image_index))
                resolved=None
                if acoustics:
                    mix=min(.17,max(.045,.7*max(size)/SOUND_SPEED_M_S))
                    mean_scatter=sum(acoustics.scattering)/6
                    gain=acoustics.late_gain*(.5+.5*mean_scatter)/max(.8,paths[0].distance_m**.5)
                    resolved=RoomField(tuple(path_bands[p.image_index] for p in paths),decay,mix,gain,
                        int(identity((scene.id,arrival.source))[:8],16),
                        int(identity((scene.id,receiver.id,receiver.position))[:8],16),
                        room_modes(size,source.position.xyz,receiver.position.xyz,decay[0],acoustics.mode_gain),
                        acoustics.coupled_space)
                captures.append(RoomSourceCapture(arrival.id,arrival.source,tuple(paths),resolved))
            compiled[mic.id]=RoomMicrophoneDefinition(mic.id,mic.label,'3' if acoustics else mic.model_version,skin=mic.skin,
                power_displays=mic.power_displays,parameter_bindings=mic.parameter_bindings,parameter_projection=mic.parameter_projection,
                room=scene.id,arrivals=tuple(captures),pattern=mic.pattern,sensitivity=mic.sensitivity,
                low_cut_hz=mic.low_cut_hz,high_cut_hz=mic.high_cut_hz,filter_frames=mic.filter_frames,
                scene_id=scene_id,compiler_id='submediant.shoebox-banded-field-v1' if acoustics else self.implementation_id)
        return tuple(compiled.values())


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
        """Resolve geometry and acoustics into a standalone recording definition."""
        return get_injector(self).inject(RoomCaptureCompiler).compile(template,scene)

    def compile_microphones(self,microphones,scene):
        """Resolve standalone microphone geometry without synthesizing sources."""
        return get_injector(self).inject(RoomCaptureCompiler).compile_microphones(microphones,scene)

    def illustrate(self,scene,recording,path,*,options=None,protected_inputs=()):
        """Draw a validated compiled arrangement, without synthesizing audio."""
        from .room_illustration import RoomIllustrator,RoomIllustrationOptions
        injector=get_injector(self)
        return injector.inject(RoomIllustrator).render(scene,recording,injector.inject(RoomCaptureCompiler),path,
            options or RoomIllustrationOptions(),protected_inputs=protected_inputs)
