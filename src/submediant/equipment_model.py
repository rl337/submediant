"""Configured equipment inventory and a validated externally patchable rig."""
from dataclasses import dataclass, field
from abc import ABC,abstractmethod
from .parameter_bindings import ParameterBinding
from .equipment_binding_resolution import ParameterProjection
from .guitar_strings import StringVoicing,GuitarStringDefinition,voiced_strings
import json
from decimal import Decimal
import math
from enum import Enum
from pathlib import Path
from typing import ClassVar

from .component_model import (ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,SignalRef,
    InternalConnection,InternalEndpoint,PortKind,Direction,InstrumentFamily,audio_in,audio_out,musical_in,
    identifier,text,integer,number,require,record,typed_tuple,RATE,NumericDisplay,Presentation,ChildLayout,DescendantVisibility)
from .skin_model import SkinDefinition,ATOMCORE,GUITAR,BASS,AMP,MIXER,DRUM_MACHINE,resolve_skin
from . import guitar_parameters as gp
from . import equipment_parameters as ep
from .ranged_values import RangedNumber,RangedInteger
from .layout_tension import LayoutTension,validate_tensions,decode_layout_tensions


def panel(path,label,settings=(),signals=('out',)):
    return ComponentPanel(label,tuple(
        [DisplayElement(key,key.replace('_',' ').title(),DisplayKind.SETTING,
            value=value.text if isinstance(value,(NumericDisplay,RangedNumber)) else str(value),
            numeric=value if isinstance(value,NumericDisplay) else NumericDisplay(value) if isinstance(value,RangedNumber) else NumericDisplay(ep.COUNT.bind(value)) if type(value) is int else None) for key,value in settings]+
        [DisplayElement(port,port.title(),DisplayKind.WAVEFORM,signal=SignalRef(path,port)) for port in signals]))


def wire(a,ap,b,bp): return InternalConnection(InternalEndpoint(a,ap),InternalEndpoint(b,bp))


@dataclass(frozen=True)
class EquipmentDefinition:
    """Immutable identity and presentation contract shared by studio devices.

    ``id`` is the routing identifier; ``label`` is display text. ``model_version``
    must belong to the concrete class's supported versions. ``skin`` overrides
    family presentation. Parameter bindings describe declared controls; resolved
    projections are execution metadata excluded from identity.
    Subclasses provide family parameters; factories build executable components.
    Constructing a definition does not render audio.

    >>> device = EquipmentDefinition('example', 'Example')
    >>> (device.id, device.model_version, device.parameter_bindings)
    ('example', '1', ())"""
    MODEL_VERSIONS: ClassVar[tuple[str,...]]=('1',)
    id: str
    label: str
    model_version: str='1'
    skin: SkinDefinition | None=field(default=None,kw_only=True)
    power_displays: tuple[DisplayElement,...]|None=field(default=None,kw_only=True)
    parameter_bindings: tuple[ParameterBinding,...]=field(default=(),kw_only=True)
    parameter_projection: ParameterProjection|None=field(default=None,kw_only=True,repr=False,compare=False,metadata={'identity':False})
    KIND: ClassVar[str]='equipment'
    FAMILY_SKIN: ClassVar[SkinDefinition|None]=None

    def __post_init__(self):
        from .parameter_bindings import ParameterBinding
        if self.power_displays is not None:
            typed_tuple(self,'power_displays',DisplayElement)
            require(all(e.signal_refs and all(ref.path[0]==self.id for ref in e.signal_refs) for e in self.power_displays),'Parent power displays must reference its own component tree')
        typed_tuple(self,'parameter_bindings',ParameterBinding)
        require(self.parameter_projection is None or isinstance(self.parameter_projection,ParameterProjection),'Invalid parameter projection')
        identifier(self.id);text(self.label)
        require(self.skin is None or isinstance(self.skin,SkinDefinition),'Expected typed device skin')
        require(self.model_version in self.MODEL_VERSIONS,'Unsupported equipment model version')

    @property
    def parameter_node(self): return None

    def with_parameter_values(self,values): return self

    def project_component(self,component):
        from .equipment_binding_resolution import project_component
        return project_component(component,self.parameter_projection)

    def resolved_skin(self,fallback): return self.skin or self.FAMILY_SKIN or fallback

    @property
    def family(self): return None

    @property
    def tail_frames(self): return 0


class PluckedInstrumentDefinition(EquipmentDefinition,ABC):
    """Semantic role shared by recipe and physical plucked instruments."""
    @property
    def family(self):return InstrumentFamily.STRING


