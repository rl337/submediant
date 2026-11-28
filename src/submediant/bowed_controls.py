"""Compact, parameter-specific bow controls with explicit absolute clocks."""
from dataclasses import dataclass
from enum import Enum
import numpy as np
from .component_model import require,integer,MAX_FRAMES,record
from .ranged_values import FixedRange,RangedNumber

POSITION=FixedRange(0,1,3,3)
TILT=FixedRange(-12,12,1,3,'color')
CONTACT=FixedRange(0,2,2,3)


@dataclass(frozen=True)
class ColorPoint:
    """Spectral-color knot at relative position [0, 1], with a color control level in [-12, 12]."""
    at: RangedNumber
    level: RangedNumber
    def __post_init__(self):
        object.__setattr__(self,'at',POSITION.from_dsp(self.at));object.__setattr__(self,'level',TILT.from_dsp(self.level))


@dataclass(frozen=True)
class ContactPoint:
    """Contact-drive knot at relative position [0, 1], with a drive multiplier in [0, 2]."""
    at: RangedNumber
    level: RangedNumber
    def __post_init__(self):
        object.__setattr__(self,'at',POSITION.from_dsp(self.at));object.__setattr__(self,'level',CONTACT.from_dsp(self.level))


class ControlCurve:
    point_type=None
    def __post_init__(self):
        require(isinstance(self.points,(tuple,list)) and 2<=len(self.points)<=16 and all(isinstance(p,self.point_type) for p in self.points),'Expected 2–16 parameter-specific control points')
        object.__setattr__(self,'points',tuple(self.points));positions=[p.at.as_dsp_float() for p in self.points]
        require(positions[0]==0 and positions[-1]==1 and all(a<b for a,b in zip(positions,positions[1:])),'Control curve must span 0–1 with ordered knots')
    @classmethod
    def constant(cls,value):return cls((cls.point_type(0,value),cls.point_type(1,value)))
    @classmethod
    def from_dict(cls,data):
        record(data,('points',));require(isinstance(data['points'],list),'Expected control points')
        points=[]
        for p in data['points']:
            record(p,('at','level'));points.append(cls.point_type(p['at'],p['level']))
        return cls(tuple(points))


@dataclass(frozen=True)
class SpectralColorCurve(ControlCurve):
    """Piecewise-linear color controls with 2–16 typed knots spanning relative positions 0–1."""
    points: tuple[ColorPoint,...]
    point_type=ColorPoint


@dataclass(frozen=True)
class ContactDriveCurve(ControlCurve):
    """Piecewise-linear contact-drive controls with 2–16 typed knots spanning positions 0–1."""
    points: tuple[ContactPoint,...]
    point_type=ContactPoint


@dataclass(frozen=True)
class ResolvedControlCurve:
    start: int
    stop: int
    curve: SpectralColorCurve|ContactDriveCurve
    def __post_init__(self):
        integer(self.start,0,MAX_FRAMES-1,'control start');integer(self.stop,self.start+1,MAX_FRAMES,'control stop')
        require(isinstance(self.curve,(SpectralColorCurve,ContactDriveCurve)),'Expected a typed control curve')
    def values(self,frames):
        return np.interp((frames-self.start)/(self.stop-self.start),[p.at.as_dsp_float() for p in self.curve.points],[p.level.as_dsp_float() for p in self.curve.points])
