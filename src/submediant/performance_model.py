"""Musical data and explicit equipment bindings, independent of rendering."""
from dataclasses import dataclass,field,replace
import json
from enum import Enum
from pathlib import Path

from .phrase_directions import PhraseDirection,BeatClock
from .percussion_events import PercussionEvent,EVENT_TYPES,event_order,decode_event
from .component_model import (RATE,MAX_FRAMES,InstrumentFamily,identifier,text,integer,number,
                              require,record,typed_tuple)


class ResolvedPerformanceEvent:
    """Marker for immutable events compiled before executing a performance port."""


@dataclass(frozen=True)
class BendPoint:
    """A pitch offset at a frame relative to the start of one note.

    ``offset_frames`` must be nonnegative and inside the note gate; ``semitones``
    is a signed displacement in [-12, 12], not an absolute MIDI pitch. Note bend
    points must be strictly ordered. Instrument-specific validation decides which
    articulations are supported."""
    offset_frames: int
    semitones: float

    def __post_init__(self):
        integer(self.offset_frames,0,MAX_FRAMES,'bend offset')
        number(self.semitones,-12,12,'pitch bend')


@dataclass(frozen=True)
class Note:
    """An immutable pitched event on the 24,000 Hz score clock.

    Args:
        id: Unique event identifier within its part.
        start_frame: Absolute, zero-based attack frame.
        duration_frames: Positive gate length; natural instrument decay can outlast it.
        pitch: MIDI note number in [0, 127].
        velocity: Dimensionless attack strength in [0, 1].
        voice: Instrument-specific lane, such as ``string-1`` or ``bar-65``.
            Notes on the same lane must not overlap within a part.
        slide_from: Previous same-voice note ID for a contiguous string slide.
        bends: Ordered pitch offsets relative to this note's attack.
        finger_lift: Whether to include the instrument's finger-lift articulation.

    Construction validates general bounds; studio planning also validates the
    instrument's pitch range, voice names, and supported articulations. A Note
    alone contains no instrument implementation and produces no audio."""
    id: str
    start_frame: int
    duration_frames: int
    pitch: int
    velocity: float
    voice: str
    slide_from: str | None=None
    bends: tuple[BendPoint,...]=()
    finger_lift: bool=True

    def __post_init__(self):
        identifier(self.id);identifier(self.voice)
        integer(self.start_frame,0,MAX_FRAMES-1,'note start')
        integer(self.duration_frames,1,MAX_FRAMES-self.start_frame,'note duration')
        integer(self.pitch,0,127,'MIDI pitch');number(self.velocity,0,1,'velocity')
        if self.slide_from is not None: identifier(self.slide_from)
        typed_tuple(self,'bends',BendPoint)
        require(type(self.finger_lift) is bool,'Invalid finger lift articulation')
        require(len(self.bends)<=64 and all(p.offset_frames<self.duration_frames for p in self.bends)
                and all(a.offset_frames<b.offset_frames for a,b in zip(self.bends,self.bends[1:])),'Invalid bend point order or duration')

    @property
    def end_frame(self): return self.start_frame+self.duration_frames


class StrumDirection(Enum):
    """Order in which numbered strings attack: DOWN ascending, UP descending."""
    DOWN='down'
    UP='up'


@dataclass(frozen=True)
class StringPitch:
    """One MIDI pitch on a numbered ``string-1`` through ``string-12`` voice."""
    voice: str
    pitch: int
    def __post_init__(self):
        identifier(self.voice);integer(self.pitch,0,127,'strummed pitch')
        require(self.voice.startswith('string-') and self.voice[7:].isdigit() and 1<=int(self.voice[7:])<=12 and self.voice==f'string-{int(self.voice[7:])}','Invalid strummed string')