@dataclass(frozen=True)
class StringedInstrumentDefinition(PluckedInstrumentDefinition):
    """Abstract recipe-string instrument with explicit strings and pickups.

    Subclasses fix the string count and voicing family. ``strings`` owns tuning
    and per-string controls; volume/tone and visibility settings belong to this
    instrument. Use a concrete six-string guitar or four-string bass to render."""
    strings: tuple[GuitarStringDefinition,...]=field(kw_only=True)
    neck_volume: RangedNumber=10
    neck_tone: RangedNumber=10
    bridge_volume: RangedNumber=0
    bridge_tone: RangedNumber=10
    string_detail: DescendantVisibility=DescendantVisibility()
    show_components: bool=True
    string_leds: bool=False
    pickup_count: ClassVar[int]=2
    voicing_template: ClassVar[StringVoicing]=StringVoicing()

    @property
    @abstractmethod
    def string_count(self): ...

    def __post_init__(self):
        super().__post_init__()
        integer(self.string_count,1,12,'declared string count')
        typed_tuple(self,'strings',GuitarStringDefinition)
        require(len(self.strings)==self.string_count,'String count does not match concrete instrument')
        require(tuple(s.id for s in self.strings)==tuple(f'string-{i+1}' for i in range(self.string_count)),'String identities must be consecutive')
        for name in ('neck_volume','neck_tone','bridge_volume','bridge_tone'):
            object.__setattr__(self,name,gp.PICKUP.bind(getattr(self,name),name))
        integer(self.pickup_count,1,2,'pickup count')
        if self.pickup_count==1:
            require(self.bridge_volume.as_dsp_float()==0 and self.bridge_tone.as_dsp_float()==10,'Single-pickup model cannot configure a bridge path')
        require(type(self.show_components) is bool and type(self.string_leds) is bool,'Invalid guitar presentation flags')
        require(isinstance(self.string_detail,DescendantVisibility),'Expected typed string detail visibility')

    @property
    def parameter_node(self):
        from .equipment_binding_resolution import string_parameter_node
        return string_parameter_node(self)

    def with_parameter_values(self,values):
        from .equipment_binding_resolution import rebuild_strings
        return rebuild_strings(self,values)

    @property
    def family(self): return InstrumentFamily.STRING

    @property
    def tail_frames(self):
        filtered=any(volume.as_dsp_float()>0 and tone.as_dsp_float()!=10 for volume,tone in ((self.neck_volume,self.neck_tone),(self.bridge_volume,self.bridge_tone)))
        return max(max(s.voicing.release_frames,s.voicing.lift_frames) for s in self.strings)+(63 if filtered else 0)

    @property
    def tuning(self): return tuple(s.open_pitch for s in self.strings)

    def string_component(self,index):
        id_=f'string-{index+1}';path=(self.id,'strings',id_)
        string=self.strings[index];voicing=string.voicing
        note=string.open_pitch.as_int()
        names=('C','C#','D','D#','E','F','F#','G','G#','A','A#','B')
        label=f'String {index+1} / {names[note%12]}{note//12-1}'
        generator=ComponentDefinition('generator','String generator',(musical_in(),audio_out()),generator=True,
            panel=panel((*path,'generator'),'String generator',tuple((name,parameter.display(getattr(voicing,field))) for name,field,parameter in (
                ('pressure','pressure_depth_cents',gp.PRESSURE),('pressure_settle','pressure_settle_ms',gp.PRESSURE_SETTLE),('pressure_lift','pressure_lift_ms',gp.PRESSURE_LIFT),
                ('level','level',gp.LEVEL),('decay','decay_seconds',gp.DECAY),('pluck','pluck_strength',gp.PLUCK_STRENGTH),
                ('pluck_decay','pluck_decay_seconds',gp.PLUCK_DECAY),('harmonic_decay','harmonic_decay_seconds',gp.HARMONIC_DECAY),
                ('brightness','brightness',gp.BRIGHTNESS),('octave_up','octave_up_level',gp.OCTAVE_UP),
                ('sub_octave','sub_octave_level',gp.SUB_OCTAVE),('fourth','fourth_harmonic_level',gp.FOURTH),('quarter','quarter_frequency_level',gp.QUARTER)))))
        slide=ComponentDefinition('slide','String slide',(musical_in(),audio_in(),audio_out(),audio_out('squeak')),
            panel=panel((*path,'slide'),'String slide',(('amount',gp.SLIDE.display(voicing.slide_level)),),('out','squeak')))
        lift=ComponentDefinition('lift','Finger lift',(musical_in(),audio_in(),audio_out(),audio_out('residual')),
            panel=panel((*path,'lift'),'Finger lift',(('amount',gp.LIFT.display(voicing.lift_level)),),('out','residual')))
        return ComponentDefinition(id_,label,(musical_in(),audio_out()),(generator,slide,lift),
            (wire(None,'notes','generator','notes'),wire(None,'notes','slide','notes'),wire(None,'notes','lift','notes'),
             wire('generator','out','slide','in'),wire('slide','out','lift','in'),wire('lift','out',None,'out')),
            panel(path,label,(('open_note',self.tuning[index]),)),child_layout=ChildLayout.COLUMN,children_presentation=Presentation.COMPACT)

    @property
    def component(self):
        path=(self.id,)
        voices=tuple(self.string_component(i) for i in range(len(self.strings)))
        summer=ComponentDefinition('sum','String sum',(audio_in(),audio_out()),panel=panel((*path,'strings','sum'),'String sum'))
        bank=ComponentDefinition('strings','Six independent strings' if self.string_count==6 else f'{self.string_count} independent strings',(musical_in(),audio_out()),(*voices,summer),
            (*tuple(wire(None,'notes',v.id,'notes') for v in voices),*tuple(wire(v.id,'out','sum','in') for v in voices),wire('sum','out',None,'out')),
            panel((*path,'strings'),'String bank'),child_layout=ChildLayout.GRID,child_columns=4,children_presentation=Presentation.COMPACT,descendant_visibility=self.string_detail)
        neck=ComponentDefinition('neck','Neck pickup / tone',(audio_in(),audio_out()),panel=panel((*path,'neck'),'Neck pickup / tone'))
        bridge=ComponentDefinition('bridge','Bridge pickup / tone',(audio_in(),audio_out()),panel=panel((*path,'bridge'),'Bridge pickup / tone'))
        output=ComponentDefinition('sum','Pickup sum',(audio_in(),audio_out()),panel=panel((*path,'sum'),'Pickup sum'))
        settings=(('neck_volume',gp.PICKUP.display(self.neck_volume)),('neck_tone',gp.PICKUP.display(self.neck_tone)))
        if self.pickup_count==2: settings+=(('bridge_volume',gp.PICKUP.display(self.bridge_volume)),('bridge_tone',gp.PICKUP.display(self.bridge_tone)))
        if self.parameter_projection is not None: settings=()
        root_panel=panel(path,self.label,settings)
        if self.string_leds:
            root_panel=ComponentPanel(root_panel.title,(*root_panel.elements,*(DisplayElement(f'string_{i+1}',voices[i].label,DisplayKind.LED_STRIP,signal=SignalRef((self.id,'strings',voices[i].id),'out')) for i in range(len(self.strings)))))
        children=(bank,neck,bridge,output) if self.pickup_count==2 else (bank,neck)
        connections=(wire(None,'notes','strings','notes'),wire('strings','out','neck','in'))
        if self.pickup_count==2:
            connections+=(wire('strings','out','bridge','in'),wire('neck','out','sum','in'),wire('bridge','out','sum','in'),wire('sum','out',None,'out'))
        else: connections+=(wire('neck','out',None,'out'),)
        component=self.project_component(ComponentDefinition(self.id,self.label,(musical_in(),audio_out()),children,connections,
            root_panel,children_presentation=Presentation.COMPACT,exposed_interface_only=not self.show_components))
        if self.string_leds:
            from .panel_arrangement import with_readout_bank,RowContainer
            ids=tuple(e.id for e in component.panel.elements if e.id in {f'string_{i+1}' for i in range(len(self.strings))})
            component=with_readout_bank(component,ids,RowContainer,beside=True,
                control_groups=(('neck_volume','neck_tone'),('bridge_volume','bridge_tone')))
        return component


class ElectricGuitarDefinition(StringedInstrumentDefinition):
    """Abstract electric recipe-guitar family; choose a concrete string-count subclass."""
    FAMILY_SKIN: ClassVar[SkinDefinition]=GUITAR
    """Abstract musical role; concrete models declare count and complete strings."""


class BassDefinition(StringedInstrumentDefinition):
    """Abstract recipe-bass family with bass presentation and pickup configuration."""
    FAMILY_SKIN: ClassVar[SkinDefinition]=BASS
    pickup_count: ClassVar[int]=1


