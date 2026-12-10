"""Compile typed musical bindings, then observe a single equipment execution."""
from dataclasses import dataclass
from hashlib import sha256
from types import MappingProxyType
from typing import Mapping
import io
import wave

import numpy as np

from .component_model import (RATE,MAX_BASE_TAIL_FRAMES,MAX_RENDER_TAIL_FRAMES,Presentation,DisplayKind,PortKind,Direction,SignalRef,require,identity)
from .equipment_model import EquipmentDefinition,EquipmentStudioDefinition,SixStringCedarElectricDefinition,StringedInstrumentDefinition,DrumKitDefinition,PercussionKitDefinition
from .performance_model import MusicalSong,PerformanceBinding,Note
from .bowed_performance import PerformanceInterpreter,BowedNote
from .phrase_directions import InterpretationTrace
from .bowed_equipment import BowedInstrumentDefinition
from .xylophone_equipment import MalletInstrumentDefinition
from .ukulele_equipment import UkuleleDefinition
from .piano_equipment import PianoDefinition
from .room_capture_model import RoomMicrophoneDefinition
from .performance_layout import PerformanceLayout,DisplayId,PanelLayout,minimum_display_height
from .equipment_dsp import EquipmentFactories
from .combination_splitter import CombinationSplitterDefinition
from .performance_spool import SpoolingExecutor
from .parameter_bindings import ParameterResolver
from .equipment_binding_resolution import resolve_equipment

# Explicit batch-oracle API only: <=720 MB captures, plus DSP buffers.
# Normal exports instead use the globally bounded disk-backed capture cache.
MAX_OBSERVED_SAMPLES=90_000_000
from .ranged_values import RangedNumber


@dataclass(frozen=True)
class InputLink:
    source_index: int
    source_port: str
    target_port: str
    gain: RangedNumber


@dataclass(frozen=True)
class PlannedDevice:
    definition: EquipmentDefinition
    notes: tuple[Note,...]
    inputs: tuple[InputLink,...]
    output_frames: int


@dataclass(frozen=True)
class PerformancePlan:
    devices: tuple[PlannedDevice,...]
    master_index: int
    master_port: str
    output_frames: int
    display_ids: tuple[DisplayId,...]
    signals: tuple[SignalRef,...]
    layout: PanelLayout
    configuration_id: str
    effective_studio: EquipmentStudioDefinition
    interpretation_trace: tuple[InterpretationTrace,...]=()
    interpretation_identity: tuple[str,...]=()

    @property
    def master_ports(self):return self.effective_studio.master_ports


def configuration_identity(song,studio,binding):
    base=identity((song,studio,binding))
    return identity((base,song.tempo_bpm,song.phrases)) if song.phrases or song.tempo_bpm is not None else base


