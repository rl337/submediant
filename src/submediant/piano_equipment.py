"""Native grand piano definition and its one-output physical renderer."""
from dataclasses import dataclass, field, replace
from importlib.resources import files
import json
from typing import ClassVar

import numpy as np

from .audio_component import ComponentState,DeviceAudio
from .component_model import ComponentDefinition, ComponentPanel, InstrumentFamily, PianoKeysDisplay, RATE, audio_out, musical_in, require, integer
from .equipment_model import EquipmentDefinition
from .instrument_playback import CandidatePlaybackOptions
from .piano_action import PedalStruckStringKeyboard
from .ranged_values import FixedRange, RangedNumber
from .skin_model import PIANO
from .struck_string_keyboard import StruckStringKeyboardProfile, validate_keyboard_notes

LEVEL = FixedRange(0,1,3,3)
LOWEST_KEY, HIGHEST_KEY = 21, 108


def load_piano_profile():
    profile = files('submediant').joinpath('data','piano','c5.json').read_text(encoding='utf-8')
    return StruckStringKeyboardProfile.parse(json.loads(profile))


@dataclass(frozen=True)
class PianoDefinition(EquipmentDefinition):
    """Playable A0–C8 grand piano with one mono output and a note-event LCD.

    Send pitched notes with voices named `key-21` through `key-108`. The
    packaged profile models a Yamaha C5. Set `lcd_rows` to 1, 2 or 3 to show
    held keys and up to two rows of upcoming strikes.
    """
    KIND: ClassVar[str] = 'piano'
    FAMILY_SKIN: ClassVar = PIANO
    level: RangedNumber = .5
    lcd_rows: int = 3
    profile: StruckStringKeyboardProfile = field(default_factory=load_piano_profile,kw_only=True)

    def __post_init__(self):
        super().__post_init__()
        object.__setattr__(self,'level',LEVEL.from_dsp(self.level))
        integer(self.lcd_rows,1,3,'piano display rows')
        require(isinstance(self.profile,StruckStringKeyboardProfile) and self.profile.action is not None
                and self.profile.action.radiation is not None
                and (self.profile.low_pitch,self.profile.high_pitch)==(LOWEST_KEY,HIGHEST_KEY),
                'Native piano needs an 88-key physical action and soundboard')

    @property
    def family(self):
        return InstrumentFamily.STRING

    @property
    def tail_frames(self):
        action = self.profile.action
        return (self.profile.release_frames+action.radiation.frames-1
                + (int(np.ceil(action.ring_seconds*RATE)) if action.sympathy else 0))

    def validate_events(self,notes):
        validate_keyboard_notes(notes,LOWEST_KEY,HIGHEST_KEY,4096)

    @property
    def component(self):
        return self.project_component(ComponentDefinition(self.id,self.label,(musical_in(),audio_out()),
            panel=ComponentPanel(self.label,(PianoKeysDisplay('keys','KEYS',rows=self.lcd_rows),)),
            generator=True))


@dataclass
class PianoRenderState(ComponentState):
    direct: np.ndarray | None
    sympathetic: np.ndarray | None

    def close(self):
        self.direct = self.sympathetic = None


class PianoAudio(PedalStruckStringKeyboard):
    """Keep experimental acoustic observations internal to the native device."""
    implementation_id = 'submediant.native-piano-audio-v1'

    def __init__(self,definition,options):
        super().__init__(definition.profile,options)
        self.level = definition.level.as_dsp_float()

    def block_state(self,notes,frames):
        return PianoRenderState(*super().block_state(notes,frames))

    def _window(self,state,first,last):
        signal = self.level*(state.direct[first:last]+state.sympathetic[first:last])
        require(np.isfinite(signal).all() and np.max(abs(signal),initial=0)<=1,
                'Piano output exceeds headroom')
        return DeviceAudio({'out':signal},{})


class PianoFactory:
    implementation_id = 'submediant.native-piano-factory-v1'

    def __init__(self,options: CandidatePlaybackOptions):
        self.options = options

    def create(self,definition):
        return PianoAudio(definition,self.options)

    def implementation_identity(self):
        from .component_model import identity
        return self.implementation_id,PianoAudio.implementation_id,PedalStruckStringKeyboard.implementation_id,identity(self.options)