RICH_CEDAR_VOICING=StringVoicing(brightness=.25,octave_up_level=.18,sub_octave_level=.045,
    fourth_harmonic_level=.045,quarter_frequency_level=.02,pressure_depth_cents=6,lift_level=.012)
SIMPLE_BODY_VOICING=StringVoicing(brightness=.08,octave_up_level=.1,sub_octave_level=.025,
    fourth_harmonic_level=0,quarter_frequency_level=0,pressure_depth_cents=9,lift_level=.022,harmonic_decay_seconds=.4)


class CedarBassDefinition(BassDefinition):
    """Abstract recipe-bass voicing family; distinct from physical Cedar electric synthesis."""
    FAMILY_SKIN: ClassVar[SkinDefinition]=GUITAR
    """Abstract authored hollow-body cedar bass family."""
    voicing_template: ClassVar[StringVoicing]=RICH_CEDAR_VOICING


class SolidWoodBassDefinition(BassDefinition):
    """Abstract simpler, darker authored solid-wood bass family."""
    voicing_template: ClassVar[StringVoicing]=SIMPLE_BODY_VOICING


@dataclass(frozen=True)
class FourStringCedarBassDefinition(CedarBassDefinition):
    """Concrete four-string recipe bass using the Cedar bass voicing and standard tuning."""
    string_count: ClassVar[int]=4
    strings: tuple[GuitarStringDefinition,...]=field(default_factory=lambda:voiced_strings((28,33,38,43),RICH_CEDAR_VOICING),kw_only=True)
    KIND: ClassVar[str]='cedar-bass'


@dataclass(frozen=True)
class FourStringSolidWoodBassDefinition(SolidWoodBassDefinition):
    """Concrete four-string bass with the darker authored solid-wood recipe voicing."""
    string_count: ClassVar[int]=4
    strings: tuple[GuitarStringDefinition,...]=field(default_factory=lambda:voiced_strings((28,33,38,43),SIMPLE_BODY_VOICING),kw_only=True)
    neck_tone: RangedNumber=4
    KIND: ClassVar[str]='solid-wood-bass'


@dataclass(frozen=True)
class SixStringSimpleElectricDefinition(ElectricGuitarDefinition):
    """Concrete six-string recipe electric guitar with standard MIDI tuning."""
    FAMILY_SKIN: ClassVar[SkinDefinition]=BASS
    voicing_template: ClassVar[StringVoicing]=SIMPLE_BODY_VOICING
    string_count: ClassVar[int]=6
    strings: tuple[GuitarStringDefinition,...]=field(default_factory=lambda:voiced_strings((40,45,50,55,59,64),SIMPLE_BODY_VOICING),kw_only=True)
    neck_tone: RangedNumber=4
    KIND: ClassVar[str]='simple-electric-guitar'


@dataclass(frozen=True)
class SixStringCedarElectricDefinition(PluckedInstrumentDefinition):
    """Accepted physical Cedar; recipe voicing controls are intentionally absent."""
    FAMILY_SKIN: ClassVar[SkinDefinition]=GUITAR
    KIND: ClassVar[str]='cedar-electric-guitar'
    level: RangedNumber=.5
    show_components: bool=False
    string_count: ClassVar[int]=6
    @property
    def tuning(self):return (40,45,50,55,59,64)
    def __post_init__(self):
        from .ranged_values import FixedRange
        super().__post_init__()
        object.__setattr__(self,'level',FixedRange(0,1,3,3).from_dsp(self.level))
        require(type(self.show_components) is bool,'Invalid Cedar visibility')
    @property
    def tail_frames(self):return 2400+57600+127
    @property
    def parameter_node(self):
        from .parameter_bindings import ParameterNode,ParameterSlot
        return ParameterNode(self.id,(ParameterSlot('level','LEVEL',self.level),),bindings=self.parameter_bindings)
    def with_parameter_values(self,values):
        from dataclasses import replace
        from .parameter_bindings import ParameterAddress
        return replace(self,level=values[ParameterAddress((self.id,),'level')])
    def validate_events(self,notes):
        from .cedar_native import validate_notes
        validate_notes(notes)
    @property
    def component(self):
        from .cedar_native import cedar_component
        return cedar_component(self)


@dataclass(frozen=True,init=False)
class GuitarDefinition(ElectricGuitarDefinition):
    FAMILY_SKIN: ClassVar[SkinDefinition|None]=None
    """Compatibility constructor: flat inputs resolve once to owned string data."""
    string_count: ClassVar[int]=6
    KIND: ClassVar[str]='guitar'

    def __init__(self,id,label,model_version='1',*args,skin=None,strings=None,parameter_bindings=(),parameter_projection=None,power_displays=None,**settings):
        from dataclasses import fields,replace
        legacy_order=('level', 'decay_seconds', 'pluck_strength', 'pluck_decay_seconds', 'harmonic_decay_seconds', 'brightness', 'octave_up_level', 'sub_octave_level', 'fourth_harmonic_level', 'quarter_frequency_level', 'pressure_depth_cents', 'pressure_settle_ms', 'pressure_lift_ms', 'release_frames', 'slide_level', 'lift_level', 'lift_frames', 'string_detail', 'show_components', 'string_leds', 'neck_volume', 'neck_tone', 'bridge_volume', 'bridge_tone', 'tuning', 'seed')
        require(len(args)<=len(legacy_order),'Too many guitar arguments')
        for name,value in zip(legacy_order,args):
            require(name not in settings,'Duplicate guitar argument')
            settings[name]=value
        voice_names={f.name for f in fields(StringVoicing)}
        own_names={'neck_volume','neck_tone','bridge_volume','bridge_tone','string_detail','show_components','string_leds'}
        require(set(settings)<=voice_names|own_names|{'tuning'},'Unknown guitar setting')
        voice_settings={name:value for name,value in settings.items() if name in voice_names}
        tuning=settings.get('tuning')
        require('tuning' not in settings or isinstance(tuning,(tuple,list)),'Expected six open strings')
        if strings is None:
            tuning=tuple(ep.TUNING.bind(v) for v in ((40,45,50,55,59,64) if tuning is None else tuning))
            strings=voiced_strings(tuning,StringVoicing(**voice_settings))
        else:
            require(isinstance(strings,(tuple,list)) and all(isinstance(s,GuitarStringDefinition) for s in strings),'Expected typed strings')
            require(not strings or all(s.voicing==strings[0].voicing for s in strings),'Legacy flat guitar requires uniform voicing; use a concrete stringed model for per-string settings')
            if tuning is not None:
                require(len(tuning)==len(strings),'Tuning count mismatch')
                tuning=tuple(ep.TUNING.bind(v) for v in tuning)
            strings=tuple(replace(s,open_pitch=tuning[i] if tuning is not None else s.open_pitch,
                voicing=replace(s.voicing,**voice_settings) if voice_settings else s.voicing) for i,s in enumerate(strings))
        super().__init__(id,label,model_version,skin=skin,strings=strings,parameter_bindings=parameter_bindings,parameter_projection=parameter_projection,power_displays=power_displays,**{name:value for name,value in settings.items() if name in own_names})

    @property
    def level(self): return self.strings[0].voicing.level

    @property
    def decay_seconds(self): return self.strings[0].voicing.decay_seconds

    @property
    def pluck_strength(self): return self.strings[0].voicing.pluck_strength

    @property
    def pluck_decay_seconds(self): return self.strings[0].voicing.pluck_decay_seconds

    @property
    def harmonic_decay_seconds(self): return self.strings[0].voicing.harmonic_decay_seconds

    @property
    def brightness(self): return self.strings[0].voicing.brightness

    @property
    def octave_up_level(self): return self.strings[0].voicing.octave_up_level

    @property
    def sub_octave_level(self): return self.strings[0].voicing.sub_octave_level

    @property
    def fourth_harmonic_level(self): return self.strings[0].voicing.fourth_harmonic_level

    @property
    def quarter_frequency_level(self): return self.strings[0].voicing.quarter_frequency_level

    @property
    def pressure_depth_cents(self): return self.strings[0].voicing.pressure_depth_cents

    @property
    def pressure_settle_ms(self): return self.strings[0].voicing.pressure_settle_ms

    @property
    def pressure_lift_ms(self): return self.strings[0].voicing.pressure_lift_ms

    @property
    def release_frames(self): return self.strings[0].voicing.release_frames

    @property
    def slide_level(self): return self.strings[0].voicing.slide_level

    @property
    def lift_level(self): return self.strings[0].voicing.lift_level

    @property
    def lift_frames(self): return self.strings[0].voicing.lift_frames

    @property
    def seed(self): return self.strings[0].voicing.seed


