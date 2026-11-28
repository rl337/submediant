"""Typed plucked-string settings, independent of instrument body and string count."""
from abc import ABC,abstractmethod
from dataclasses import dataclass,fields,replace
from .component_model import require,integer,identifier,record,RATE
from .ranged_values import RangedNumber,RangedInteger
from . import guitar_parameters as gp
from . import equipment_parameters as ep


@dataclass(frozen=True)
class StringVoicing:
    """Exact recipe-string synthesis and handling controls.

    Decay controls use seconds, pressure settling/lift controls milliseconds,
    bend depth cents, and release/lift lengths frames at 24 kHz. Each field is
    bound to its owning range; ``seed`` selects deterministic excitation. These
    controls belong to recipe-string models, not physical Cedar's fitted body."""
    level: RangedNumber=.16
    decay_seconds: RangedNumber=2.5
    pluck_strength: RangedNumber=0
    pluck_decay_seconds: RangedNumber=.07
    harmonic_decay_seconds: RangedNumber=0
    brightness: RangedNumber=.25
    octave_up_level: RangedNumber=.18
    sub_octave_level: RangedNumber=.045
    fourth_harmonic_level: RangedNumber=.045
    quarter_frequency_level: RangedNumber=0
    pressure_depth_cents: RangedNumber=0
    pressure_settle_ms: RangedNumber=35
    pressure_lift_ms: RangedNumber=25
    release_frames: int=2400
    slide_level: RangedNumber=.035
    lift_level: RangedNumber=.012
    lift_frames: int=8400
    seed: int=337

    def __post_init__(self):
        for name,parameter in (('level',gp.LEVEL),('decay_seconds',gp.DECAY),('pluck_strength',gp.PLUCK_STRENGTH),
            ('pluck_decay_seconds',gp.PLUCK_DECAY),('harmonic_decay_seconds',gp.HARMONIC_DECAY),('brightness',gp.BRIGHTNESS),
            ('octave_up_level',gp.OCTAVE_UP),('sub_octave_level',gp.SUB_OCTAVE),('fourth_harmonic_level',gp.FOURTH),
            ('quarter_frequency_level',gp.QUARTER),('slide_level',gp.SLIDE),('lift_level',gp.LIFT),
            ('pressure_depth_cents',gp.PRESSURE),('pressure_settle_ms',gp.PRESSURE_SETTLE),('pressure_lift_ms',gp.PRESSURE_LIFT)):
            object.__setattr__(self,name,parameter.bind(getattr(self,name),name))
        integer(self.release_frames,1,RATE,'release')
        integer(self.lift_frames,1,RATE,'lift resonance')
        integer(self.seed,0,2**31-1,'string seed')

    @classmethod
    def from_dict(cls,data,template=None):
        # New string records use domain field names; legacy guitar camelCase
        # remains an adapter at the studio interchange boundary.
        record(data,(),tuple(f.name for f in fields(cls)))
        return replace(template or cls(),**data)

    def to_dict(self):
        return {f.name:getattr(self,f.name).as_dsp_float() if isinstance(getattr(self,f.name),RangedNumber) else getattr(self,f.name) for f in fields(self)}


@dataclass(frozen=True)
class GuitarStringDefinition:
    """One numbered string with open MIDI pitch and immutable StringVoicing."""
    id: str
    open_pitch: RangedInteger
    voicing: StringVoicing

    def __post_init__(self):
        identifier(self.id)
        if isinstance(self.open_pitch,RangedInteger):
            require(self.open_pitch.spec in (ep.TUNING,ep.MIDI),'Invalid string open-pitch range')
        else: object.__setattr__(self,'open_pitch',ep.MIDI.bind(self.open_pitch))
        require(isinstance(self.voicing,StringVoicing),'Expected typed string voicing')

    @classmethod
    def from_dict(cls,data,template):
        record(data,('id','openPitch'),('voicing',))
        return cls(data['id'],data['openPitch'],StringVoicing.from_dict(data.get('voicing',{}),template))

    def to_dict(self):
        return dict(id=self.id,openPitch=self.open_pitch.as_int(),voicing=self.voicing.to_dict())


def voiced_strings(tuning,voicing):
    return tuple(GuitarStringDefinition(f'string-{i+1}',pitch,voicing) for i,pitch in enumerate(tuning))


class GuitarString(ABC):
    """Fresh musical-input/waveform-output execution instance for one string."""
    @abstractmethod
    def process(self,notes,inputs,frames): ...
