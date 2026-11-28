"""Authored relative bow-amplitude shapes and resolved stroke-clock envelopes."""
from dataclasses import dataclass
import numpy as np
from .component_model import require,record,integer,MAX_FRAMES
from .ranged_values import FixedRange,RangedNumber

FRACTION=FixedRange(0,1,3,3)


@dataclass(frozen=True)
class AmplitudePoint:
    """A bow envelope knot: relative stroke position ``at`` and gain ``level``, both in [0, 1]."""
    at: RangedNumber
    level: RangedNumber
    def __post_init__(self):
        object.__setattr__(self,'at',FRACTION.from_dsp(self.at))
        object.__setattr__(self,'level',FRACTION.from_dsp(self.level))


@dataclass(frozen=True)
class BowAmplitudeShape:
    """Immutable piecewise-linear bow-gain shape with 2–16 ordered knots spanning positions 0–1."""
    points: tuple[AmplitudePoint,...]
    def __post_init__(self):
        require(isinstance(self.points,(tuple,list)) and 2<=len(self.points)<=16 and all(isinstance(p,AmplitudePoint) for p in self.points),'Expected 2–16 typed amplitude points')
        object.__setattr__(self,'points',tuple(self.points))
        positions=[p.at.as_dsp_float() for p in self.points]
        require(positions[0]==0 and positions[-1]==1 and all(a<b for a,b in zip(positions,positions[1:])),'Amplitude shape must span 0–1 with ordered knots')
    @classmethod
    def flat(cls): return cls((AmplitudePoint(0,1),AmplitudePoint(1,1)))
    @classmethod
    def shaped(cls):
        # Authored swell/settle/taper, not a measured cello law.
        return cls(tuple(AmplitudePoint(t,v) for t,v in ((0,.65),(.2,1),(.55,.7),(.9,.45),(1,.35))))
    @classmethod
    def from_dict(cls,data):
        record(data,('points',));require(isinstance(data['points'],list),'Expected amplitude points')
        points=[]
        for p in data['points']:
            record(p,('at','level'));points.append(AmplitudePoint(p['at'],p['level']))
        return cls(tuple(points))


@dataclass(frozen=True)
class ResolvedBowAmplitude:
    """A BowAmplitudeShape bound to absolute 24 kHz ``start``/``stop`` frame coordinates."""
    start: int
    stop: int
    shape: BowAmplitudeShape
    def __post_init__(self):
        integer(self.start,0,MAX_FRAMES-1,'stroke start');integer(self.stop,self.start+1,MAX_FRAMES,'stroke end')
        require(isinstance(self.shape,BowAmplitudeShape),'Expected typed bow amplitude shape')
    def values(self,frames):
        position=(frames-self.start)/(self.stop-self.start)
        return np.interp(position,[p.at.as_dsp_float() for p in self.shape.points],[p.level.as_dsp_float() for p in self.shape.points])