class PercussionKitDefinition(EquipmentDefinition,ABC):
    @property
    def family(self): return InstrumentFamily.PERCUSSION
    @property
    @abstractmethod
    def pieces(self): ...


@dataclass(frozen=True)
class DrumVoice:
    id: str
    note: RangedInteger
    frequency: RangedNumber
    decay_frames: int
    noise: RangedNumber

    def __post_init__(self):
        identifier(self.id);object.__setattr__(self,'note',ep.MIDI.bind(self.note))
        require(isinstance(self.note,RangedNumber) and 0<=self.note.as_int()<=127,'Invalid kit MIDI note')
        object.__setattr__(self,'frequency',ep.DRUM_HZ.from_dsp(self.frequency))
        integer(self.decay_frames,1,RATE,'drum decay');object.__setattr__(self,'noise',ep.NOISE.from_dsp(self.noise))


@dataclass(frozen=True)
class DrumKitDefinition(EquipmentDefinition):
    level: RangedNumber=.1
    voices: tuple[DrumVoice,...]=field(default_factory=lambda:(DrumVoice('kick',36,60,3600,.05),DrumVoice('snare',38,180,2400,.85),DrumVoice('hat',42,6000,1200,1)))
    seed: int=338
    KIND: ClassVar[str]='drum-kit'

    def __post_init__(self):
        super().__post_init__();object.__setattr__(self,'level',ep.LEVEL.from_dsp(self.level));integer(self.seed,0,2**31-1,'kit seed')
        typed_tuple(self,'voices',DrumVoice)
        require(0<len(self.voices)<=16 and len({v.id for v in self.voices})==len(self.voices)
                and len({v.note for v in self.voices})==len(self.voices),'Duplicate or invalid kit voices')

    @property
    def family(self): return InstrumentFamily.PERCUSSION

    @property
    def tail_frames(self): return max(v.decay_frames for v in self.voices)

    @property
    def component(self):
        children=tuple(ComponentDefinition(v.id,v.id.title(),(musical_in(),audio_out()),generator=True,
            panel=panel((self.id,v.id),v.id.title(),(('midi_note',v.note),))) for v in self.voices)
        summer=ComponentDefinition('sum','Kit summing',(audio_in(),audio_out()))
        return self.project_component(ComponentDefinition(self.id,self.label,(musical_in(),audio_out()),(*children,summer),
            (*tuple(wire(None,'notes',v.id,'notes') for v in self.voices),
             *tuple(wire(v.id,'out','sum','in') for v in self.voices),wire('sum','out',None,'out')),
            panel((self.id,),self.label,(('level',self.level),))))


@dataclass(frozen=True)
class AmplifierDefinition(EquipmentDefinition):
    gain: RangedNumber=.8
    drive: RangedNumber=0
    low_cut_hz: RangedNumber=70
    high_cut_hz: RangedNumber=5200
    filter_frames: int=512
    KIND: ClassVar[str]='amp'

    def __post_init__(self):
        super().__post_init__()
        for name,spec in (('gain',ep.GAIN),('drive',ep.DRIVE),('low_cut_hz',ep.LOW_CUT),('high_cut_hz',ep.HIGH_CUT)):
            object.__setattr__(self,name,spec.from_dsp(getattr(self,name)))
        integer(self.filter_frames,64,1024,'amp filter length')

    @property
    def tail_frames(self): return self.filter_frames-1

    @property
    def component(self): return self.project_component(ComponentDefinition(self.id,self.label,(audio_in(),audio_out()),panel=panel((self.id,),self.label,(('gain',self.gain),('drive',self.drive),('low_cut_hz',self.low_cut_hz),('high_cut_hz',self.high_cut_hz)))))


@dataclass(frozen=True)
class CabinetMode:
    id: str
    frequency_hz: RangedNumber
    t60_seconds: RangedNumber
    gain: RangedNumber

    def __post_init__(self):
        identifier(self.id)
        for name,spec in (('frequency_hz',ep.MODE_HZ),('t60_seconds',ep.T60),('gain',ep.MODE_GAIN)):
            object.__setattr__(self,name,spec.from_dsp(getattr(self,name)))

    @property
    def frames(self): return math.ceil(self.t60_seconds.as_dsp_float()*RATE)