def compile_performance(song,studio,binding,layout_service,*,default_skin=None,video=False,parameters=None,interpreter=None):
    require(isinstance(song,MusicalSong) and isinstance(studio,EquipmentStudioDefinition) and isinstance(binding,PerformanceBinding),'Expected typed song, equipment studio and bindings')
    from dataclasses import replace
    parameters=parameters or ParameterResolver()
    configuration_id=configuration_identity(song,studio,binding)
    studio=replace(studio,devices=tuple(resolve_equipment(d,parameters) for d in studio.devices))
    parts={p.id:p for p in song.parts};devices={d.id:d for d in studio.devices}
    require({a.part for a in binding.assignments}==set(parts),'Bindings must assign every song part exactly once')
    assigned={};trace=[];interpretation_identity=()
    for a in binding.assignments:
        require(a.device in devices,'Binding references missing device')
        device=devices[a.device];part=parts[a.part]
        require(device.family is part.family,'Instrument family does not match musical part')
        needs_interpretation=isinstance(device,BowedInstrumentDefinition) or bool(song.phrases) or bool(interpreter and interpreter.options.mode.value!='normal') or any(isinstance(n,BowedNote) for n in part.notes)
        if needs_interpretation:
            require(interpreter is not None,'This score requires an injected performance interpreter')
            resolved,entries=interpreter.resolve(song,device,part);trace.extend(entries)
            interpretation_identity=interpreter.interpretation_identity
            require(all(isinstance(i,str) and i.strip() for i in interpretation_identity),'Interpretation algorithms need explicit identities')
        else: resolved=part.events or part.notes
        if isinstance(device,(UkuleleDefinition,SixStringCedarElectricDefinition)):
            require(not part.events,'Ukulele requires pitched notes and strums')
            device.validate_events(resolved)
        elif isinstance(device,(MalletInstrumentDefinition,PianoDefinition)):
            require(not part.events,'Struck instruments require pitched note events')
            device.validate_events(resolved)
        elif isinstance(device,StringedInstrumentDefinition):
            for n in part.notes:
                require(n.voice in {s.id for s in device.strings},f'Instrument provides string-1 through string-{device.string_count}')
                require(440*2**((n.pitch+max((0,*[b.semitones for b in n.bends]))-69)/12)<RATE/2,'Guitar fundamental exceeds Nyquist')
                require(n.pitch>=next(s.open_pitch.as_int() for s in device.strings if s.id==n.voice),'Note below configured open string')
        elif isinstance(device,PercussionKitDefinition):
            require(not part.notes,'This percussion kit requires strike/control events')
            device.validate_events(resolved)
        elif isinstance(device,DrumKitDefinition):
            require(not part.events,'Legacy Pocket playback requires duration-preserving note events')
            require(all(n.pitch in {v.note.as_int() for v in device.voices} and not n.bends and not n.slide_from for n in part.notes),'Unsupported drum-kit note or articulation')
        assigned[a.device]=resolved
    require({d.id for d in studio.devices if d.family is not None}==set(assigned),'Every instrument must have a part binding')
    planned=[];indices={};display_ids=[];signal_refs=[]
    frames_without_room_field=[]
    for id_ in studio.topological_order():
        d=devices[id_]
        if isinstance(d,CombinationSplitterDefinition):
            require(d.cues[-1].start_frame<song.duration_frames,'Splitter cue is beyond the performance')
        links=tuple(InputLink(indices[c.source.device],c.source.port,c.target.port,c.gain)
                                  for c in studio.routing if c.target.device==id_)
        frames=max((planned[l.source_index].output_frames for l in links),default=song.duration_frames)+d.tail_frames
        base_tail = d.early_tail_frames if isinstance(d, RoomMicrophoneDefinition) else d.tail_frames
        base_frames = max((frames_without_room_field[l.source_index] for l in links),
                          default=song.duration_frames) + base_tail
        require(base_frames <= song.duration_frames + MAX_BASE_TAIL_FRAMES
                and frames <= song.duration_frames + MAX_RENDER_TAIL_FRAMES,
                'Performance tail/allocation limit exceeded')
        frames_without_room_field.append(base_frames)
        indices[id_]=len(planned);planned.append(PlannedDevice(d,assigned.get(id_,()),links,frames))
        for path,component in d.component.walk():
            signal_refs.extend(SignalRef(path,p.id) for p in component.ports if p.kind is PortKind.AUDIO and p.direction is Direction.OUTPUT)
            if component.panel is not None:
                for element in component.panel.elements:
                    display_ids.append(DisplayId(path,element.id))
    require(len(set(signal_refs))==len(signal_refs) and len(set(display_ids))==len(display_ids),'Duplicate component identity')
    require(len(signal_refs)<=4096 and len(display_ids)<=4096,'Complete observation/metadata limit exceeded')
    require(sum(len(d.parameter_projection.resolved.values) if d.parameter_projection else 0 for d in studio.devices)<=4096,'Declared parameter limit exceeded')
    output_frames=planned[indices[studio.master.device]].output_frames
    options={} if default_skin is None or default_skin==studio.skin else {'default_skin':default_skin}
    if video: options['video']=True
    layout=layout_service.build(studio,**options)
    layout=layout.with_bindings(song,binding);layout.validate_coverage(display_ids)
    layout.validate_connections(studio,binding)
    expected_elements={DisplayId(path,e.id):(c.panel.title,e) for d in studio.devices for path,c in d.component.walk() if c.panel for e in c.panel.elements}
    for p in layout.placements:
        require((p.panel_title,p.element)==expected_elements[p.id],'Layout changed a declared display')
        device=devices[p.id.path[0]]
        painter=layout_service.skins.bind(device.resolved_skin(default_skin or studio.skin))
        require(all(ref in signal_refs for ref in p.element.signal_refs),'Unresolved declared panel signal')
        if len(p.element.signal_refs)==2:
            roots={ref.path[0] for ref in p.element.signal_refs}
            require(len({planned[indices[root]].output_frames for root in roots})==1,'Stereo observations have different extents')
        if p.text_flow:
            require(p.fragments,'Text flow needs visible display fragments')
            continue
        width,height=painter.renderer.measure(p.element,p.presentation,hardware=p.hardware)
        require(p.box.width>=width and p.box.height>=height,'Layout cannot fit a declared display')
        if p.element.signal is not None and p.presentation is Presentation.STANDARD and not p.hardware and p.element.kind not in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL):
            regions=painter.renderer.signal_regions(p);regions.validate(p.box)
            painter.renderer.validate_reading(regions.reading)
        require(all(ref in signal_refs for ref in p.element.signal_refs),'Unresolved declared panel signal')
    if video:
        for flow in layout.text_flows:
            device=devices[flow.path[0]]
            layout_service.skins.bind(device.resolved_skin(default_skin or studio.skin)).renderer.validate_flow(flow)
    return PerformancePlan(tuple(planned),indices[studio.master.device],studio.master.port,output_frames,
                           tuple(display_ids),tuple(signal_refs),layout,configuration_id,studio,tuple(trace),interpretation_identity)


