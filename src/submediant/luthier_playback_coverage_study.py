"""XS01 and XK30. Freeze playback before changing a portable snapshot."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .audio_component import BlockOptions
from .cedar_native import CedarExecutionOptions, PhysicalCedarFactory
from .component_model import InstrumentFamily, RATE, require
from .equipment_binding_resolution import resolve_equipment
from .equipment_dsp import CompositeAudioComponent, DrumKitFactory, GuitarFactory
from .equipment_model import decode_device
from .guitar_candidate import CedarGuitarModel, GuitarPhysicsModel
from .instrument_candidate import CandidateConfig, CandidateFactory, InstrumentCandidate
from .parameter_bindings import ParameterResolver
from .percussion_config import PercussionConfig
from .percussion_events import CymbalStrike, HatPosition, HatState
from .percussion_factory import PercussionKitFactory
from .performance_model import MusicalPart, Note
from .performance_spool import BlockGraphExecutor
from .signal_spool import SignalStoreBuilder, SpoolOptions
from .sonic_model import SonicModel, SonicNote
from .struck_bar_response import EffectiveMode, StruckBarResponse
from .struck_string_keyboard import KeyboardMechanics, KeyboardRegister, SoundboardMode, StruckStringKeyboardProfile, piano_profile
from .ukulele_profile import UkuleleProfile

BLOCK = 1021
PROTOCOL = dict(id='XS01-XK30-v1', rate_hz=RATE, block_frames=BLOCK, minimum_delta=1e-8,
                refinement=dict(studies=['RE16','RE17'], other_frames=509, max_difference=1e-12,
                                rule='Require complete streams and PCM16 equality at both sizes.'),
                hypothesis='Pluck position, effective bar weight, board mix and hat timing '
                           'reach playback independently of legacy controls.',
                rule='Exact replay, block parity and control invariance. Require changed '
                     'samples on each target, causal hats and bar half-scale within 1e-12.')


def digest(data):
    return sha256(data).hexdigest()


def samples(values):
    return digest(values.astype('<f8').tobytes())


def bar(mass, pickup):
    """Illustrative reduction. No physical mass field exists on EffectiveMode."""
    response = StruckBarResponse((EffectiveMode(440.,pickup/mass,.06),),.0002,'Local bar control')
    return SonicModel('bar',(SonicNote(69,response),),digest(repr(response).encode()),'Synthetic')


def keyboard():
    return replace(piano_profile(), mechanics=KeyboardMechanics(
        (KeyboardRegister(21,0.,1.,1.,.12),KeyboardRegister(108,0.,2.,.5,.1)),
        .0007,.22,2.4,.065,91,(SoundboardMode(240.,.04,.8),),.2,.004,.065))


@dataclass(frozen=True)
class PlaybackProbe:
    name: str
    model: GuitarPhysicsModel | UkuleleProfile | CedarGuitarModel | SonicModel | StruckStringKeyboardProfile | dict
    pitch: int = 0
    closure: int = BLOCK
    strike_first: bool = False


def probes():
    return (PlaybackProbe('physical',GuitarPhysicsModel(),40),
            PlaybackProbe('ukulele',UkuleleProfile(),67),
            PlaybackProbe('cedar-recipe',CedarGuitarModel.seed(),40),
            PlaybackProbe('cedar-native',dict(kind='cedar-electric-guitar'),41),
            PlaybackProbe('simple',dict(kind='simple-electric-guitar'),40),
            PlaybackProbe('cedar-bass',dict(kind='cedar-bass'),28),
            PlaybackProbe('solid-bass',dict(kind='solid-wood-bass'),28),
            PlaybackProbe('bar',bar(1.,.2),69),
            PlaybackProbe('keyboard',keyboard(),60),
            PlaybackProbe('pocket',dict(kind='pocket-drum-kit')),
            PlaybackProbe('rock-v1',dict(kind='rock-drum-kit',modelVersion='1')),
            PlaybackProbe('rock-v2',dict(kind='rock-drum-kit',modelVersion='2',
                                        pieces=[dict(id='hi-hat',label='Hat',role='hi-hat')])))


def hat_events(probe):
    opening = HatPosition('open',0,'hi-hat',HatState.OPEN)
    first = CymbalStrike('first',0,'hi-hat',.3)
    close = HatPosition('close',probe.closure,'hi-hat',HatState.CLOSED)
    second = CymbalStrike('second',BLOCK,'hi-hat',.3)
    pair = (second,close) if probe.strike_first else (close,second)
    return MusicalPart('kit',InstrumentFamily.PERCUSSION,(),(opening,first,*pair)).events


class PlaybackCoverageMeasurement:
    def __init__(self, candidates: CandidateFactory, strings: GuitarFactory, cedar: PhysicalCedarFactory,
                 pocket: DrumKitFactory, rock: PercussionKitFactory, resolver: ParameterResolver,
                 options: SpoolOptions):
        self.candidates, self.strings, self.cedar = candidates, strings, cedar
        self.pocket, self.rock, self.resolver, self.options = pocket, rock, resolver, options

    def equipment(self, probe):
        raw = json.dumps(dict(id='probe',label='Probe',**probe.model),sort_keys=True)
        definition = resolve_equipment(decode_device(json.loads(raw)),self.resolver)
        if probe.pitch:
            factory = self.cedar if probe.name=='cedar-native' else self.strings
            events = (Note('n',0,480,probe.pitch,.3,'string-1'),)
            frames = 480 + definition.tail_frames
        elif probe.name=='pocket':
            factory = self.pocket
            events = tuple(Note(f'n{i}',i*200,120,v.note.as_int(),.3,v.id)
                           for i,v in enumerate(definition.voices))
            frames = events[-1].end_frame + definition.tail_frames
        else:
            factory = self.rock
            events = hat_events(probe)
            definition.validate_events(events)
            hat = next(p for p in definition.pieces if p.id=='hi-hat')
            frames = BLOCK+1+hat.tail_frames
        return (lambda:factory.create(definition)), events, frames, digest(raw.encode()), [
            type(factory).__qualname__,type(definition).__module__+'.'+type(definition).__qualname__]

    def portable(self, probe):
        model = probe.model
        runtime = self.candidates.runtime_identity(model)
        candidate = InstrumentCandidate(probe.name,model,digest(repr(model).encode()),runtime,'Synthetic')
        restored = InstrumentCandidate.parse(candidate.to_json())
        require(restored==candidate,'Candidate changed on reload')
        voice, frames = 'string-1', 5000
        if isinstance(model,SonicModel):
            voice = 'bar-69'
        elif probe.name=='keyboard':
            voice = 'key-60'
            frames = 480+self.candidates.create_audio_component(restored).tail_frames(probe.pitch)
        return (lambda:self.candidates.create_audio_component(restored)), (
            Note('n',0,480,probe.pitch,.3,voice),), frames, restored.identity, list(runtime)

    def partition(self, component, events, frames, size):
        block = BlockOptions(size)
        if isinstance(component,CompositeAudioComponent):
            definition = component.component
            with SignalStoreBuilder(self.options) as writer:
                executor = BlockGraphExecutor(writer,self.options,block)
                executor.validate(component,definition,events)
                paths = executor.run(component,definition,(definition.id,),events,{},frames)
                return writer[paths['out']].read_slice(0,frames)
        return np.concatenate([part.outputs['out'] for part in component.audio_blocks(
            events,{},frames,block)])

    def capture(self, probe):
        route = self.equipment if isinstance(probe.model,dict) else self.portable
        create, events, frames, identity, runtime = route(probe)
        first = create()
        waveform = first.process(events,{},frames).outputs['out']
        require(waveform.shape==(frames,) and np.isfinite(waveform).all() and waveform.any()
                and np.max(abs(waveform))<=1, 'Invalid playback')
        partitions = []
        for size in (BLOCK,PROTOCOL['refinement']['other_frames']):
            other = create()
            require(other is not first,'Reused playback instance')
            blocks = self.partition(other,events,frames,size)
            require(blocks.shape==waveform.shape and np.isfinite(blocks).all(),'Invalid blocks')
            partitions.append(dict(size=size,digest=samples(blocks),
                                   maximum_error=float(np.max(abs(blocks-waveform))),
                                   same_pcm16=np.array_equal(np.rint(waveform*32767),
                                                             np.rint(blocks*32767))))
        return (dict(name=probe.name, identity=identity, runtime=runtime, frames=frames,
                     events=[e.id for e in events], whole=samples(waveform), partitions=partitions,
                     component=type(first).__qualname__, peak=float(np.max(abs(waveform)))),
                waveform)

    def snapshot(self):
        return [self.capture(p) for p in probes()]

    def baseline(self, captures=None):
        rows = self.snapshot() if captures is None else captures
        return dict(protocol=PROTOCOL, cases=[row for row,_ in rows],
                    measurement_sha256=digest(Path(__file__).read_bytes()))


class PlaybackCoverageStudyConfig(CandidateConfig,PercussionConfig):
    def get_coverage_measurement_class(self):
        return PlaybackCoverageMeasurement

    def get_coverage_cedar_class(self):
        return PhysicalCedarFactory

    def get_coverage_pocket_class(self):
        return DrumKitFactory

    def configure(self):
        super().configure()
        self.register_instance(SpoolOptions,SpoolOptions())
        self.register_instance(CedarExecutionOptions,CedarExecutionOptions())
        self.register(ParameterResolver,ParameterResolver,singleton=True)
        self.register(PhysicalCedarFactory,self.get_coverage_cedar_class(),singleton=True)
        self.register(DrumKitFactory,self.get_coverage_pocket_class(),singleton=True)
        self.register(PlaybackCoverageMeasurement,self.get_coverage_measurement_class(),singleton=True)