@dataclass(frozen=True)
class CabinetDefinition(EquipmentDefinition):
    taps: tuple[RangedNumber,...]=(.6,.25,.1,.05)
    modes: tuple[CabinetMode,...]=()
    description: str='Short FIR cabinet tone filter'
    KIND: ClassVar[str]='cabinet'

    def __post_init__(self):
        super().__post_init__();require(isinstance(self.taps,(list,tuple)) and 0<len(self.taps)<=64,'Invalid cabinet response')
        object.__setattr__(self,'taps',tuple(ep.COEFFICIENT.from_dsp(v) for v in self.taps))
        typed_tuple(self,'modes',CabinetMode);text(self.description)
        require(len(self.modes)<=6 and len({m.id for m in self.modes})==len(self.modes),'Duplicate or too many cabinet modes')

    @property
    def tail_frames(self): return max(len(self.taps)-1,max((m.frames-1 for m in self.modes),default=0))

    @property
    def component(self):
        path=(self.id,)
        filtered=ComponentDefinition('filter','Cabinet tone filter',(audio_in(),audio_out()),
            panel=panel((*path,'filter'),'Cabinet tone filter',(('response_taps',len(self.taps)),)))
        modes=tuple(ComponentDefinition(m.id,m.id.replace('-',' ').title(),(audio_in(),audio_out()),
            panel=panel((*path,'resonance',m.id),m.id.replace('-',' ').title(),
                (('frequency_hz',m.frequency_hz),('t60_seconds',m.t60_seconds),('resonant_gain',m.gain)))) for m in self.modes)
        summer=ComponentDefinition('sum','Resonance sum',(audio_in(),audio_out()))
        resonance=ComponentDefinition('resonance','Cabinet body resonance',(audio_in(),audio_out()),
            (*modes,summer) if modes else (),
            (*tuple(wire(None,'in',m.id,'in') for m in modes),*tuple(wire(m.id,'out','sum','in') for m in modes),wire('sum','out',None,'out')) if modes else (),
            panel((*path,'resonance'),'Cabinet body resonance'))
        output=ComponentDefinition('sum','Cabinet dry and body sum',(audio_in(),audio_out()))
        return self.project_component(ComponentDefinition(self.id,self.label,(audio_in(),audio_out()),(filtered,resonance,output),
            (wire(None,'in','filter','in'),wire(None,'in','resonance','in'),wire('filter','out','sum','in'),
             wire('resonance','out','sum','in'),wire('sum','out',None,'out')),
            panel(path,self.label,(('model',self.description),('response_taps',len(self.taps))))))


@dataclass(frozen=True)
class Reflection:
    delay_frames: int
    gain: RangedNumber

    def __post_init__(self):
        integer(self.delay_frames,1,RATE,'reflection delay');object.__setattr__(self,'gain',ep.RETURN_GAIN.from_dsp(self.gain))


@dataclass(frozen=True)
class RoomDefinition(EquipmentDefinition):
    reflections: tuple[Reflection,...]=(Reflection(1200,.2),Reflection(2700,.1),Reflection(4900,.05))
    KIND: ClassVar[str]='room'

    def __post_init__(self):
        super().__post_init__();typed_tuple(self,'reflections',Reflection)
        require(0<len(self.reflections)<=32 and len({r.delay_frames for r in self.reflections})==len(self.reflections),'Invalid room reflections')

    @property
    def tail_frames(self): return max(r.delay_frames for r in self.reflections)

    @property
    def component(self): return self.project_component(ComponentDefinition(self.id,self.label,(audio_in(),audio_out()),panel=panel((self.id,),self.label,(('reflections',len(self.reflections)),))))


@dataclass(frozen=True)
class MixerDefinition(EquipmentDefinition):
    gain: RangedNumber=.8
    KIND: ClassVar[str]='mixer'

    def __post_init__(self): super().__post_init__();object.__setattr__(self,'gain',ep.MIX_GAIN.from_dsp(self.gain))

    @property
    def component(self): return self.project_component(ComponentDefinition(self.id,self.label,(audio_in(),audio_out()),panel=panel((self.id,),self.label,(('gain',self.gain),))))


@dataclass(frozen=True)
class Endpoint:
    """A typed exposed equipment audio-port reference: device ID plus port ID."""
    device: str
    port: str

    def __post_init__(self): identifier(self.device);identifier(self.port)

    @classmethod
    def decode(cls,data):
        require(isinstance(data,list) and len(data)==2,'Expected [device, port] endpoint')
        return cls(*data)


@dataclass(frozen=True)
class Connection:
    """Directed audio connection between exposed Endpoint objects with an exact ranged gain."""
    source: Endpoint
    target: Endpoint
    gain: RangedNumber=1

    def __post_init__(self):
        require(isinstance(self.source,Endpoint) and isinstance(self.target,Endpoint),'Expected typed route endpoints')
        object.__setattr__(self,'gain',ep.ROUTE_GAIN.from_dsp(self.gain))


DEVICE_TYPES=(PluckedInstrumentDefinition,PercussionKitDefinition,DrumKitDefinition,AmplifierDefinition,CabinetDefinition,RoomDefinition,MixerDefinition)


def decode_device(data):
    from dataclasses import replace
    from .parameter_bindings import ParameterResolver,ParameterTarget,ParameterBinding,ParameterExposure
    require(isinstance(data,dict),'Expected equipment record')
    authored=data.get('parameterBindings',[])
    require(isinstance(authored,list) and len(authored)<=1024,'Invalid parameter bindings')
    device=_decode_device({k:v for k,v in data.items() if k not in ('parameterBindings','powerDisplays')})
    if 'powerDisplays' in data:
        require(isinstance(data['powerDisplays'],list) and len(data['powerDisplays'])<=128,'Invalid power display requests')
        displays=[]
        for raw in data['powerDisplays']:
            record(raw,('id','label','path','port','kind'),('rightPath','rightPort'))
            if raw['kind']=='stereo-level':
                from .component_model import StereoLevelDisplay
                require('rightPath' in raw and 'rightPort' in raw,'Stereo display needs rightPath/rightPort')
                displays.append(StereoLevelDisplay(raw['id'],raw['label'],signal=SignalRef(tuple(raw['path']),raw['port']),right_signal=SignalRef(tuple(raw['rightPath']),raw['rightPort'])))
            else:
                require('rightPath' not in raw and 'rightPort' not in raw,'Mono display cannot declare a right signal')
                displays.append(DisplayElement(raw['id'],raw['label'],DisplayKind(raw['kind']),signal=SignalRef(tuple(raw['path']),raw['port'])))
        device=replace(device,power_displays=tuple(displays))
    if not authored: return device
    node=device.parameter_node;require(node is not None,'Device does not publish parameters')
    children={c.id:ParameterResolver().resolve(c) for c in node.children}
    bindings=[]
    for raw in authored:
        record(raw,('child','parameter','value'),('exposeAs',))
        target=ParameterTarget(raw['child'],raw['parameter'])
        require(target.child in children and target.parameter in children[target.child].interfaces,'Binding must target a direct child published parameter')
        child=children[target.child];origins=child.interfaces[target.parameter];spec=child.values[origins[0]].spec
        exposure=None
        if 'exposeAs' in raw:
            record(raw['exposeAs'],('id','label'));exposure=ParameterExposure(**raw['exposeAs'])
        bindings.append(ParameterBinding(target,spec.from_dsp(raw['value']),exposure))
    return replace(device,parameter_bindings=tuple(bindings))


