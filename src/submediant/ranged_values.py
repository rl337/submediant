"""Exact component parameters. Binary floats appear only at explicit DSP boundaries."""
from abc import ABC,abstractmethod
from dataclasses import dataclass
from decimal import Decimal,localcontext,ROUND_HALF_EVEN


def _require(condition,message):
    if not condition: raise ValueError(message)


def _decimal(value):
    _require(type(value) in (int,float,str,Decimal),'Expected an exact numeric input, not a boolean')
    try: result=Decimal(str(value))
    except Exception as exc: raise ValueError('Invalid fixed-point input') from exc
    _require(result.is_finite() and len(str(value))<=80,'Nonfinite or oversized numeric input')
    return result


def _ticks(value,places):
    with localcontext() as context:
        context.prec=100
        scaled=_decimal(value)*10**places
        _require(scaled==scaled.to_integral_value(),'Value has excess fixed-point precision')
        _require(abs(scaled)<=10**12,'Numeric range is too large')
        return int(scaled)


def _format(ticks,places,digits):
    sign='-' if ticks<0 else '';value=abs(ticks)
    if not places: result=str(value)
    else:
        whole,fraction=divmod(value,10**places)
        result=f'{whole}.{fraction:0{places}d}'
        if whole==0: result=result[1:]
        while sum(c.isdigit() for c in result)>digits and result.endswith('0'):
            result=result[:-1]
        result=result.rstrip('.')
    _require(sum(c.isdigit() for c in result)<=digits,'Range cannot fit the declared digit capacity')
    return sign+result


def _spec(digits,unit,base_scale):
    _require(type(digits) is int and 1<=digits<=3,'Digit capacity must be one, two or three')
    _require(isinstance(unit,str) and len(unit)<=8 and all(c.isprintable() for c in unit),'Invalid parameter unit')
    _require(type(base_scale) is int and base_scale in (1,10,100,1000,10000),'Unit conversion must be an exact power of ten')


class RangedNumber(ABC):
    """Exact bound parameter with presentation and explicit DSP conversion.

    Obtain values through ``range.bind``. ``position`` is normalized within the
    range. ``text`` is presentation; ``as_dsp_float`` is the numerical boundary."""
    @property
    @abstractmethod
    def text(self): raise NotImplementedError
    @abstractmethod
    def as_dsp_float(self): raise NotImplementedError

    @property
    def position(self):
        return (self.display_value-self.spec.minimum)/(self.spec.maximum-self.spec.minimum)

    @property
    def compact_text(self):
        result=self.text
        while sum(c.isdigit() for c in result)<2:
            result='-'+ '0'+result[1:] if result.startswith('-') else '0'+result
        _require(sum(c.isdigit() for c in result)<=3,'Compact value exceeds three digits')
        return result


@dataclass(frozen=True)
class IntegerRange:
    """Inclusive integer display range with exact base-unit conversion.

    ``digits`` is a 1–3 digit capacity, ``unit`` a short label and ``base_scale``
    an allowed power of ten. Binding rejects booleans and out-of-range values.

    >>> IntegerRange(1, 99, digits=2).bind(12).as_dsp_float()
    12.0"""
    minimum: int
    maximum: int
    digits: int=3
    unit: str=''
    base_scale: int=1
    def __post_init__(self):
        _spec(self.digits,self.unit,self.base_scale)
        _require(type(self.minimum) is int and type(self.maximum) is int and self.minimum<self.maximum,'Invalid integer range')
        for value in (self.minimum,self.maximum): _format(value,0,self.digits)
    def bind(self,value):
        if isinstance(value,RangedInteger):
            _require(value.spec==self,'Incompatible integer parameter specification');return value
        _require(type(value) is int and self.minimum<=value<=self.maximum,'Integer parameter outside its range')
        return RangedInteger._create(value,self)
    def from_dsp(self,value):
        if isinstance(value,RangedNumber): return self.bind(value)
        with localcontext() as context:
            context.prec=100
            raw=_decimal(value)/self.base_scale
            _require(raw==raw.to_integral_value(),'Integer parameter has excess precision')
            return self.bind(int(raw))