class PerformancePlanner:
    def __init__(self,song: MusicalSong,studio: EquipmentStudioDefinition,binding: PerformanceBinding,layout: PerformanceLayout,parameters: ParameterResolver,interpreter: PerformanceInterpreter):
        self.plan=compile_performance(song,studio,binding,layout,parameters=parameters,interpreter=interpreter)


@dataclass(frozen=True)
class PerformanceResult:
    """In-memory equipment-render output and measured signal observations.

    ``wav`` is a complete mono or stereo, 24 kHz, signed 16-bit WAV file as bytes.
    ``pcm`` is a read-only NumPy array with dtype ``<i2`` and
    shape ``(frames,)`` for mono or ``(frames, 2)`` for a recording studio's L/R
    output. Values are signed integer samples, not floats.
    ``signals`` maps SignalRef to measured, pre-quantization float64 device
    signals, separate from final integer PCM. ``render_id`` identifies the
    effective score, equipment, implementations, interpretation, audio format,
    and NumPy version. ``wav_sha256`` hashes the whole WAV container. ``plan``
    is the effective execution plan including output tails and presentation.

    ``frames`` includes ringing/effect tails. This batch result retains all
    observations in memory and has an observation-size limit. Its ``close`` is a
    no-op, but the context-manager convention also works with the disk-backed
    result returned by EquipmentSession.export."""
    wav: bytes
    pcm: np.ndarray
    signals: Mapping[SignalRef,np.ndarray]
    render_id: str
    wav_sha256: str
    plan: PerformancePlan

    def copy_wav(self,destination):
        from pathlib import Path
        Path(destination).write_bytes(self.wav)

    def close(self): pass
    def __enter__(self): return self
    def __exit__(self,*args): self.close()

    @property
    def frames(self): return len(self.pcm)

    @property
    def layout(self): return self.plan.layout


def readonly(samples,dtype=np.float64):
    # bytes-backed arrays cannot be made writable by a consumer's setflags().
    values=np.asarray(samples,dtype=dtype)
    return np.frombuffer(values.tobytes(),dtype=dtype).reshape(values.shape)