def _decode_device(data):
    if isinstance(data,dict) and data.get('kind')=='combination-splitter':
        from .combination_splitter import decode_combination_splitter
        return decode_combination_splitter(data)
    if isinstance(data,dict) and data.get('kind') in ('microphone','room-microphone','stereo-mixer'):
        from .recording_decode import decode_recording_device
        return decode_recording_device(data)
    record(data,('id','label','kind'),('skin','modelVersion','pressureCents','pressureSettleMs','pressureLiftMs','showComponents','stringLeds','stringDetail','neckVolume','neckTone','bridgeVolume','bridgeTone','level','pluckStrength','pluckDecaySeconds','harmonicDecaySeconds','decaySeconds','brightness','releaseFrames','slideLevel','liftLevel','liftFrames',
        'tuning','seed','octaveUpLevel','subOctaveLevel','fourthHarmonicLevel','quarterFrequencyLevel','channels','strings','gain','drive','lowCutHz','highCutHz','filterFrames','taps','modes','description','reflections','voices','pieces','bodyGain','bite','color','mallet','body','lcdRows','effect','settings','bypass'))
    skin=resolve_skin(data['skin']) if 'skin' in data else None
    kind=data['kind'];base=(data['id'],data['label'],data.get('modelVersion','1'))
    common={'id','label','kind','modelVersion','skin'}
    if kind=='pedal':
        from .pedal_model import PedalDefinition,PedalEffect
        require(set(data)<=common|{'effect','settings','bypass'},'Unknown pedal field')
        settings=data.get('settings',{})
        require(isinstance(settings,dict),'Expected pedal settings record')
        return PedalDefinition(*base,skin=skin,effect=PedalEffect(data.get('effect')),
                               settings=tuple(settings.items()),bypass=data.get('bypass',False))
    if kind=='cedar-electric-guitar':
        require(set(data)<=common|{'level','showComponents'},'Cedar now uses the physical profile; obsolete recipe/pickup controls require explicit migration')
        return SixStringCedarElectricDefinition(*base,skin=skin,level=data.get('level',.5),show_components=data.get('showComponents',False))
    if kind=='piano':
        from .piano_equipment import PianoDefinition
        require(set(data)<=common|{'level','lcdRows'},'Unknown piano setting')
        return PianoDefinition(*base,skin=skin,level=data.get('level',.5),lcd_rows=data.get('lcdRows',3))
    if kind=='ukulele':
        from .ukulele_equipment import UkuleleDefinition
        require(set(data)<=common|{'level','body','showComponents'},'Unknown ukulele setting')
        return UkuleleDefinition(*base,skin=skin,level=data.get('level',.8),body=data.get('body','warm'),show_components=data.get('showComponents',False))
    if kind=='marimba':
        from .marimba_equipment import MarimbaDefinition
        require(set(data)<=common|{'level','showComponents'},'Unknown marimba setting')
        return MarimbaDefinition(*base,skin=skin,level=data.get('level',.8),show_components=data.get('showComponents',True))
    if kind=='xylophone':
        from .xylophone_equipment import XylophoneDefinition
        require(set(data)<=common|{'level','mallet','showComponents'},'Unknown xylophone setting')
        return XylophoneDefinition(*base,skin=skin,level=data.get('level',.8),mallet=data.get('mallet','hardrubber'),
                                  show_components=data.get('showComponents',True))
    if kind=='cello':
        from .bowed_equipment import CelloDefinition
        require(set(data)<=common|{'level','bodyGain','bite','color','seed'},'Unknown cello setting')
        return CelloDefinition(*base,skin=skin,level=data.get('level',.6),body_gain=data.get('bodyGain',.5),bite=data.get('bite',.03),color=data.get('color',0),seed=data.get('seed',337))
    if kind in ('cedar-bass','solid-wood-bass','simple-electric-guitar'):
        if kind=='cedar-bass': model=FourStringCedarBassDefinition
        elif kind=='solid-wood-bass': model=FourStringSolidWoodBassDefinition
        else: model=SixStringSimpleElectricDefinition
        allowed={'strings','neckVolume','neckTone','bridgeVolume','bridgeTone','showComponents','stringLeds','stringDetail'}
        require(set(data)<=common|allowed,'Unknown stringed-instrument setting')
        names={'neckVolume':'neck_volume','neckTone':'neck_tone','bridgeVolume':'bridge_volume','bridgeTone':'bridge_tone','showComponents':'show_components','stringLeds':'string_leds'}
        settings={target:data[source] for source,target in names.items() if source in data}
        if 'strings' in data:
            require(isinstance(data['strings'],list) and len(data['strings'])==model.string_count,'Concrete string count mismatch')
            settings['strings']=tuple(GuitarStringDefinition.from_dict(s,model.voicing_template) for s in data['strings'])
        if 'stringDetail' in data:
            record(data['stringDetail'],(),('muteTinyFromDepth',))
            settings['string_detail']=DescendantVisibility(data['stringDetail'].get('muteTinyFromDepth'))
        return model(*base,skin=skin,**settings)
    if kind in ('guitar-amp','bass-amp'):
        from .session_equipment import GuitarAmplifierDefinition,BassAmplifierDefinition
        require(set(data)<=common|{'gain','drive','filterFrames'},'Concrete amp filters are fixed; unknown setting')
        model=GuitarAmplifierDefinition if kind=='guitar-amp' else BassAmplifierDefinition
        return model(*base,skin=skin,**{('filter_frames' if k=='filterFrames' else k):v for k,v in data.items() if k not in common})
    if kind=='channel-mixer':
        from .session_equipment import ChannelMixerDefinition,MixerChannel
        require(set(data)<=common|{'gain','channels'},'Unknown mixer setting')
        require(isinstance(data.get('channels'),list) and 1<=len(data['channels'])<=12,'Expected mixer channels')
        channels=[]
        for c in data['channels']:
            record(c,('id','label'),('gain','trim','inputDb','low','mid','high'))
            channels.append(MixerChannel(**{('input_db' if k=='inputDb' else k):v for k,v in c.items()}))
        return ChannelMixerDefinition(*base,skin=skin,channels=tuple(channels),gain=data.get('gain',.8))
    if kind=='rock-drum-kit':
        from .percussion_models import RockDrumKitDefinition
        require(set(data)<=common|{'level','seed','showComponents','pieces'},'Unknown rock kit setting')
        if 'modelVersion' not in data: base=(*base[:2],'2')
        settings={}
        if base[2]=='1':
            require('pieces' not in data,'Version one kit has a fixed inventory')
            from .percussion_legacy import RockDrumKitDefinition
        elif 'pieces' in data:
            from .percussion_models import decode_piece
            require(isinstance(data['pieces'],list) and 1<=len(data['pieces'])<=16,'Invalid acoustic piece inventory')
            settings['piece_definitions']=tuple(decode_piece(p) for p in data['pieces'])
        return RockDrumKitDefinition(*base,skin=skin,level=data.get('level',.4),seed=data.get('seed',338),show_components=data.get('showComponents',False),**settings)
    if kind=='pocket-drum-kit':
        from .percussion_models import PocketDrumKitDefinition
        legacy=decode_device(dict(data,kind='drum-kit'))
        return PocketDrumKitDefinition(*base,skin=skin,voices=legacy.voices,level=legacy.level,seed=legacy.seed)
    if kind=='guitar':
        allowed={'pressureCents','pressureSettleMs','pressureLiftMs','showComponents','stringLeds','stringDetail','neckVolume','neckTone','bridgeVolume','bridgeTone','level','pluckStrength','pluckDecaySeconds','harmonicDecaySeconds','decaySeconds','brightness','releaseFrames','slideLevel','liftLevel','liftFrames','tuning','seed','octaveUpLevel','subOctaveLevel','fourthHarmonicLevel','quarterFrequencyLevel'}
        require(set(data)<=common|allowed,'Unknown guitar setting')
        names={'pressureCents':'pressure_depth_cents','pressureSettleMs':'pressure_settle_ms','pressureLiftMs':'pressure_lift_ms','showComponents':'show_components','stringLeds':'string_leds','neckVolume':'neck_volume','neckTone':'neck_tone','bridgeVolume':'bridge_volume','bridgeTone':'bridge_tone','pluckStrength':'pluck_strength','pluckDecaySeconds':'pluck_decay_seconds','harmonicDecaySeconds':'harmonic_decay_seconds','decaySeconds':'decay_seconds','releaseFrames':'release_frames','slideLevel':'slide_level','liftLevel':'lift_level','liftFrames':'lift_frames','octaveUpLevel':'octave_up_level','subOctaveLevel':'sub_octave_level','fourthHarmonicLevel':'fourth_harmonic_level','quarterFrequencyLevel':'quarter_frequency_level'}
        settings={names.get(k,k):v for k,v in data.items() if k in allowed and k!='stringDetail'}
        if 'stringDetail' in data:
            record(data['stringDetail'],(),('muteTinyFromDepth',))
            settings['string_detail']=DescendantVisibility(data['stringDetail'].get('muteTinyFromDepth'))
        return GuitarDefinition(*base,skin=skin,**settings)
    if kind=='drum-kit':
        require(set(data)<=common|{'level','voices','seed'},'Unknown kit setting')
        settings={k:data[k] for k in ('level','seed') if k in data}
        if 'voices' in data:
            require(isinstance(data['voices'],list),'Expected kit voices')
            voices=[]
            for v in data['voices']:
                record(v,('id','note','frequency','decayFrames','noise'))
                voices.append(DrumVoice(v['id'],v['note'],v['frequency'],v['decayFrames'],v['noise']))
            settings['voices']=tuple(voices)
        return DrumKitDefinition(*base,skin=skin,**settings)
    if kind=='amp':
        require(set(data)<=common|{'gain','drive','lowCutHz','highCutHz','filterFrames'},'Unknown amp setting')
        names={'lowCutHz':'low_cut_hz','highCutHz':'high_cut_hz','filterFrames':'filter_frames'}
        return AmplifierDefinition(*base,skin=skin,**{names.get(k,k):v for k,v in data.items() if k not in common})
    if kind=='cabinet':
        require(set(data)<=common|{'taps','modes','description'},'Unknown cabinet setting')
        settings={k:data[k] for k in ('taps','description') if k in data}
        if 'modes' in data:
            require(isinstance(data['modes'],list) and len(data['modes'])<=6,'Expected bounded cabinet modes')
            modes=[]
            for m in data['modes']:
                record(m,('id','frequencyHz','t60Seconds','gain'))
                modes.append(CabinetMode(m['id'],m['frequencyHz'],m['t60Seconds'],m['gain']))
            settings['modes']=tuple(modes)
        return CabinetDefinition(*base,skin=skin,**settings)
    if kind=='room':
        require(set(data)<=common|{'reflections'},'Unknown room setting')
        settings={}
        if 'reflections' in data:
            require(isinstance(data['reflections'],list),'Expected room reflections')
            reflections=[]
            for r in data['reflections']:
                record(r,('delayFrames','gain'));reflections.append(Reflection(r['delayFrames'],r['gain']))
            settings['reflections']=tuple(reflections)
        return RoomDefinition(*base,skin=skin,**settings)
    if kind=='mixer':
        require(set(data)<=common|{'gain'},'Unknown mixer setting')
        return MixerDefinition(*base,skin=skin,**({'gain':data['gain']} if 'gain' in data else {}))
    raise ValueError(f'Unknown equipment kind: {kind}')


