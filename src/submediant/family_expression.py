"""Editorial intent resolved into native attack controls, never pitch guesses."""
from dataclasses import dataclass,fields
from enum import Enum
from .component_model import require,number,integer,identifier,typed_tuple,identity,RATE
from .phrase_directions import PerformanceMode,DirectionProfile
from .performance_model import Note,ResolvedPerformanceEvent
from .percussion_events import DrumStrike,CymbalStrike

class ExpressionFamily(Enum):
    PLUCKED='plucked'
    BASS='bass'
    PERCUSSION='percussion'
    CHIP='chip'
    CHIP_SUSTAINED='chip-sustained'

@dataclass(frozen=True)
class FrameDirection:
    id: str
    profile: DirectionProfile
    start: int
    stop: int
    intensity: float=.5
    ramp_frames: int=0
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.profile,DirectionProfile),'Invalid direction profile')
        integer(self.start,0,240*RATE-1,'direction start');integer(self.stop,self.start+1,240*RATE,'direction end')
        number(self.intensity,0,1,'direction intensity');integer(self.ramp_frames,0,(self.stop-self.start)//2,'direction ramp')
    def weight(self,frame):
        if not self.start<=frame<self.stop:return 0.
        edge=min(1.,(frame-self.start)/self.ramp_frames,(self.stop-frame)/self.ramp_frames) if self.ramp_frames else 1.
        return self.intensity*edge

@dataclass(frozen=True)
class AttackVoicing:
    family: ExpressionFamily
    awkward_start: float
    awkward_end: float
    awkward_pattern: tuple[float,...]
    goat_start: float
    goat_end: float
    goat_pattern: tuple[float,...]
    def __post_init__(self):
        require(isinstance(self.family,ExpressionFamily),'Invalid expression family')
        for n in ('awkward_start','awkward_end','goat_start','goat_end'):number(getattr(self,n),0,1,n)
        for n in ('awkward_pattern','goat_pattern'):
            v=getattr(self,n);require(isinstance(v,(tuple,list)) and 1<=len(v)<=16,'Invalid accent pattern')
            object.__setattr__(self,n,tuple(v))
            for x in v:number(x,0,1,'accent strength')

@dataclass(frozen=True)
class FamilyExpressionOptions:
    voicings: tuple[AttackVoicing,...]=(
        AttackVoicing(ExpressionFamily.PLUCKED,.64,.93,(1,.85,.94,.9),.89,1,(1,.95,.98,.95)),
        AttackVoicing(ExpressionFamily.BASS,.73,.95,(1,.94,.97,.92),.94,1,(1,.98,.99,.97)),
        AttackVoicing(ExpressionFamily.PERCUSSION,.7,.94,(1,.87,.95,.83),.9,1,(1,.92,.98,.94)),
        AttackVoicing(ExpressionFamily.CHIP,.58,.94,(1,.8,.94,.86),.86,1,(1,.93,.98,.95)),
        AttackVoicing(ExpressionFamily.CHIP_SUSTAINED,.72,.96,(1,.95,.98,.93),.93,1,(1,.98,.99,.97)))
    def __post_init__(self):
        typed_tuple(self,'voicings',AttackVoicing)
        require(len(self.voicings)==len(ExpressionFamily) and {v.family for v in self.voicings}==set(ExpressionFamily),'Expected one voicing per family')

class ExpressionEvaluator:
    implementation_id='submediant.instrument-relative-attacks-v1'
    def __init__(self,options: FamilyExpressionOptions):self.options=options
    def factor(self,family,frame,ordinal,spans,mode):
        require(isinstance(mode,PerformanceMode) and isinstance(family,ExpressionFamily),'Expected typed interpretation')
        integer(ordinal,0,10000,'attack ordinal')
        if mode is PerformanceMode.NON_EXPRESSIVE:return 1.
        voicing=next(v for v in self.options.voicings if v.family is family)
        def target(profile,position):
            start,end,pattern=(voicing.awkward_start,voicing.awkward_end,voicing.awkward_pattern) if profile is DirectionProfile.AWKWARD else (voicing.goat_start,voicing.goat_end,voicing.goat_pattern)
            return (start+(end-start)*position)*pattern[ordinal%len(pattern)]
        base=1. if mode is PerformanceMode.NORMAL else target(DirectionProfile.AWKWARD if mode is PerformanceMode.AWKWARD else DirectionProfile.GOAT,.5)
        active=[s for s in spans if s.start<=frame<s.stop]
        require(len(active)<=1,'Overlapping directions for one part')
        if active:
            s=active[0];w=s.weight(frame);base+=(target(s.profile,(frame-s.start)/(s.stop-s.start))-base)*w
        return base

@dataclass(frozen=True)
class PerformedAttackNote(Note,ResolvedPerformanceEvent):pass
@dataclass(frozen=True)
class PerformedDrumStrike(DrumStrike,ResolvedPerformanceEvent):pass
@dataclass(frozen=True)
class PerformedCymbalStrike(CymbalStrike,ResolvedPerformanceEvent):pass

class AttackPerformer:
    implementation_id='submediant.native-attack-performer-v1'
    def __init__(self,evaluator: ExpressionEvaluator):self.evaluator=evaluator
    @property
    def interpretation_identity(self):return (self.implementation_id,self.evaluator.implementation_id,identity(self.evaluator.options))
    def family_for(self,definition):
        from .equipment_model import BassDefinition,PluckedInstrumentDefinition,StringedInstrumentDefinition,DrumKitDefinition,PercussionKitDefinition
        from .xylophone_equipment import MalletInstrumentDefinition
        from .ukulele_equipment import UkuleleDefinition
        from .piano_equipment import PianoDefinition
        if isinstance(definition,(UkuleleDefinition,PianoDefinition)):return ExpressionFamily.PLUCKED
        if isinstance(definition,MalletInstrumentDefinition):return ExpressionFamily.PERCUSSION
        if isinstance(definition,BassDefinition):return ExpressionFamily.BASS
        if isinstance(definition,PluckedInstrumentDefinition):return ExpressionFamily.PLUCKED
        if isinstance(definition,(DrumKitDefinition,PercussionKitDefinition)):return ExpressionFamily.PERCUSSION
        return None
    def resolve_events(self,events,family,spans,mode):
        events=tuple(events)
        require(not any(isinstance(e,ResolvedPerformanceEvent) for e in events),'Performance already resolved')
        attacks=sorted((e for e in events if isinstance(e,(Note,DrumStrike))),key=lambda e:(e.start_frame if isinstance(e,Note) else e.frame,e.id))
        times=sorted({e.start_frame if isinstance(e,Note) else e.frame for e in attacks})
        ordinals={t:i for i,t in enumerate(times)};resolved=[]
        for e in events:
            if not isinstance(e,(Note,DrumStrike)):
                resolved.append(e);continue
            frame=e.start_frame if isinstance(e,Note) else e.frame
            factor=self.evaluator.factor(family,frame,ordinals[frame],spans,mode)
            cls=PerformedAttackNote if isinstance(e,Note) else PerformedCymbalStrike if isinstance(e,CymbalStrike) else PerformedDrumStrike
            values={f.name:getattr(e,f.name) for f in fields(e)};values['velocity']=e.velocity*factor
            resolved.append(cls(**values))
        return tuple(resolved)