@dataclass(frozen=True,init=False)
class FixedRange:
    """Inclusive fixed-point display range stored as integer ticks.

    ``decimal_places`` and ``digits`` are 1–3. ``base_scale`` converts display
    values to DSP base units. ``bind`` rejects excess precision; ``quantized``
    explicitly uses half-even rounding for display readouts. Do not silently
    quantize physical inputs to make them pass validation.

    >>> spec = FixedRange('0', '1', 2)
    >>> spec.bind('0.25').as_dsp_float()
    0.25
    >>> spec.bind('0.251')
    Traceback (most recent call last):
        ...
    ValueError: Value has excess fixed-point precision"""
    minimum_ticks: int
    maximum_ticks: int
    decimal_places: int
    digits: int
    unit: str
    base_scale: int
    def __init__(self,minimum,maximum,decimal_places,digits=3,unit='',base_scale=1):
        _spec(digits,unit,base_scale)
        _require(type(decimal_places) is int and 1<=decimal_places<=3,'Fixed-point precision must be one, two or three places')
        lo,hi=_ticks(minimum,decimal_places),_ticks(maximum,decimal_places)
        _require(lo<hi,'Invalid fixed-point range')
        for candidate in (lo,hi,lo+1,hi-1):
            if lo<=candidate<=hi: _format(candidate,decimal_places,digits)
        for key,value in (('minimum_ticks',lo),('maximum_ticks',hi),('decimal_places',decimal_places),('digits',digits),('unit',unit),('base_scale',base_scale)):
            object.__setattr__(self,key,value)
    @property
    def minimum(self): return Decimal(self.minimum_ticks).scaleb(-self.decimal_places)
    @property
    def maximum(self): return Decimal(self.maximum_ticks).scaleb(-self.decimal_places)
    def bind(self,value):
        if isinstance(value,RangedFixedFloat):
            _require(value.spec==self,'Incompatible fixed-point parameter specification');return value
        ticks=_ticks(value,self.decimal_places)
        _require(self.minimum_ticks<=ticks<=self.maximum_ticks,'Fixed-point parameter outside its range')
        return RangedFixedFloat._create(ticks,self)
    def from_dsp(self,value):
        if isinstance(value,RangedNumber): return self.bind(value)
        with localcontext() as context:
            context.prec=100
            return self.bind(_decimal(value)/self.base_scale)
    def quantized(self,value):
        raw=_decimal(value)
        _require(self.minimum<=raw<=self.maximum,'Readout is outside its declared range')
        with localcontext() as context:
            context.prec=100
            ticks=int((raw*10**self.decimal_places).to_integral_value(rounding=ROUND_HALF_EVEN))
        return RangedFixedFloat._create(ticks,self)


@dataclass(frozen=True,init=False)
class RangedInteger(RangedNumber):
    """Immutable integer value and range; ``as_int`` applies the declared base_scale."""
    value: int
    spec: IntegerRange
    def __init__(self,value,minimum,maximum,digits=3,unit='',base_scale=1):
        bound=IntegerRange(minimum,maximum,digits,unit,base_scale).bind(value)
        object.__setattr__(self,'value',bound.value);object.__setattr__(self,'spec',bound.spec)
    @classmethod
    def _create(cls,value,spec):
        result=object.__new__(cls);object.__setattr__(result,'value',value);object.__setattr__(result,'spec',spec);return result
    @property
    def display_value(self): return self.value
    @property
    def text(self): return _format(self.value,0,self.spec.digits)
    def as_int(self): return self.value*self.spec.base_scale
    def as_dsp_float(self): return float(self.as_int())


@dataclass(frozen=True,init=False)
class RangedFixedFloat(RangedNumber):
    """Immutable fixed-point value stored as integer ticks and a FixedRange.

    Despite its name, stored identity is exact. Use ``display_value`` for Decimal
    units and ``as_dsp_float()`` at the floating-point DSP boundary."""
    ticks: int
    spec: FixedRange
    def __init__(self,value,minimum,maximum,decimal_places,digits=3,unit='',base_scale=1):
        bound=FixedRange(minimum,maximum,decimal_places,digits,unit,base_scale).bind(value)
        object.__setattr__(self,'ticks',bound.ticks);object.__setattr__(self,'spec',bound.spec)
    @classmethod
    def _create(cls,ticks,spec):
        result=object.__new__(cls);object.__setattr__(result,'ticks',ticks);object.__setattr__(result,'spec',spec);return result
    @property
    def display_value(self): return Decimal(self.ticks).scaleb(-self.spec.decimal_places)
    @property
    def text(self): return _format(self.ticks,self.spec.decimal_places,self.spec.digits)
    def as_dsp_float(self): return self.ticks*self.spec.base_scale/10**self.spec.decimal_places
