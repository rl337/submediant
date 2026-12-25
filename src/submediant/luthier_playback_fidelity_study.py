"""Freeze detailed EquipmentStudio playback for RE20, CORE10 and CORE11."""
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import os
from pathlib import Path
import platform

import numpy as np

from .bowed_equipment import CelloDefinition
from .bowed_performance import BowedNote, BowTechnique
from .component_model import RATE, SignalRef, identity, require
from .equipment_model import (Connection, Endpoint, EquipmentStudioDefinition,
                              FourStringCedarBassDefinition, MixerDefinition,
                              SixStringCedarElectricDefinition)
from .equipment_studio import EquipmentStudio, EquipmentStudioConfig
from .luthier_bridge import Soundboard
from .luthier_equipment import FamilyEquipmentConfig
from .luthier_playback_budget_study import PlaybackClock
from .luthier_strings import GuitarAssembly, GuitarBridge
from .percussion_events import CymbalStrike, DrumStrike
from .percussion_models import AcousticControls, KickDefinition, RideDefinition, RockDrumKitDefinition
from .performance_model import MusicalPart, MusicalSong, Note, PartAssignment, PerformanceBinding
from .piano_equipment import PianoDefinition
from .reference_energy_bands import ReferenceBandConfig
from .xylophone_equipment import XylophoneDefinition


PROTOCOL = dict(id='RE20-CORE10-CORE11-v1', rate_hz=RATE, repeats=2, bits=[16,20,24],
                frames=4800, max_signal=.05, max_edit=.25, limit_ns=2_000_000_000,
                rule='Require matched gestures, complete support and fresh deterministic sessions.',
                RE20='Floating bridge and device pass both error gates. Original PCM16 edit error exceeds device.',
                CORE10='Reduce state and satisfy both PCM error gates and timing on every control.',
                CORE11='Exact definition, render, device and WAV replay with changed edits.')


@dataclass(frozen=True)
class Probe:
    study: str
    device: str
    parameter: str
    values: tuple
    pitch: int
    velocity: float
    unit: str = 'definition'
    budget: int = 1
    held_out: bool = False


PROBES = (
    *(Probe('RE20','guitar','rib_height_m',(.007,.012),45,v,'coordinates',19,v!=.45)
      for v in (.45,.2,.7)),
    *(Probe('CORE10','piano','partial_damping',(.009,.014),p,.45,'partials_per_wire',18,p!=60)
      for p in (60,67)),
    *(Probe('CORE10','bars','mallet',('hardrubber','rosewood'),p,.45,'bits_per_sample',64,p!=69)
      for p in (69,76)),
    *(Probe('CORE10','kit','ride_damping_per_s',(0,4),0,v,'plate_chunk_frames',2048,v!=.45)
      for v in (.45,.7)),
    Probe('CORE11','cello','bodyGain',(.5,.7),57,.45),
    Probe('CORE11','cedar-bass','neckTone',(4,7),28,.45),
    Probe('CORE11','rock-drum-kit','pitch',(0,2),0,.45))


def quantize(signal, bits):
    return np.rint(signal*((1 << (bits-1))-1))


def digest(signal):
    return sha256(signal.astype('<f8').tobytes()).hexdigest()


def relative(estimate, target):
    scale = float(np.linalg.norm(target))
    return float(np.linalg.norm(estimate-target))/scale if scale else None


def guitar_config(value, budget, taps):
    assembly = GuitarAssembly(board=Soundboard(rib_height_m=value),
                              preview_modes=None if budget==19 else budget)

    class TappedBridge(GuitarBridge):
        def response(self, model, entries, frames):
            signal = super().response(model,entries,frames)
            taps['bridge'] = signal.copy()
            return signal

    class Config(FamilyEquipmentConfig):
        def get_guitar_assembly(self): return assembly
        def get_guitar_bridge_class(self): return TappedBridge

    return Config


class DetailedStudio:
    def build(self, probe, value, taps):
        name = ('source','Probe')
        if probe.device=='guitar':
            return SixStringCedarElectricDefinition(*name),guitar_config(value,probe.budget,taps)
        if probe.device=='piano':
            instrument = PianoDefinition(*name)
            require(instrument.profile.partials==probe.budget,'Unexpected piano profile')
            return replace(instrument,profile=replace(instrument.profile,partial_damping=value)),EquipmentStudioConfig
        if probe.device=='bars':
            return XylophoneDefinition(*name,mallet=value),EquipmentStudioConfig
        if probe.device=='kit':
            pieces = (KickDefinition('kick','Kick'),
                      RideDefinition('ride','Ride',controls=AcousticControls(damping=value)))
            return RockDrumKitDefinition(*name,piece_definitions=pieces),EquipmentStudioConfig
        if probe.device=='cello':
            return CelloDefinition(*name,body_gain=value),EquipmentStudioConfig
        if probe.device=='cedar-bass':
            return FourStringCedarBassDefinition(*name,neck_tone=value),EquipmentStudioConfig
        require(probe.device=='rock-drum-kit','Unsupported playback probe')
        kick = KickDefinition('kick','Kick',controls=AcousticControls(pitch=value))
        return RockDrumKitDefinition(*name,piece_definitions=(kick,)),EquipmentStudioConfig


