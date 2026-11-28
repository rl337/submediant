"""Immutable shared gestures, string-local events and coordinated handoffs."""
from dataclasses import dataclass
from enum import Enum
from .component_model import identifier,integer,require,MAX_FRAMES,number
from .performance_model import BendPoint
from .bowed_amplitude import ResolvedBowAmplitude
from .bowed_controls import ResolvedControlCurve,SpectralColorCurve,ContactDriveCurve


@dataclass(frozen=True)
class StrokeGesture:
    """One shared bow stroke with absolute frame bounds, direction, and synchronized resolved controls."""
    id: str
    start: int
    stop: int
    direction: str
    amplitude: ResolvedBowAmplitude
    color: ResolvedControlCurve
    contact: ResolvedControlCurve
    def __post_init__(self):
        identifier(self.id);integer(self.start,0,MAX_FRAMES-1,'gesture start');integer(self.stop,self.start+1,MAX_FRAMES,'gesture stop')
        require(self.direction in ('up','down'),'Invalid gesture direction')
        require(isinstance(self.amplitude,ResolvedBowAmplitude) and isinstance(self.color,ResolvedControlCurve) and isinstance(self.contact,ResolvedControlCurve),'Invalid gesture controls')
        require(isinstance(self.color.curve,SpectralColorCurve) and isinstance(self.contact.curve,ContactDriveCurve),'Gesture control units mismatch')
        require(all((c.start,c.stop)==(self.start,self.stop) for c in (self.amplitude,self.color,self.contact)),'Gesture control clocks disagree')


@dataclass(frozen=True)
class Vibrato:
    depth_cents: float=12
    rate_hz: float=5.1
    start_fraction: float=.55
    def __post_init__(self):
        number(self.depth_cents,0,40,'vibrato depth');number(self.rate_hz,1,9,'vibrato rate');number(self.start_fraction,0,.95,'vibrato entrance')


@dataclass(frozen=True)
class StringEvent:
    """Resolved MIDI pitch and articulation on one string over absolute 24 kHz frame bounds."""
    id: str
    string: str
    start: int
    stop: int
    pitch: int
    gesture: str|None
    bends: tuple[BendPoint,...]=()
    vibrato: Vibrato|None=None
    def __post_init__(self):
        identifier(self.id);identifier(self.string);integer(self.start,0,MAX_FRAMES-1,'string event start');integer(self.stop,self.start+1,MAX_FRAMES,'string event stop');integer(self.pitch,0,127,'string pitch')
        if self.gesture is not None:identifier(self.gesture)
        require(isinstance(self.bends,(tuple,list)) and all(isinstance(p,BendPoint) for p in self.bends),'Invalid event bends')
        object.__setattr__(self,'bends',tuple(self.bends))
        require(all(p.offset_frames<self.stop-self.start for p in self.bends) and all(a.offset_frames<b.offset_frames for a,b in zip(self.bends,self.bends[1:])),'Invalid event pitch trajectory')
        require(self.vibrato is None or isinstance(self.vibrato,Vibrato),'Invalid event vibrato')


class TransitionKind(Enum):
    """Distinguish SAME_STRING pitch handoffs from CROSS_STRING bow handoffs."""
    SAME_STRING='same-string'
    CROSS_STRING='cross-string'


@dataclass(frozen=True)
class TransitionSchedule:
    """Resolved outgoing/incoming event handoff over at most 216 frames (9 ms at 24 kHz)."""
    outgoing: str
    incoming: str
    start: int
    stop: int
    kind: TransitionKind
    def __post_init__(self):
        identifier(self.outgoing);identifier(self.incoming);require(self.outgoing!=self.incoming,'Self transition')
        integer(self.start,0,MAX_FRAMES-1,'transition start');integer(self.stop,self.start+1,MAX_FRAMES+216,'transition stop')
        require(self.stop-self.start<=216 and isinstance(self.kind,TransitionKind),'Invalid transition interval/kind')
