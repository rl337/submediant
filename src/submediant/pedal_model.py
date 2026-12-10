"""Immutable settings and patch points for the mono stompbox family."""
from dataclasses import dataclass, field
from enum import Enum
from math import ceil
from types import MappingProxyType
from typing import ClassVar

from .component_model import ComponentDefinition, NumericControlKind, NumericDisplay, RATE, audio_in, audio_out, require
from .equipment_model import EquipmentDefinition, panel
from .ranged_values import FixedRange, IntegerRange, RangedNumber
from .skin_model import CHROME_PEDAL, SkinDefinition


class PedalEffect(str, Enum):
    """Effect names accepted by a pedal definition or studio descriptor."""

    OVERDRIVE = 'overdrive'
    DISTORTION = 'distortion'
    FUZZ = 'fuzz'
    COMPRESSOR = 'compressor'
    TREMOLO = 'tremolo'
    CHORUS = 'chorus'
    FLANGER = 'flanger'
    PHASER = 'phaser'
    DELAY = 'delay'
    REVERB = 'reverb'


_DRIVE = IntegerRange(1, 30, unit='×')
_LEVEL = FixedRange(0, 2, 2)
_UNIT = FixedRange(0, 1, 2)
_RATE = FixedRange(.05, 9.99, 2, unit='Hz')
_EFFECT_CONTROLS = MappingProxyType({
    PedalEffect.OVERDRIVE: (('drive', _DRIVE, 4), ('level', _LEVEL, .65)),
    PedalEffect.DISTORTION: (('drive', _DRIVE, 9), ('level', _LEVEL, .45)),
    PedalEffect.FUZZ: (('drive', _DRIVE, 18), ('level', _LEVEL, .35)),
    PedalEffect.COMPRESSOR: (
        ('threshold_db', IntegerRange(-48, 0, unit='dB'), -18),
        ('ratio', IntegerRange(1, 20, unit=':1'), 4),
        ('attack_ms', IntegerRange(1, 100, unit='ms'), 8),
        ('release_ms', IntegerRange(10, 500, unit='ms'), 90),
    ),
    PedalEffect.TREMOLO: (('rate_hz', _RATE, 4.5), ('depth', _UNIT, .65)),
    PedalEffect.CHORUS: (('rate_hz', _RATE, .8), ('depth', _UNIT, .65), ('mix', _UNIT, .35)),
    PedalEffect.FLANGER: (('rate_hz', _RATE, .4), ('depth', _UNIT, .85), ('mix', _UNIT, .5)),
    PedalEffect.PHASER: (('rate_hz', _RATE, .7), ('depth', _UNIT, .8), ('mix', _UNIT, .5)),
    PedalEffect.DELAY: (
        ('time_ms', IntegerRange(20, 450, unit='ms'), 250),
        ('feedback', FixedRange(0, .85, 2), .48),
        ('repeats', IntegerRange(1, 8), 5),
        ('mix', _UNIT, .3),
    ),
    PedalEffect.REVERB: (
        ('decay_s', FixedRange(.15, 1.8, 2, unit='s'), .85),
        ('mix', _UNIT, .25),
    ),
})

# Modulation delays use a fixed center and a maximum excursion, in samples.
MODULATED_DELAY = MappingProxyType({
    PedalEffect.CHORUS: (432, 144),
    PedalEffect.FLANGER: (72, 60),
})
PHASER_TAIL = RATE // 10


@dataclass(frozen=True)
class PedalDefinition(EquipmentDefinition):
    """A versioned mono processor with exact, effect-specific settings.

    Omitted controls use the effect defaults. Bypass carries the input
    samples straight to the output.

    >>> from submediant import PedalDefinition, PedalEffect
    >>> from submediant.skin_model import ATOMCORE
    >>> echo = PedalDefinition("echo", "Delay", effect=PedalEffect.DELAY)
    >>> echo.resolved_skin(ATOMCORE).id
    'chrome-pedal'
    >>> echo.tail_frames
    30000
    >>> from dataclasses import replace
    >>> replace(echo, bypass=True).tail_frames
    0
    """

    effect: PedalEffect = field(kw_only=True)
    settings: tuple[tuple[str, RangedNumber | int | float], ...] = field(default=(), kw_only=True)
    bypass: bool = field(default=False, kw_only=True)
    KIND: ClassVar[str] = 'pedal'
    FAMILY_SKIN: ClassVar[SkinDefinition] = CHROME_PEDAL

    def __post_init__(self):
        super().__post_init__()
        require(isinstance(self.effect, PedalEffect), 'Expected a typed pedal effect')
        require(type(self.bypass) is bool, 'Pedal bypass must be boolean')
        require(isinstance(self.settings, tuple) and all(
            isinstance(pair, tuple) and len(pair) == 2 and isinstance(pair[0], str)
            for pair in self.settings
        ), 'Expected named pedal settings')
        authored = dict(self.settings)
        controls = _EFFECT_CONTROLS[self.effect]
        require(len(authored) == len(self.settings) and set(authored) <= {name for name, _, _ in controls},
                'Unknown or duplicate pedal setting')
        object.__setattr__(self, 'settings', tuple(
            (name, spec.from_dsp(authored.get(name, default))) for name, spec, default in controls
        ))

    @property
    def tail_frames(self):
        """Maximum added response in 24 kHz sample frames."""
        if self.bypass:
            return 0
        values = {name: value.as_dsp_float() for name, value in self.settings}
        if values.get('mix') == 0:
            return 0
        if self.effect in MODULATED_DELAY:
            center, excursion = MODULATED_DELAY[self.effect]
            return center + ceil(excursion * values['depth'])
        if self.effect is PedalEffect.PHASER:
            return PHASER_TAIL
        if self.effect is PedalEffect.DELAY:
            repeats = int(values['repeats']) if values['feedback'] else 1
            return int(values['time_ms']) * (RATE // 1000) * repeats
        if self.effect is PedalEffect.REVERB:
            return round(values['decay_s'] * RATE)
        return 0

    @property
    def component(self):
        """Declare the audio ports, resolved controls, and output waveform."""
        controls = tuple((name, NumericDisplay(value, NumericControlKind.KNOB)) for name, value in self.settings)
        settings = (('effect', self.effect.value), ('bypass', 'On' if self.bypass else 'Off'), *controls)
        return self.project_component(ComponentDefinition(
            self.id, self.label, (audio_in(), audio_out()),
            panel=panel((self.id,), self.label, settings),
        ))
