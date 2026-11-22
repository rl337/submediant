"""Explicit editorial gain variants of imported, baked-pitch graph timelines."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json
from .component_model import record,require,identifier,typed_tuple,identity
from .song_model import SongData,SourceRef,Bus
from .phrase_directions import PerformanceMode,DirectionProfile,InterpretationTrace
from .family_expression import FrameDirection,ExpressionFamily,ExpressionEvaluator
from .sequence_execution import SequenceRenderer

@dataclass(frozen=True)
class TimelineGroup:
    id: str
    family: ExpressionFamily
    sources: tuple[SourceRef,...]
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.family,ExpressionFamily),'Expected expression family');typed_tuple(self,'sources',SourceRef)
        require(self.sources and len(set(self.sources))==len(self.sources),'Empty or duplicate source mapping')

@dataclass(frozen=True)
class TimelinePhrase:
    direction: FrameDirection
    parts: tuple[str,...]
    def __post_init__(self):
        require(isinstance(self.direction,FrameDirection),'Expected frame direction')
        require(isinstance(self.parts,(list,tuple)) and self.parts and len(set(self.parts))==len(self.parts),'Invalid phrase targets')
        object.__setattr__(self,'parts',tuple(self.parts))
        for p in self.parts:identifier(p)

@dataclass(frozen=True)
class TimelineDirections:
    source_sha256: str
    groups: tuple[TimelineGroup,...]
    phrases: tuple[TimelinePhrase,...]
    def __post_init__(self):
        require(isinstance(self.source_sha256,str) and len(self.source_sha256)==64 and all(c in '0123456789abcdef' for c in self.source_sha256),'Invalid source digest')
        typed_tuple(self,'groups',TimelineGroup);typed_tuple(self,'phrases',TimelinePhrase)
        require(0<len(self.groups)<=32 and len({g.id for g in self.groups})==len(self.groups),'Invalid expression groups')
        require(len(self.phrases)<=128 and len({p.direction.id for p in self.phrases})==len(self.phrases),'Invalid phrase IDs/count')
        all_sources=[s for g in self.groups for s in g.sources];require(len(all_sources)<=10000 and len(set(all_sources))==len(all_sources),'Ambiguous or excessive source mapping')
        for p in self.phrases:require(set(p.parts)<={g.id for g in self.groups},'Unknown phrase target')
        for g in self.groups:
            spans=sorted((p.direction for p in self.phrases if g.id in p.parts),key=lambda s:s.start)
            require(all(a.stop<=b.start for a,b in zip(spans,spans[1:])),'Overlapping directions for a part')
    def validate_for(self,song):
        require(isinstance(song,SongData),'Expected typed imported song')
        require(sha256(song.provenance).hexdigest()==self.source_sha256,'Direction source SHA-256 mismatch')
        require({s for g in self.groups for s in g.sources}=={e.source for e in song.events},'Source mapping must cover exactly the placed assets')
        require(all(p.direction.stop<=song.output_frames for p in self.phrases),'Direction outside song output')
    @classmethod
    def load(cls,path):return cls.from_dict(json.loads(Path(path).read_text()))
    @classmethod
    def from_dict(cls,data):
        record(data,('format','version','sourceSha256','groups','phrases'))
        require(data['format']=='submediant.timeline-directions' and type(data['version']) is int and data['version']==1,'Unsupported timeline directions')
        require(isinstance(data['groups'],list) and isinstance(data['phrases'],list),'Expected direction lists')
        groups=[];phrases=[]
        for g in data['groups']:
            record(g,('id','family','sources'));require(isinstance(g['sources'],list),'Expected source list');refs=[]
            for r in g['sources']:
                record(r,('bus','bundle','root'));refs.append(SourceRef(Bus(r['bus']),r['bundle'],r['root']))
            groups.append(TimelineGroup(g['id'],ExpressionFamily(g['family']),tuple(refs)))
        for p in data['phrases']:
            record(p,('id','profile','startFrame','endFrame','parts'),('intensity','rampFrames'))
            phrases.append(TimelinePhrase(FrameDirection(p['id'],DirectionProfile(p['profile']),p['startFrame'],p['endFrame'],p.get('intensity',.5),p.get('rampFrames',0)),p['parts']))
        return cls(data['sourceSha256'],tuple(groups),tuple(phrases))

@dataclass(frozen=True)
class DirectedTimeline:
    song: SongData
    wav: bytes
    trace: tuple[InterpretationTrace,...]
    interpretation_identity: str
    changed_events: int

class TimelineDirectionCompiler:
    implementation_id='submediant.timeline-attack-directions-v1'
    def __init__(self,evaluator: ExpressionEvaluator,renderer: SequenceRenderer):self.evaluator,self.renderer=evaluator,renderer
    def compile(self,source: SongData,directions: TimelineDirections,mode: PerformanceMode=PerformanceMode.NORMAL):
        directions.validate_for(source);require(isinstance(mode,PerformanceMode),'Expected typed performance mode')
        # Check the source pin too; an overlay does not launder a corrupt import.
        original=self.renderer.render(source)
        mapping={s:g for g in directions.groups for s in g.sources};ordinals={}
        for g in directions.groups:
            # Simultaneous placements share an accent; input order cannot change it.
            times=sorted({e.offset_frames for e in source.events if mapping[e.source].id==g.id})
            ordinals[g.id]={t:i for i,t in enumerate(times)}
        wire=source.to_wire();changed=0
        for event,raw in zip(source.events,wire['events']):
            g=mapping[event.source];spans=tuple(p.direction for p in directions.phrases if g.id in p.parts)
            factor=self.evaluator.factor(g.family,event.offset_frames,ordinals[g.id][event.offset_frames],spans,mode)
            if factor!=1 and event.gain.value!=0:
                raw['gain']=event.gain.value*factor;changed+=1
        key=identity((self.implementation_id,self.evaluator.implementation_id,self.evaluator.options,directions,mode))
        trace=tuple(InterpretationTrace(g.id,p.direction.id,p.direction.profile.value,'suppressed' if mode is PerformanceMode.NON_EXPRESSIVE else 'resolved',g.family.value+' placement loudness at attack; baked pitches, rhythm and synthesis unchanged.') for p in directions.phrases for g in directions.groups if g.id in p.parts)
        if not changed:return DirectedTimeline(source,original,trace,key,0)
        wire['expectedWavSha256']='0'*64
        wire['performanceInterpretation']=dict(sourceSha256=directions.source_sha256,algorithm=self.implementation_id,identity=key,mode=mode.value,changedEvents=changed)
        draft=SongData.from_dict(wire);wav=self.renderer.render_candidate(draft)
        wire['expectedWavSha256']=sha256(wav).hexdigest();song=SongData.from_dict(wire)
        return DirectedTimeline(song,wav,trace,key,changed)