@dataclass(frozen=True)
class StrummedChord:
    """A chord expanded into individual string Note events.

    The first attack occurs at ``start_frame`` and the last at
    ``start_frame + spread_frames``. Each generated note ends at the chord's
    common gate end. ``direction`` controls numeric string order; ``strings``
    requires 2–12 unique StringPitch voices. Call ``expand()`` to obtain notes."""
    id: str
    start_frame: int
    duration_frames: int
    velocity: float
    direction: StrumDirection
    spread_frames: int
    strings: tuple[StringPitch,...]
    def __post_init__(self):
        identifier(self.id);require(len(self.id)<=48,'Strum id too long')
        integer(self.start_frame,0,MAX_FRAMES-1,'strum start');integer(self.duration_frames,1,MAX_FRAMES-self.start_frame,'strum duration')
        number(self.velocity,0,1,'strum velocity');require(isinstance(self.direction,StrumDirection),'Invalid strum direction')
        integer(self.spread_frames,0,self.duration_frames-1,'strum spread');typed_tuple(self,'strings',StringPitch)
        require(2<=len(self.strings)<=12 and len({s.voice for s in self.strings})==len(self.strings),'Invalid chord strings')
    def expand(self):
        order=sorted(self.strings,key=lambda s:int(s.voice[7:]),reverse=self.direction is StrumDirection.UP)
        return tuple(Note(f'{self.id}-{s.voice}',self.start_frame+(offset:=i*self.spread_frames//(len(order)-1)),self.duration_frames-offset,s.pitch,self.velocity,s.voice) for i,s in enumerate(order))
    @classmethod
    def from_dict(cls,data):
        record(data,('id','startFrame','durationFrames','velocity','direction','spreadFrames','strings'))
        require(isinstance(data['strings'],list),'Expected strummed strings')
        strings=[]
        for s in data['strings']:
            record(s,('voice','pitch'));strings.append(StringPitch(s['voice'],s['pitch']))
        return cls(data['id'],data['startFrame'],data['durationFrames'],data['velocity'],StrumDirection(data['direction']),data['spreadFrames'],tuple(strings))


@dataclass(frozen=True)
class MusicalPart:
    """An immutable collection of events for one instrument family.

    ``id`` is the key used by PerformanceBinding. ``family`` is an
    InstrumentFamily from ``submediant.component_model``. ``notes`` contains
    pitched Note/BowedNote events, sorted by attack, voice, and ID. ``events``
    contains drum/cymbal/control events and requires a separate PERCUSSION part
    with no pitched notes. IDs are unique within each event collection. Overlap
    is allowed across different voices, but not within one pitched voice."""
    id: str
    family: InstrumentFamily
    notes: tuple[Note,...]
    events: tuple[PercussionEvent,...]=()

    def __post_init__(self):
        identifier(self.id);require(isinstance(self.family,InstrumentFamily),'Invalid instrument family')
        typed_tuple(self,'notes',Note)
        require(isinstance(self.events,(tuple,list)) and all(isinstance(e,EVENT_TYPES) for e in self.events),'Invalid percussion events')
        object.__setattr__(self,'events',tuple(sorted(self.events,key=event_order)))
        require(not self.events or self.family is InstrumentFamily.PERCUSSION and not self.notes,'Percussion events require a separate percussion part')
        require(len({e.id for e in self.events})==len(self.events) and len(self.events)<=4096,'Duplicate or excessive percussion events')
        require(len(self.notes)<=4096 and len({n.id for n in self.notes})==len(self.notes),'Duplicate note ID or too many notes')
        notes=tuple(sorted(self.notes,key=lambda n:(n.start_frame,n.voice,n.id)))
        object.__setattr__(self,'notes',notes)
        prior={}
        for note in notes:
            previous=prior.get(note.voice)
            require(previous is None or previous.end_frame<=note.start_frame,'Same-voice notes overlap')
            if note.slide_from is not None:
                require(self.family is InstrumentFamily.STRING and previous is not None and previous.id==note.slide_from
                        and previous.end_frame==note.start_frame and previous.pitch!=note.pitch and note.duration_frames>=2,'Invalid slide source or timing')
            prior[note.voice]=note


@dataclass(frozen=True)
class MusicalSong:
    """An authored score independent of equipment and routing.

    Args:
        title: Nonempty display title.
        duration_frames: Authored score length at 24,000 frames per second.
            All gates and attacks must fit; rendered instrument/effect tails may
            extend the output beyond this length.
        parts: One to sixteen uniquely named MusicalPart objects.
        sample_rate: Must be 24,000; the selected studio owns mono/stereo output.
        source_path: Optional origin used to protect input files during export.
        tempo_bpm: Optional constant tempo, required for beat-scoped phrases.
        phrases: Nonoverlapping directions for the selected parts.

    Construct this type directly to compose a new performance. Use ``load`` or
    ``from_dict`` for a ``submediant.performance`` version-1 document. This is
    separate from SongData, which imports an already authored Wiggle sequence."""
    title: str
    duration_frames: int
    parts: tuple[MusicalPart,...]
    sample_rate: int=RATE
    source_path: Path | None=field(default=None,compare=False)
    tempo_bpm: float|None=field(default=None,kw_only=True,metadata={"identity":False})
    phrases: tuple[PhraseDirection,...]=field(default=(),kw_only=True,metadata={"identity":False})

    def __post_init__(self):
        if self.source_path is not None: object.__setattr__(self,'source_path',Path(self.source_path).resolve())
        text(self.title);integer(self.duration_frames,1,MAX_FRAMES,'song duration')
        require(type(self.sample_rate) is int and self.sample_rate==RATE,'Musical profile requires mono 24 kHz')
        typed_tuple(self,'parts',MusicalPart)
        require(0<len(self.parts)<=16 and len({p.id for p in self.parts})==len(self.parts),'Duplicate or invalid musical parts')
        require(sum(len(p.notes)+len(p.events) for p in self.parts)<=8192,'Too many song notes')
        require(all(n.end_frame<=self.duration_frames for p in self.parts for n in p.notes),'Note outside authored song duration')
        require(all(e.frame<self.duration_frames for p in self.parts for e in p.events),'Percussion event outside song duration')
        typed_tuple(self,'phrases',PhraseDirection)
        require(len(self.phrases)<=128 and len({p.id for p in self.phrases})==len(self.phrases),'Duplicate/excessive phrase directions')
        if self.tempo_bpm is not None: BeatClock(self.tempo_bpm)
        require(not self.phrases or self.tempo_bpm is not None,'Beat-scoped phrases require tempoBpm')
        if self.phrases:
            clock=BeatClock(self.tempo_bpm)
            for phrase in self.phrases:
                require(set(phrase.parts)<=set(p.id for p in self.parts),'Unknown phrase part')
                require(clock.frame(phrase.end_beat)<=self.duration_frames,'Phrase exceeds authored duration')
                require(clock.frame(phrase.end_beat)>clock.frame(phrase.start_beat),'Phrase is empty after frame quantization')
            for part in self.parts:
                spans=sorted((p for p in self.phrases if part.id in p.parts),key=lambda p:p.start_beat)
                require(all(a.end_beat<=b.start_beat for a,b in zip(spans,spans[1:])),'Overlapping phrase directions on one part')


    @classmethod
    def load(cls,path):
        """Load a version-1 musical score JSON file and retain its source path."""
        return replace(cls.from_dict(json.loads(Path(path).read_text())),source_path=Path(path))

    @classmethod
    def from_dict(cls,data):
        """Validate score JSON, expanding strums and decoding typed notes and directions."""
        record(data,('format','version','title','sampleRate','durationFrames','parts'),('tempoBpm','phrases'))
        require(data['format']=='submediant.performance' and type(data['version']) is int and data['version']==1,'Unsupported musical song format')
        require(isinstance(data['parts'],list) and 0<len(data['parts'])<=16,'Expected 1-16 musical parts')
        parts=[]
        for part in data['parts']:
            record(part,('id','family'),('notes','events','strums'));require(isinstance(part.get('notes',[]),list) and len(part.get('notes',[]))<=4096,'Expected bounded note list')
            require(isinstance(part.get('events',[]),list) and len(part.get('events',[]))<=4096,'Expected bounded event list')
            notes=[]
            for n in part.get('notes',[]):
                record(n,('id','startFrame','durationFrames','pitch','velocity','voice'),('slideFrom','bends','fingerLift','bow'))
                bends=n.get('bends',[])
                require(isinstance(bends,list) and len(bends)<=64,'Expected bounded bend points')
                points=[]
                for b in bends:
                    record(b,('offsetFrames','semitones'));points.append(BendPoint(b['offsetFrames'],b['semitones']))
                args=(n['id'],n['startFrame'],n['durationFrames'],n['pitch'],n['velocity'],n['voice'],n.get('slideFrom'),tuple(points),n.get('fingerLift',True))
                if 'bow' in n:
                    from .bowed_performance import BowedNote,BowTechnique
                    notes.append(BowedNote(*args,bow=BowTechnique.from_dict(n['bow'])))
                else: notes.append(Note(*args))
            require(isinstance(part.get('strums',[]),list) and len(part.get('strums',[]))<=512,'Expected bounded strum list')
            require(not part.get('strums') or part['family']=='string','Strums require string instruments')
            for chord in part.get('strums',[]): notes.extend(StrummedChord.from_dict(chord).expand())
            parts.append(MusicalPart(part['id'],InstrumentFamily(part['family']),tuple(notes),tuple(decode_event(e) for e in part.get('events',[]))))
        require(isinstance(data.get('phrases',[]),list),'Expected phrase list')
        return cls(data['title'],data['durationFrames'],tuple(parts),data['sampleRate'],tempo_bpm=data.get('tempoBpm'),phrases=tuple(PhraseDirection.from_dict(p) for p in data.get('phrases',[])))


@dataclass(frozen=True)
class PartAssignment:
    """Bind a musical part ID to one equipment device ID.

    Both names refer to existing objects when a session is planned. Bindings are
    explicit: part names never select instrument implementations implicitly."""
    part: str
    device: str

    def __post_init__(self): identifier(self.part);identifier(self.device)


@dataclass(frozen=True)
class PerformanceBinding:
    """Immutable, one-to-one assignments from score parts to devices.

    ``assignments`` contains PartAssignment objects. A part can occur only once,
    and multiple parts cannot share one instrument. Session planning checks that
    all score parts are assigned and that their families match the selected
    devices. ``source_path`` records an optional binding file for export protection.
    Use ``load`` or ``from_dict`` for version-1 ``submediant.binding`` JSON."""
    assignments: tuple[PartAssignment,...]
    source_path: Path | None=field(default=None,compare=False)

    def __post_init__(self):
        if self.source_path is not None: object.__setattr__(self,'source_path',Path(self.source_path).resolve())
        typed_tuple(self,'assignments',PartAssignment)
        require(len(self.assignments)<=16 and len({a.part for a in self.assignments})==len(self.assignments),'Duplicate part assignment')
        require(len({a.device for a in self.assignments})==len(self.assignments),'Multiple parts cannot share an instrument')
        object.__setattr__(self,'assignments',tuple(sorted(self.assignments,key=lambda a:a.part)))

    @classmethod
    def load(cls,path):
        """Read version-1 binding JSON and retain its origin for export protection."""
        return replace(cls.from_dict(json.loads(Path(path).read_text())),source_path=Path(path))

    @classmethod
    def from_dict(cls,data):
        """Validate version-1 part-to-device assignment JSON and freeze the assignments."""
        record(data,('format','version','assignments'))
        require(data['format']=='submediant.binding' and type(data['version']) is int and data['version']==1,'Unsupported binding format')
        require(isinstance(data['assignments'],list),'Expected assignment list')
        values=[]
        for a in data['assignments']:
            record(a,('part','device'));values.append(PartAssignment(a['part'],a['device']))
        return cls(tuple(values))
