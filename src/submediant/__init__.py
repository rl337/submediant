"""Offline audio synthesis and verified Wiggle performance playback.

Compose notes with MusicalSong, bind them to EquipmentStudio instruments, and
call ``studio.session(song, binding).render()`` for 24 kHz signed 16-bit PCM,
mono by default or L/R stereo through RecordingStudioDefinition. Replay an
imported SongData through Studio for verified WAV bytes, or use
render_recipe/render_asset for graph-level integer sample arrays. No audio-only
entry point requires Pillow or FFmpeg. See the Python integration guide at
https://rl337.org/submediant/python-api.html for executable examples and the
distinction between sample arrays, raw PCM bytes, and WAV containers.
"""
from .sequence import replay, render_asset
from .trace import RenderTrace
from .wiggle_vm import render_recipe

__all__ = ("RenderTrace", "render_asset", "render_recipe", "replay", "SongData", "Studio", "StudioConfig", "StudioDefinition", "StudioSession", "SkinDefinition", "MaterialStyle", "SkinStyle", "ExcerptPalette", "FullSongPalette", "MusicalSong", "MusicalPart", "Note", "BendPoint", "PerformanceBinding", "PartAssignment", "EquipmentStudioDefinition", "EquipmentStudio", "EquipmentStudioConfig", "RangedInteger", "RangedFixedFloat", "IntegerRange", "FixedRange")

from .song_model import SongData
from .studio import Studio, StudioConfig, StudioDefinition, StudioSession

from .skin_model import SkinDefinition, MaterialStyle, SkinStyle, ExcerptPalette, FullSongPalette

from .performance_model import MusicalSong, MusicalPart, Note, BendPoint, PerformanceBinding, PartAssignment
from .equipment_model import EquipmentStudioDefinition
from .equipment_studio import EquipmentStudio, EquipmentStudioConfig

from .ranged_values import RangedInteger, RangedFixedFloat, IntegerRange, FixedRange

from .microphone_model import MicrophoneDefinition,MicrophoneArrival,MicrophonePattern
from .recording_model import RecordingStudioDefinition,AcousticEmitter
from .stereo_console import StereoMixerDefinition,StereoMixerChannel
__all__+=('MicrophoneDefinition','MicrophoneArrival','MicrophonePattern','RecordingStudioDefinition',
          'AcousticEmitter','StereoMixerDefinition','StereoMixerChannel')

from .guitar_strings import StringVoicing,GuitarStringDefinition,GuitarString
from .equipment_model import (PluckedInstrumentDefinition,StringedInstrumentDefinition,ElectricGuitarDefinition,BassDefinition,
    CedarBassDefinition,SolidWoodBassDefinition,FourStringCedarBassDefinition,
    FourStringSolidWoodBassDefinition,SixStringSimpleElectricDefinition,SixStringCedarElectricDefinition)
__all__+=('StringVoicing','GuitarStringDefinition','GuitarString','PluckedInstrumentDefinition','StringedInstrumentDefinition',
    'ElectricGuitarDefinition','BassDefinition','CedarBassDefinition','SolidWoodBassDefinition',
    'FourStringCedarBassDefinition','FourStringSolidWoodBassDefinition','SixStringSimpleElectricDefinition','SixStringCedarElectricDefinition')

from .percussion_events import DrumStrike,CymbalStrike,HatPosition,HatState,Choke,StrikeZone
from .percussion_models import RockDrumKitDefinition,PocketDrumKitDefinition,DrumDefinition,SnareDefinition,CymbalDefinition,HiHatDefinition
from .session_equipment import GuitarAmplifierDefinition,BassAmplifierDefinition,ChannelMixerDefinition,MixerChannel
from .parameter_bindings import ParameterBinding,ParameterTarget,ParameterExposure,ParameterResolver
from .performance_model import StrummedChord,StrumDirection,StringPitch
__all__+=('DrumStrike','CymbalStrike','HatPosition','HatState','Choke','StrikeZone',
    'RockDrumKitDefinition','PocketDrumKitDefinition','DrumDefinition','SnareDefinition','CymbalDefinition','HiHatDefinition',
    'GuitarAmplifierDefinition','BassAmplifierDefinition','ChannelMixerDefinition','MixerChannel',
    'ParameterBinding','ParameterTarget','ParameterExposure','ParameterResolver','StrummedChord','StrumDirection','StringPitch')

from .bowed_equipment import BowedInstrumentDefinition,CelloDefinition,BowedStringSetup
from .bowed_performance import BowedNote,BowTechnique
from .phrase_directions import PhraseDirection,DirectionProfile,BeatClock
__all__+=('BowedInstrumentDefinition','CelloDefinition','BowedStringSetup','BowedNote','BowTechnique',
    'PhraseDirection','DirectionProfile','BeatClock')

from .bowed_amplitude import AmplitudePoint,BowAmplitudeShape,ResolvedBowAmplitude
__all__+=('AmplitudePoint','BowAmplitudeShape','ResolvedBowAmplitude')

from .bowed_controls import ColorPoint,ContactPoint,SpectralColorCurve,ContactDriveCurve
from .bowed_plan import StrokeGesture,StringEvent,TransitionSchedule,TransitionKind
from .bowed_performance import BowedPerformancePlan
__all__+=('ColorPoint','ContactPoint','SpectralColorCurve','ContactDriveCurve',
    'StrokeGesture','StringEvent','TransitionSchedule','TransitionKind','BowedPerformancePlan')

from .phrase_directions import PerformanceMode,PerformanceOptions
__all__+=('PerformanceMode','PerformanceOptions')

from .xylophone_equipment import MalletInstrumentDefinition,XylophoneDefinition
__all__+=('MalletInstrumentDefinition','XylophoneDefinition')
from .marimba_equipment import MarimbaDefinition
__all__+=('MarimbaDefinition',)
from .ukulele_equipment import UkuleleDefinition
__all__+=('UkuleleDefinition',)
from .piano_equipment import PianoDefinition
__all__+=('PianoDefinition',)

from .panel_arrangement import RowContainer,ColumnContainer,DisplayItem,ChildPanelItem,ChildPanels
from .component_model import DisplayOrientation
__all__+=('RowContainer','ColumnContainer','DisplayItem','ChildPanelItem','ChildPanels','DisplayOrientation')

from .mastering_model import CompressionRatio,TonalEQ,LinkedCompressor,PeakLimiter,MasteringSettings
__all__+=('CompressionRatio','TonalEQ','LinkedCompressor','PeakLimiter','MasteringSettings')

from .component_model import StereoLevelDisplay
__all__+=('StereoLevelDisplay',)

from .layout_tension import LayoutTension,TensionKind
__all__+=('LayoutTension','TensionKind')

from .pedal_model import PedalDefinition,PedalEffect
__all__+=('PedalDefinition','PedalEffect')
