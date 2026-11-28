"""Percussion triggers and persistent controls, independent of pitched-note gates."""
from dataclasses import dataclass,field
from enum import Enum
from .component_model import identifier,integer,number,require,MAX_FRAMES

class DrumArticulation(Enum):
    NORMAL='normal'
    ACCENT='accent'
    GHOST='ghost'

class StrikeZone(Enum):
    """Cymbal impact location: BELL, BOW, or EDGE."""
    BELL='bell'
    BOW='bow'
    EDGE='edge'

class HatState(Enum):
    """Persistent hi-hat position selected by HatPosition: OPEN or CLOSED."""
    OPEN='open'
    CLOSED='closed'

@dataclass(frozen=True)
class DrumStrike:
    """Trigger a kit piece at an absolute 24 kHz frame with velocity in [0, 1]."""
    id: str
    frame: int
    piece: str
    velocity: float
    articulation: DrumArticulation=field(default=DrumArticulation.NORMAL,kw_only=True)
    def __post_init__(self):
        identifier(self.id);identifier(self.piece);integer(self.frame,0,MAX_FRAMES-1,'strike frame');number(self.velocity,0,1,'strike velocity');require(isinstance(self.articulation,DrumArticulation),'Invalid drum articulation')

@dataclass(frozen=True)
class CymbalStrike(DrumStrike):
    """A DrumStrike with an explicit bell, bow, or edge StrikeZone."""
    zone: StrikeZone=StrikeZone.BOW
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.zone,StrikeZone),'Invalid cymbal strike zone')

@dataclass(frozen=True)
class HatPosition:
    """Set a named hi-hat piece OPEN or CLOSED at an absolute 24 kHz frame."""
    id: str
    frame: int
    piece: str
    state: HatState
    def __post_init__(self):
        identifier(self.id);identifier(self.piece);integer(self.frame,0,MAX_FRAMES-1,'hat frame');require(isinstance(self.state,HatState),'Invalid hat state')

@dataclass(frozen=True)
class Choke:
    """Damp a named percussion piece at an absolute 24 kHz frame."""
    id: str
    frame: int
    piece: str
    def __post_init__(self): identifier(self.id);identifier(self.piece);integer(self.frame,0,MAX_FRAMES-1,'choke frame')

PercussionEvent=DrumStrike|CymbalStrike|HatPosition|Choke
EVENT_TYPES=(DrumStrike,CymbalStrike,HatPosition,Choke)

def event_order(event): return event.frame,0 if isinstance(event,(HatPosition,Choke)) else 1


def decode_event(data):
    from .component_model import record
    require(isinstance(data,dict) and isinstance(data.get('type'),str),'Expected percussion event')
    kind=data['type']
    if kind in ('drum','cymbal'):
        record(data,('type','id','frame','piece','velocity'),('zone','articulation') if kind=='cymbal' else ('articulation',))
        args=(data['id'],data['frame'],data['piece'],data['velocity'])
        articulation=DrumArticulation(data.get('articulation','normal'))
        return CymbalStrike(*args,StrikeZone(data.get('zone','bow')),articulation=articulation) if kind=='cymbal' else DrumStrike(*args,articulation=articulation)
    if kind=='hat':
        record(data,('type','id','frame','piece','state'))
        return HatPosition(data['id'],data['frame'],data['piece'],HatState(data['state']))
    if kind=='choke':
        record(data,('type','id','frame','piece'));return Choke(data['id'],data['frame'],data['piece'])
    raise ValueError('Unsupported percussion event type')