def session(probe, instrument, config):
    duration = PROTOCOL['frames']
    attack = ('pulse',0,duration,probe.pitch,probe.velocity)
    notes, events = (), ()
    if isinstance(instrument,RockDrumKitDefinition):
        events = (DrumStrike('first',0,'kick',probe.velocity),)
        if len(instrument.pieces)>1:
            events += (CymbalStrike('second',1200,'ride',probe.velocity),)
    elif isinstance(instrument,CelloDefinition):
        notes = (BowedNote(*attack,'voice',bow=BowTechnique(string='string-4',pressure=.6)),)
    else:
        voice = (f'key-{probe.pitch}' if isinstance(instrument,PianoDefinition) else
                 f'bar-{probe.pitch}' if isinstance(instrument,XylophoneDefinition) else 'string-1')
        notes = (Note(*attack,voice),)
    part = MusicalPart('part',instrument.family,notes,events)
    song = MusicalSong('Timing probe',duration,(part,))
    cable = Connection(Endpoint('source','out'),Endpoint('mix','in'))
    devices = (instrument,MixerDefinition('mix','Master'))
    definition = EquipmentStudioDefinition('budget',devices,(cable,),Endpoint('mix','out'))
    binding = PerformanceBinding((PartAssignment('part','source'),))
    return EquipmentStudio(definition,config).session(song,binding)


class PlaybackFidelityMeasurement:
    def __init__(self, detailed: DetailedStudio, clock: PlaybackClock):
        self.detailed, self.clock = detailed, clock

    def capture(self, studio, probe, value, repeats):
        timings = []
        for index in range(repeats):
            taps = {}
            start = self.clock.now()
            instrument,config = studio.build(probe,value,taps)
            planned = session(probe,instrument,config)
            built = self.clock.now()
            with planned.render() as result:
                end = self.clock.now()
                require(start<built<end,'Invalid clock')
                timings.append(dict(build_ns=built-start,render_ns=end-built))
                taps['device'] = result.signals[SignalRef(('source',),'out')].copy()
                taps['master'] = result.signals[SignalRef(('mix',),'out')].copy()
                for bits in PROTOCOL['bits']:
                    taps[f'pcm{bits}'] = quantize(taps['master'],bits)
                require(np.array_equal(taps['pcm16'],result.pcm),'PCM16 mismatch')
                require(all(x.shape[-1]==result.frames and np.isfinite(x).all() and x.any()
                            for x in taps.values()),'Invalid observation')
                notes = next(d.notes for d in planned.plan.devices if d.definition.id=='source')
                evidence = dict(value=value,frames=result.frames,gesture=identity(notes),
                                definition=identity(instrument),render=result.render_id,wav=result.wav_sha256,
                                hashes={k:digest(x) for k,x in taps.items()})
                if not index:
                    first = evidence
                require(evidence==first,'Inconclusive. Playback changed across sessions')
        return evidence,timings,taps

    def measure(self, studio, probe, repeats):
        cases,times,taps = zip(*(self.capture(studio,probe,value,repeats) for value in probe.values))
        require(all(cases[0][k]==cases[1][k] for k in ('frames','gesture')),'Mismatched edit controls')
        changed = {k:int(np.count_nonzero(x!=taps[1][k])) for k,x in taps[0].items()}
        return dict(probe=dict(asdict(probe),values=list(probe.values)),cases=list(cases),
                    changed=changed),list(times),taps

    def baseline(self, repeats=PROTOCOL['repeats']):
        groups,timings,taps = zip(*(self.measure(self.detailed,p,repeats) for p in PROBES))
        report = dict(protocol=PROTOCOL,groups=list(groups),timings=list(timings),
                      timing_sha256=identity(timings),clock=type(self.clock).__qualname__,
                      studio=type(self.detailed).__qualname__,python=platform.python_version(),
                      numpy=np.__version__,system=platform.system(),machine=platform.machine(),
                      openblas_threads=os.environ.get('OPENBLAS_NUM_THREADS'),
                      measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
        return report,taps


class FidelityConfig(ReferenceBandConfig):
    def get_detailed_studio_class(self): return DetailedStudio
    def get_playback_clock_class(self): return PlaybackClock
    def get_fidelity_measurement_class(self): return PlaybackFidelityMeasurement

    def configure(self):
        super().configure()
        self.register(DetailedStudio,self.get_detailed_studio_class(),singleton=True)
        self.register(PlaybackClock,self.get_playback_clock_class(),singleton=True)
        self.register(PlaybackFidelityMeasurement,self.get_fidelity_measurement_class(),singleton=True)