class PerformanceRenderer:
    implementation_id='submediant.equipment-block-pcm-v3'

    def __init__(self,factories: EquipmentFactories,spooler: SpoolingExecutor,parameters: ParameterResolver): self.factories,self.spooler,self.parameters=factories,spooler,parameters

    def render(self,song,studio,binding,plan,*,expected=None,spool=False):
        require(plan.configuration_id==configuration_identity(song,studio,binding),'Compiled plan belongs to a different configuration')
        implementations=self.factories.implementation_ids(tuple(p.definition for p in plan.devices))
        if plan.interpretation_identity: implementations+=(("interpretation",plan.interpretation_identity,song.tempo_bpm,song.phrases),)
        require(isinstance(self.parameters.implementation_id,str) and self.parameters.implementation_id.strip(),'Parameter resolver needs an implementation identity')
        require(isinstance(self.implementation_id,str) and self.implementation_id.strip(),'Renderer needs an implementation identity')
        output_profile=('mono',RATE,16) if len(plan.master_ports)==1 else ('stereo-LR',RATE,16,plan.master_ports)
        render_id=identity(('submediant.equipment-performance-v1',self.implementation_id,self.parameters.implementation_id,song,studio,binding,implementations,('effective-plan',plan.devices,plan.master_index,plan.master_port,plan.output_frames,plan.signals),('numpy',np.__version__),output_profile))
        if expected is not None:
            require(expected[0]==render_id,'Expected WAV pin belongs to a different render identity')
        if spool: return self.spooler.render(plan,render_id,expected)
        require(plan.output_frames*len(plan.signals)<=MAX_OBSERVED_SAMPLES,'Batch observation sample limit exceeded; use spooled export')
        outputs=[];signals={}
        for p in plan.devices:
            device=self.factories.factory_for(p.definition).create(p.definition)
            inputs={}
            for link in p.inputs:
                values=outputs[link.source_index][link.source_port]
                destination=inputs.setdefault(link.target_port,np.zeros(p.output_frames))
                with np.errstate(over='ignore',invalid='ignore'):
                    destination[:len(values)]+=values*link.gain.as_dsp_float()
            require(all(np.isfinite(v).all() for v in inputs.values()),'Non-finite routed waveform')
            result=device.process(p.notes,MappingProxyType(inputs),p.output_frames)
            component=p.definition.component
            expected_outputs={port.id for port in component.ports if port.kind is PortKind.AUDIO and port.direction is Direction.OUTPUT}
            require(set(result.outputs)==expected_outputs,'Equipment output port contract mismatch')
            frozen={}
            for key,values in result.outputs.items():
                require(isinstance(values,np.ndarray) and values.ndim==1 and len(values)==p.output_frames and np.isfinite(values).all(),'Invalid equipment waveform')
                frozen[key]=readonly(values)
                signals[SignalRef((p.definition.id,),key)]=frozen[key]
            for ref,values in result.internal.items():
                require(ref.path[0]==p.definition.id and ref not in signals and ref in plan.signals,'Unexpected internal signal reference')
                require(isinstance(values,np.ndarray) and values.ndim==1 and len(values)==p.output_frames and np.isfinite(values).all(),'Invalid internal waveform')
                signals[ref]=readonly(values)
            outputs.append(frozen)
        require(set(signals)==set(plan.signals),'Equipment did not observe every declared signal')
        master=outputs[plan.master_index][plan.master_port] if len(plan.master_ports)==1 else np.column_stack(tuple(outputs[plan.master_index][p] for p in plan.master_ports))
        require(np.max(np.abs(master))<=1,'Equipment master exceeds signed 16-bit range')
        pcm=readonly(np.rint(master*32767),'<i2')
        buffer=io.BytesIO()
        with wave.open(buffer,'wb') as wav:
            wav.setnchannels(len(plan.master_ports));wav.setsampwidth(2);wav.setframerate(RATE);wav.writeframes(pcm.tobytes())
        payload=buffer.getvalue();digest=sha256(payload).hexdigest()
        if expected is not None: require(expected[1]==digest,'Rendered equipment WAV SHA-256 mismatch')
        return PerformanceResult(payload,pcm,MappingProxyType(signals),render_id,digest,plan)
