"""Immutable editorial passage directions in a constant-tempo score clock."""
from dataclasses import dataclass
from enum import Enum
from math import floor
from .component_model import identifier,number,require,record,RATE
from .ranged_values import FixedRange,RangedNumber

INTENSITY=FixedRange(0,1,3,3)

class PerformanceMode(Enum):
    """Global interpretation choice: NON_EXPRESSIVE, NORMAL, AWKWARD, or GOAT.

    Modes use each instrument family's supported expression. NON_EXPRESSIVE disables
    automatic interpretation; it does not erase explicitly authored controls."""
    NON_EXPRESSIVE='non-expressive'
    NORMAL='normal'
    AWKWARD='awkward'
    GOAT='goat'


@dataclass(frozen=True)
class PerformanceOptions:
    """Immutable global PerformanceMode supplied through equipment configuration."""
    mode: PerformanceMode=PerformanceMode.NORMAL
    def __post_init__(self):require(isinstance(self.mode,PerformanceMode),'Expected typed performance mode')


class DirectionProfile(Enum):
    """Versioned phrase-expression profile: AWKWARD or GOAT; interpreted per instrument family."""
    AWKWARD='awkward-v1'
    GOAT='goat-v1'


@dataclass(frozen=True)
class BeatClock:
    """Constant tempo in BPM (20–300); ``frame(beat)`` rounds absolute beats onto the 24 kHz clock."""
    bpm: float
    def __post_init__(self): number(self.bpm,20,300,'tempo BPM')
    def frame(self,beat):
        number(beat,0,512,'absolute beat')
        return floor(beat*60/self.bpm*RATE+.5)


@dataclass(frozen=True)
class PhraseDirection:
    """Apply a versioned expression profile to named parts over a beat interval.

    ``intensity`` is in [0, 1]; ``ramp_beats`` smooths both boundaries. The owning
    MusicalSong must supply tempo_bpm, contain the referenced parts, and reject
    overlapping directions on a part. Explicit directions refine global modes."""
    id: str
    profile: DirectionProfile
    start_beat: float
    end_beat: float
    parts: tuple[str,...]
    intensity: RangedNumber=.5
    ramp_beats: float=.25
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.profile,DirectionProfile),'Unknown direction profile')
        number(self.start_beat,0,512,'phrase start');number(self.end_beat,self.start_beat,512,'phrase end')
        require(self.end_beat>self.start_beat,'Empty phrase')
        require(isinstance(self.parts,(tuple,list)) and self.parts and len(set(self.parts))==len(self.parts),'Invalid phrase parts')
        object.__setattr__(self,'parts',tuple(self.parts))
        for part in self.parts: identifier(part)
        object.__setattr__(self,'intensity',INTENSITY.from_dsp(self.intensity))
        number(self.ramp_beats,0,(self.end_beat-self.start_beat)/2,'phrase ramp')
    @classmethod
    def from_dict(cls,data):
        record(data,('id','profile','startBeat','endBeat','parts'),('intensity','rampBeats'))
        return cls(data['id'],DirectionProfile(data['profile']),data['startBeat'],data['endBeat'],data['parts'],data.get('intensity',.5),data.get('rampBeats',.25))


@dataclass(frozen=True)
class InterpretationTrace:
    part: str
    phrase: str
    profile: str
    status: str
    detail: str