class EquipmentLayoutStyle(Enum):
    COMPOUND='compound'
    TABLETOP='tabletop'


@dataclass(frozen=True)
class EquipmentStudioDefinition:
    """Immutable equipment inventory, audio routing, and master output.

    Args:
        id: Studio identifier independent of the score title.
        devices: Unique configured instrument/effect definitions (at most 24).
        connections: Typed Connection edges between exposed audio ports.
        master: Endpoint naming the output device/port to quantize as final PCM.
        skin: Default typed presentation, independent of audio execution.
        source_path: Optional descriptor origin protected during export.
        layout_style: Compound or tabletop presentation layout.
        tabletop_width: Optional validated tabletop content width in pixels.
        layout_tensions: Optional tabletop-only root-panel adjacency/proximity
            preferences. Presentation-only; excluded from audio canonical identity.

    Endpoint and Connection live in ``submediant.equipment_model``. Construction
    rejects cycles, unknown ports, disconnected devices, and missing required
    inputs. ``load`` reads a version-1 ``submediant.equipment-studio`` descriptor;
    JSON selects supported data definitions, never arbitrary Python classes."""
    id: str
    devices: tuple[EquipmentDefinition,...]
    connections: tuple[Connection,...]
    master: Endpoint
    skin: SkinDefinition=ATOMCORE
    source_path: Path | None=field(default=None,compare=False)
    layout_style: EquipmentLayoutStyle=EquipmentLayoutStyle.COMPOUND
    tabletop_width: int|None=None
    layout_tensions: tuple[LayoutTension,...]=field(default=(),kw_only=True,metadata={"identity":False})

    def __post_init__(self):
        require(isinstance(self.layout_style,EquipmentLayoutStyle),'Expected typed equipment layout style')
        if self.tabletop_width is not None: integer(self.tabletop_width,1420,3300,'tabletop content width')
        identifier(self.id);typed_tuple(self,'devices',EquipmentDefinition);typed_tuple(self,'connections',Connection)
        typed_tuple(self,'layout_tensions',LayoutTension)
        validate_tensions(self.layout_tensions,tuple(d.id for d in self.devices))
        require(not self.layout_tensions or self.layout_style is EquipmentLayoutStyle.TABLETOP,'Layout tensions require tabletop presentation')
        require(isinstance(self.skin,SkinDefinition) and isinstance(self.master,Endpoint),'Expected typed studio presentation/master')
        require(0<len(self.devices)<=24 and len({d.id for d in self.devices})==len(self.devices),'Duplicate or invalid equipment inventory')
        from .bowed_equipment import BowedInstrumentDefinition
        from .xylophone_equipment import XylophoneDefinition
        from .marimba_equipment import MarimbaDefinition
        from .ukulele_equipment import UkuleleDefinition
        from .piano_equipment import PianoDefinition
        from .microphone_model import MicrophoneDefinition
        from .room_capture_model import RoomMicrophoneDefinition
        if any(isinstance(d,(MicrophoneDefinition,RoomMicrophoneDefinition)) for d in self.devices):
            from .recording_model import RecordingStudioDefinition
            require(isinstance(self,RecordingStudioDefinition),'Microphones require a recording studio with acoustic room membership')
        from .pedal_model import PedalDefinition
        from .combination_splitter import CombinationSplitterDefinition
        require(all(isinstance(d,(*DEVICE_TYPES,PedalDefinition,CombinationSplitterDefinition,BowedInstrumentDefinition,XylophoneDefinition,MarimbaDefinition,UkuleleDefinition,PianoDefinition,MicrophoneDefinition,RoomMicrophoneDefinition)) for d in self.devices),'Unknown equipment definition')
        require(len(self.routing)<=128 and len({(c.source,c.target) for c in self.routing})==len(self.routing),'Duplicate or too many connections')
        components={d.id:d.component for d in self.devices}
        for d in self.devices:
            if d.family is not None: components[d.id].validate_instrument()
        def endpoint(ref,direction):
            require(ref.device in components,'Unknown connection device')
            p=components[ref.device].port(ref.port)
            require(p.kind is PortKind.AUDIO and p.direction is direction,'Expected exposed audio port')
            return p
        endpoint(self.master,Direction.OUTPUT)
        incoming={}
        for c in self.routing:
            endpoint(c.source,Direction.OUTPUT);p=endpoint(c.target,Direction.INPUT)
            incoming[c.target]=incoming.get(c.target,0)+1
            require(incoming[c.target]<=1 or p.summing,'Input does not allow summing')
        for id_,component in components.items():
            for port in component.ports:
                if port.kind is PortKind.AUDIO and port.direction is Direction.INPUT and port.required:
                    require(Endpoint(id_,port.id) in incoming,'Unconnected required exposed input')
        self.topological_order()
        ancestors={self.master.device}
        while True:
            expanded=ancestors|{c.source.device for c in self.routing if c.target.device in ancestors}
            if expanded==ancestors: break
            ancestors=expanded
        require(ancestors==set(components),'Disconnected equipment cannot reach master')
        for d in self.devices:
            require(d.family is not None or any(c.target.device==d.id for c in self.routing),'Disconnected audio input')
        if self.source_path is not None: object.__setattr__(self,'source_path',Path(self.source_path).resolve())

    @property
    def routing(self):return self.connections

    @property
    def master_ports(self):return (self.master.port,)

    def topological_order(self):
        pending={d.id:{c.source.device for c in self.routing if c.target.device==d.id} for d in self.devices}
        result=[]
        while pending:
            ready=sorted(k for k,v in pending.items() if not v)
            require(ready,'External routing cycle')
            result.extend(ready)
            for key in ready: pending.pop(key)
            for deps in pending.values(): deps.difference_update(ready)
        return tuple(result)

    @classmethod
    def load(cls,path):
        """Read equipment-studio JSON with exact Decimal settings and retain its origin."""
        from dataclasses import replace
        return replace(cls.from_dict(json.loads(Path(path).read_text(),parse_float=Decimal)),source_path=Path(path))

    @classmethod
    def from_dict(cls,data):
        """Validate a version-1 equipment descriptor and construct immutable device routing."""
        if isinstance(data,dict) and type(data.get('version')) is int and data.get('version') in (2,3):
            from .recording_model import RecordingStudioDefinition
            return RecordingStudioDefinition.from_dict(data)
        record(data,('format','version','id','devices','connections','master'),('skin','layoutStyle','layoutWidth','layoutTensions','masterRight'))
        require(data['format']=='submediant.equipment-studio' and type(data['version']) is int and data['version']==1,'Unsupported equipment studio format')
        require(isinstance(data['devices'],list) and 0<len(data['devices'])<=24 and isinstance(data['connections'],list) and len(data['connections'])<=128,'Expected bounded equipment and connections')
        routes=[]
        for c in data['connections']:
            record(c,('source','target'),('gain',));routes.append(Connection(Endpoint.decode(c['source']),Endpoint.decode(c['target']),c.get('gain',1)))
        kind=DirectStereoStudioDefinition if 'masterRight' in data else cls
        stereo={'master_right':Endpoint.decode(data['masterRight'])} if 'masterRight' in data else {}
        return kind(data['id'],tuple(decode_device(d) for d in data['devices']),tuple(routes),Endpoint.decode(data['master']),resolve_skin(data.get('skin','atomcore')),layout_style=EquipmentLayoutStyle(data.get('layoutStyle','compound')),tabletop_width=data.get('layoutWidth'),layout_tensions=decode_layout_tensions(data.get('layoutTensions',[])),**stereo)


@dataclass(frozen=True)
class DirectStereoStudioDefinition(EquipmentStudioDefinition):
    """An electrical rig feeding the left and right outputs of a stereo console.

    A version-1 studio descriptor selects this model with ``masterRight``.
    The main and right endpoints are the same console's ``left`` and
    ``right`` ports. The rendered channels retain that order.
    """
    master_right: Endpoint = field(kw_only=True)

    def __post_init__(self):
        super().__post_init__()
        from .stereo_console import StereoMixerDefinition
        require(isinstance(self.master_right,Endpoint) and self.master_right==Endpoint(self.master.device,'right')
                and self.master.port=='left' and any(isinstance(d,StereoMixerDefinition) and d.id==self.master.device
                for d in self.devices),'Direct stereo requires a shared left/right console')

    @property
    def master_ports(self):
        return (self.master.port,self.master_right.port)
