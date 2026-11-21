"""Single source for guitar parameter ranges, precision, units and control kinds."""
from .component_model import NumericParameter,NumericControlKind as K
from .ranged_values import FixedRange,IntegerRange
from .equipment_parameters import LEVEL as LEVEL_RANGE
LEVEL=NumericParameter(LEVEL_RANGE,K.SLIDER)
DECAY=NumericParameter(FixedRange(.1,10,1,3,'s'),K.KNOB)
PLUCK_STRENGTH=NumericParameter(FixedRange(0,.8,2,3),K.KNOB)
PLUCK_DECAY=NumericParameter(FixedRange(.01,1,2,3,'s'),K.KNOB)
HARMONIC_DECAY=NumericParameter(FixedRange(0,10,1,3,'s'),K.KNOB)
BRIGHTNESS=NumericParameter(FixedRange(0,1,2,3),K.KNOB)
OCTAVE_UP=NumericParameter(FixedRange(0,.5,3,3),K.SLIDER)
SUB_OCTAVE=NumericParameter(FixedRange(0,.3,3,3),K.SLIDER)
FOURTH=NumericParameter(FixedRange(0,.3,3,3),K.SLIDER)
QUARTER=NumericParameter(FixedRange(0,.1,3,3),K.SLIDER)
SLIDE=NumericParameter(FixedRange(0,.2,3,3),K.KNOB)
LIFT=NumericParameter(FixedRange(0,.05,3,3),K.KNOB)
PICKUP=NumericParameter(FixedRange(0,10,1,3),K.KNOB)

PRESSURE=NumericParameter(FixedRange(0,20,1,3,'ct'),K.KNOB)
PRESSURE_SETTLE=NumericParameter(IntegerRange(5,150,3,'ms'),K.KNOB)
PRESSURE_LIFT=NumericParameter(IntegerRange(5,150,3,'ms'),K.KNOB)
