"""Immutable performance definitions decoded from serialized Wiggle documents.

Wire dictionaries stop at these loaders. Collections are defensively copied;
patches carry typed graph nodes, not a mutable parameter bag. Provenance bytes
preserve imported identity and support the explicitly legacy JSON adapters.
"""
from dataclasses import dataclass
import re
from enum import Enum
import json
from types import MappingProxyType
from typing import ClassVar, Mapping

import numpy as np

from .wire_format import RATE, ENGINES, canonical_hash, integer, number, require, js_round


def readonly(values):
    return MappingProxyType(dict(values))


def snapshot(value):
    return json.dumps(value, ensure_ascii=True, separators=(',', ':')).encode('utf-8')


class Bus(str, Enum):
    MUSIC = 'music'
    DRUMS = 'drums'


@dataclass(frozen=True)
class Node:
    id: str
    inputs: Mapping[str, str]

    def __post_init__(self):
        require(isinstance(self.id,str) and isinstance(self.inputs,Mapping),'Invalid node identity or inputs')
        object.__setattr__(self, 'inputs', readonly(sorted(self.inputs.items())))
        # Programmatic construction must meet the same contract as JSON import.
        # This only calls the wire validator; it never recursively builds nodes.
        from .wiggle_vm import _normalize_node
        wire=encode_node(self)
        require(_normalize_node(wire)==wire,'Node is not canonical')


@dataclass(frozen=True)
class OscillatorNode(Node):
    op: str
    duration_ms: int
    amplitude_milli: int
    frequency_millihz: int
    phase: int


@dataclass(frozen=True)
class NoiseNode(Node):
    duration_ms: int
    amplitude_milli: int
    seed: int
    op: ClassVar[str] = 'noise'


@dataclass(frozen=True)
class ImpulseNode(Node):
    duration_ms: int
    amplitude_milli: int
    op: ClassVar[str] = 'impulse'


@dataclass(frozen=True)
class ModalMode:
    a1_q30: int
    a2_q30: int
    b1_q30: int

    def __post_init__(self):
        q = 1 << 30
        integer(self.a1_q30, -2*q, 2*q, 'modal a1Q30')
        integer(self.a2_q30, 0, q-1, 'modal a2Q30')
        integer(self.b1_q30, -2*q, 2*q, 'modal b1Q30')
        require(abs(self.a1_q30) < q+self.a2_q30, 'Modal poles must be strictly stable')


@dataclass(frozen=True)
class ModalNode(Node):
    modes: tuple[ModalMode, ...]
    tail_ms: int
    op: ClassVar[str] = 'modal'

    def __post_init__(self):
        object.__setattr__(self, 'modes', tuple(self.modes))
        require(all(isinstance(m, ModalMode) for m in self.modes), 'Expected typed modal modes')
        super().__post_init__()


@dataclass(frozen=True)
class InputNode(Node):
    name: str
    max_duration_ms: int
    op: ClassVar[str] = 'input'


@dataclass(frozen=True)
class GainNode(Node):
    gain_milli: int
    op: ClassVar[str] = 'gain'


@dataclass(frozen=True)
class MixNode(Node):
    weights: Mapping[str, int]
    op: ClassVar[str] = 'mix'

    def __post_init__(self):
        super().__post_init__()
        object.__setattr__(self, 'weights', readonly(sorted(self.weights.items())))


@dataclass(frozen=True)
class MultiplyNode(Node):
    op: ClassVar[str] = 'multiply'


@dataclass(frozen=True)
class EnvelopeNode(Node):
    attack_ms: int
    release_ms: int
    op: ClassVar[str] = 'envelope'


@dataclass(frozen=True)
class LowpassNode(Node):
    alpha_milli: int
    tail_ms: int
    op: ClassVar[str] = 'lowpass'


@dataclass(frozen=True)
class DelayNode(Node):
    delay_ms: int
    op: ClassVar[str] = 'delay'


@dataclass(frozen=True)
class TransportPoint:
    at_ms: int
    position_milli: int


@dataclass(frozen=True)
class TransportNode(Node):
    duration_ms: int
    points: tuple[TransportPoint, ...]
    op: ClassVar[str] = 'transport'

    def __post_init__(self):
        object.__setattr__(self,'points',tuple(self.points))
        require(all(isinstance(p,TransportPoint) for p in self.points),'Invalid transport points')
        super().__post_init__()


@dataclass(frozen=True)
class TuneNode(Node):
    duration_ms: int
    semitones: int
    op: ClassVar[str] = 'tune'


@dataclass(frozen=True)
class SplitNode(Node):
    op: ClassVar[str] = 'split3'


@dataclass(frozen=True)
class FilterNode(Node):
    recipe_hash: str
    op: ClassVar[str] = 'filter'


def decode_node(record):
    """Translate a node already checked by the VM's canonical wire validator."""
    id_, inputs, p, op = record['id'], record['inputs'], record['params'], record['op']
    if op in {'sine','square','triangle','sawtooth'}:
        return OscillatorNode(id_,inputs,op,p['durationMs'],p['amplitudeMilli'],p['frequencyMilliHz'],p['phase'])
    if op == 'noise': return NoiseNode(id_,inputs,p['durationMs'],p['amplitudeMilli'],p['seed'])
    if op == 'impulse': return ImpulseNode(id_,inputs,p['durationMs'],p['amplitudeMilli'])
    if op == 'modal':
        return ModalNode(id_,inputs,tuple(ModalMode(m['a1Q30'],m['a2Q30'],m['b1Q30']) for m in p['modes']),p['tailMs'])
    if op == 'input': return InputNode(id_,inputs,p['name'],p['maxDurationMs'])
    if op == 'gain': return GainNode(id_,inputs,p['gainMilli'])
    if op == 'mix': return MixNode(id_,inputs,p['weights'])
    if op == 'multiply': return MultiplyNode(id_,inputs)
    if op == 'envelope': return EnvelopeNode(id_,inputs,p['attackMs'],p['releaseMs'])
    if op == 'lowpass': return LowpassNode(id_,inputs,p['alphaMilli'],p['tailMs'])
    if op == 'delay': return DelayNode(id_,inputs,p['delayMs'])
    if op == 'transport':
        return TransportNode(id_,inputs,p['durationMs'],tuple(TransportPoint(q['atMs'],q['positionMilli']) for q in p['points']))
    if op == 'tune': return TuneNode(id_,inputs,p['durationMs'],p['semitones'])
    if op == 'split3': return SplitNode(id_,inputs)
    if op == 'filter': return FilterNode(id_,inputs,p['recipeHash'])
    raise ValueError(f'Unsupported node operation: {op}')


def encode_node(node: Node):
    """Wire adapter for public tracing and serialization; never a backing record."""
    if isinstance(node,OscillatorNode):
        params=dict(durationMs=node.duration_ms,amplitudeMilli=node.amplitude_milli,frequencyMilliHz=node.frequency_millihz,phase=node.phase)
    elif isinstance(node,NoiseNode): params=dict(durationMs=node.duration_ms,amplitudeMilli=node.amplitude_milli,seed=node.seed)
    elif isinstance(node,ImpulseNode): params=dict(durationMs=node.duration_ms,amplitudeMilli=node.amplitude_milli)
    elif isinstance(node,ModalNode):
        params=dict(modes=[dict(a1Q30=m.a1_q30,a2Q30=m.a2_q30,b1Q30=m.b1_q30) for m in node.modes],tailMs=node.tail_ms)
    elif isinstance(node,InputNode): params=dict(name=node.name,maxDurationMs=node.max_duration_ms)
    elif isinstance(node,GainNode): params=dict(gainMilli=node.gain_milli)
    elif isinstance(node,MixNode): params=dict(weights=dict(node.weights))
    elif isinstance(node,EnvelopeNode): params=dict(attackMs=node.attack_ms,releaseMs=node.release_ms)
    elif isinstance(node,LowpassNode): params=dict(alphaMilli=node.alpha_milli,tailMs=node.tail_ms)
    elif isinstance(node,DelayNode): params=dict(delayMs=node.delay_ms)
    elif isinstance(node,TransportNode): params=dict(durationMs=node.duration_ms,points=[dict(atMs=p.at_ms,positionMilli=p.position_milli) for p in node.points])
    elif isinstance(node,TuneNode): params=dict(durationMs=node.duration_ms,semitones=node.semitones)
    elif isinstance(node,FilterNode): params=dict(recipeHash=node.recipe_hash)
    elif isinstance(node,(MultiplyNode,SplitNode)): params={}
    else: raise ValueError(f'Unsupported node type: {type(node).__name__}')
    return dict(id=node.id,op=node.op,params=params,inputs=dict(node.inputs))


@dataclass(frozen=True)
class Recipe:
    engine: str
    kind: str
    nodes: tuple[Node, ...]
    output: str
    canonical_json: bytes

    def __post_init__(self):
        object.__setattr__(self,'nodes',tuple(self.nodes))
        require(all(isinstance(n,Node) for n in self.nodes),'Expected typed recipe nodes')
        require(isinstance(self.engine,str) and self.engine in ENGINES and isinstance(self.kind,str) and self.kind in ('sound','filter'),'Invalid recipe contract')
        ids={n.id for n in self.nodes}
        require(len(ids)==len(self.nodes) and self.output in ids,'Invalid recipe graph identity')
        require(all(source in ids for n in self.nodes for source in n.inputs.values()),'Unknown graph source')
        from .wiggle_vm import _graph
        require(isinstance(self.canonical_json,bytes),'Expected immutable recipe provenance')
        original=json.loads(self.canonical_json)
        normalized,_,_=_graph(original)
        require(normalized==original and normalized==self.to_wire(),
                'Typed recipe differs from its imported canonical identity')

    @classmethod
    def from_normalized(cls, record):
        return cls(record['engine'],record['kind'],tuple(decode_node(n) for n in record['nodes']),record['output'],snapshot(record))

    @classmethod
    def from_dict(cls, record, library=()):
        from .wiggle_vm import normalize_recipe
        normalized=normalize_recipe(record,library)
        require(normalized==record, 'Recipe is not in canonical form')
        return cls.from_normalized(normalized)

    def to_wire(self):
        return dict(version=1,engine=self.engine,kind=self.kind,nodes=[encode_node(n) for n in self.nodes],output=self.output)


@dataclass(frozen=True)
class Asset:
    id: str
    manifest_hash: str
    provenance: bytes

    def __post_init__(self):
        require(isinstance(self.id,str) and self.id and isinstance(self.manifest_hash,str) and
                re.fullmatch(r'[0-9a-f]{64}',self.manifest_hash) and isinstance(self.provenance,bytes),'Invalid asset identity')
        record=json.loads(self.provenance)
        require(isinstance(record,dict) and record.get('id')==self.id and record.get('manifestHash')==self.manifest_hash,
                'Asset identity differs from imported data')
        require(canonical_hash({k:v for k,v in record.items() if k!='manifestHash'})==self.manifest_hash,'Asset manifest hash mismatch')
        require(isinstance(self, _asset_variant(record)), 'Asset subtype differs from imported discriminator')

    def to_wire(self):
        return json.loads(self.provenance)


@dataclass(frozen=True)
class GraphAsset(Asset):
    recipe: Recipe

    def __post_init__(self):
        super().__post_init__()
        require(isinstance(self.recipe,Recipe) and self.recipe.kind=='sound' and
                self.recipe.to_wire()==self.to_wire().get('recipe') and
                canonical_hash(self.recipe.to_wire())==self.to_wire().get('recipeHash'),'Graph asset differs from imported recipe')


@dataclass(frozen=True)
class FilterAsset(Asset):
    recipe: Recipe
    recipe_hash: str

    def __post_init__(self):
        super().__post_init__()
        record=self.to_wire()
        require(isinstance(self.recipe,Recipe) and self.recipe.kind=='filter' and
                self.recipe.to_wire()==record.get('recipe') and self.recipe_hash==record.get('recipeHash') and
                canonical_hash(self.recipe.to_wire())==self.recipe_hash,
                'Filter asset differs from imported recipe')


@dataclass(frozen=True)
class PcmAsset(Asset):
    samples: tuple[int, ...]

    def __post_init__(self):
        super().__post_init__()
        object.__setattr__(self,'samples',tuple(self.samples))
        require(1<=len(self.samples)<=RATE*10 and all(type(x) is int and -32768<=x<=32767 for x in self.samples),'Invalid PCM samples')
        require(self.samples==tuple(self.to_wire().get('audio',{}).get('samples',())),'PCM asset differs from imported samples')


@dataclass(frozen=True)
class CompositeTrack:
    source_id: str
    source_manifest_hash: str
    offset_frames: int
    trim_start_frames: int
    trim_end_frames: int | None
    gain_milli: int

    def __post_init__(self):
        require(isinstance(self.source_id,str) and self.source_id and isinstance(self.source_manifest_hash,str)
                and re.fullmatch(r'[0-9a-f]{64}',self.source_manifest_hash),'Invalid composite source')
        integer(self.offset_frames,0,60000*24,'composite offset')
        integer(self.trim_start_frames,0,60000*24,'composite trim start')
        if self.trim_end_frames is not None: integer(self.trim_end_frames,self.trim_start_frames+1,60000*24,'composite trim end')
        integer(self.gain_milli,0,2000,'composite gain')


@dataclass(frozen=True)
class CompositeAsset(Asset):
    tracks: tuple[CompositeTrack, ...]

    def __post_init__(self):
        super().__post_init__()
        object.__setattr__(self,'tracks',tuple(self.tracks))
        require(1<=len(self.tracks)<=16 and all(isinstance(t,CompositeTrack) for t in self.tracks),'Invalid composite tracks')
        raw=self.to_wire().get('tracks',())
        require(len(raw)==len(self.tracks),'Composite asset differs from imported tracks')
        for track,record in zip(self.tracks,raw):
            require((track.source_id,track.source_manifest_hash,track.offset_frames,track.trim_start_frames,track.trim_end_frames,track.gain_milli)==
                    (record['sourceId'],record['sourceManifestHash'],24*record['offsetMs'],24*record['trimStartMs'],
                     None if record['trimEndMs'] is None else 24*record['trimEndMs'],record['gainMilli']),
                    'Composite asset differs from imported track')


def _asset_variant(record):
    """One discriminator validator for wire loading and direct model creation."""
    id_=record.get('id');version=record.get('schemaVersion');engine=record.get('rendererVersion');kind=record.get('kind')
    require(type(version) is int and version in (1,2),f'{id_}: unsupported asset version')
    if version==2:
        require(kind in ('Wiggle','Filter') and isinstance(engine,str) and engine in ENGINES,f'{id_}: unsupported asset type')
        recipe=record.get('recipe')
        require(isinstance(recipe,dict) and recipe.get('engine')==engine and
                recipe.get('kind')==('filter' if kind=='Filter' else 'sound'),f'{id_}: invalid recipe type')
        require(canonical_hash(recipe)==record.get('recipeHash'),f'{id_}: recipe hash mismatch')
        return FilterAsset if kind=='Filter' else GraphAsset
    require(engine=='wiggle-pcm-v1' and kind in ('Wiggle','Soundscape'),f'{id_}: unsupported legacy asset')
    if kind=='Wiggle':
        audio=record.get('audio')
        require(isinstance(audio,dict) and type(audio.get('sampleRate')) is int and audio['sampleRate']==RATE,'Invalid PCM source')
        samples=audio.get('samples')
        require(isinstance(samples,list) and 1<=len(samples)<=RATE*10 and
                all(type(v) is int and -32768<=v<=32767 for v in samples),'Invalid PCM samples')
        return PcmAsset
    tracks=record.get('tracks')
    require(isinstance(tracks,list) and 1<=len(tracks)<=16,'Invalid composite tracks')
    for track in tracks:
        require(isinstance(track,dict),'Invalid composite track')
        integer(track.get('offsetMs'),0,60000,'composite offset')
        integer(track.get('trimStartMs'),0,60000,'composite trim start')
        if track.get('trimEndMs') is not None: integer(track['trimEndMs'],1,60000,'composite trim end')
        integer(track.get('gainMilli'),0,2000,'composite gain')
    return CompositeAsset


@dataclass(frozen=True)
class AssetBundle:
    assets: Mapping[str, Asset]

    def __post_init__(self):
        require(isinstance(self.assets,Mapping) and all(isinstance(a,Asset) and k==a.id for k,a in self.assets.items()),'Expected typed asset bundle')
        object.__setattr__(self,'assets',readonly(self.assets))
        require(all(isinstance(a,(GraphAsset,PcmAsset,CompositeAsset,FilterAsset)) for a in self.assets.values()),'Unsupported asset variant')
        self._validate_sound_sources()

    def _validate_sound_sources(self):
        # Resolve roles, pins, lineage, trims and lengths without synthesizing.
        from .wiggle_vm import _plan, _library
        library=_library(self.library)
        graph_lengths={}
        def visit(id_,depth,active,cache,budget):
            require(depth<=8 and id_ not in active,'Asset depth limit or cyclic lineage')
            require(id_ in self.assets,'Unknown composite source')
            if id_ in cache:
                frames,height=cache[id_]
                require(depth+height-1<=8,'Asset depth exceeds eight')
                return frames,height
            patch=self.assets[id_];active.add(id_);height=1
            if isinstance(patch,FilterAsset):
                raise ValueError('A reusable filter cannot be a sound source')
            if isinstance(patch,GraphAsset):
                if id_ not in graph_lengths: graph_lengths[id_]=_plan(patch.recipe,library,{},[0,0]).frames
                frames=graph_lengths[id_]
            elif isinstance(patch,PcmAsset): frames=len(patch.samples)
            else:
                budget[0]+=len(patch.tracks);require(budget[0]<=128,'Asset lineage exceeds 128 edges')
                frames=0
                for track in patch.tracks:
                    child=self.assets.get(track.source_id)
                    require(child is not None and child.manifest_hash==track.source_manifest_hash,'Pinned audio source mismatch')
                    size,child_height=visit(track.source_id,depth+1,active,cache,budget)
                    height=max(height,child_height+1)
                    stop=size if track.trim_end_frames is None else track.trim_end_frames
                    require(track.trim_start_frames<stop<=size,'Invalid asset trim')
                    frames=max(frames,track.offset_frames+stop-track.trim_start_frames)
                require(frames<=60*RATE,'Asset exceeds 60 seconds')
            active.remove(id_);cache[id_]=(frames,height)
            return frames,height
        for id_,patch in self.assets.items():
            if not isinstance(patch,FilterAsset): visit(id_,1,set(),{},[0])


    @property
    def library(self):
        return tuple(a for a in self.assets.values() if isinstance(a,FilterAsset))

    @classmethod
    def from_list(cls, records):
        require(isinstance(records,list) and 1<=len(records)<=128,'Invalid bundle size')
        checked={}
        for a in records:
            require(isinstance(a,dict),'Invalid asset')
            id_=a.get('id')
            require(isinstance(id_,str) and id_ and id_ not in checked,'Duplicate/missing asset ID')
            require(canonical_hash({k:v for k,v in a.items() if k!='manifestHash'})==a.get('manifestHash'),f'{id_}: manifest hash mismatch')
            _asset_variant(a)
            checked[id_]=a
        library=tuple(dict(recipeHash=a['recipeHash'],recipe=a['recipe']) for a in checked.values() if a['kind']=='Filter')
        assets={}
        for id_,a in checked.items():
            identity=(id_,a['manifestHash'],snapshot(a))
            if a['schemaVersion']==2:
                recipe=Recipe.from_dict(a['recipe'],library)
                assets[id_]=(FilterAsset(*identity,recipe,a['recipeHash']) if a['kind']=='Filter' else GraphAsset(*identity,recipe))
            elif a['kind']=='Wiggle':
                audio=a.get('audio');require(isinstance(audio,dict),'Invalid PCM source')
                samples=audio.get('samples')
                require(audio.get('sampleRate')==RATE and isinstance(samples,list) and 1<=len(samples)<=RATE*10,'Invalid PCM source')
                require(all(type(v) is int and -32768<=v<=32767 for v in samples),'Invalid PCM samples')
                assets[id_]=PcmAsset(*identity,tuple(samples))
            else:
                tracks=a.get('tracks');require(isinstance(tracks,list) and 1<=len(tracks)<=16,'Invalid track count')
                parts=[]
                for t in tracks:
                    require(isinstance(t,dict),'Invalid composite track')
                    source=checked.get(t['sourceId'])
                    require(source is not None and source['manifestHash']==t.get('sourceManifestHash'),'Pinned audio source mismatch')
                    parts.append(CompositeTrack(t['sourceId'],t['sourceManifestHash'],
                        24*integer(t['offsetMs'],0,60000,'offset'),24*integer(t['trimStartMs'],0,60000,'trim start'),
                        None if t['trimEndMs'] is None else 24*integer(t['trimEndMs'],1,60000,'trim end'),
                        integer(t['gainMilli'],0,2000,'gain')))
                assets[id_]=CompositeAsset(*identity,tuple(parts))
        return cls(assets)


@dataclass(frozen=True)
class Gain:
    value: int | float

    def __post_init__(self):
        number(self.value,2000 if isinstance(self,MilliGain) else 2,'event gain')


@dataclass(frozen=True)
class RatioGain(Gain):
    def apply(self,samples):
        return js_round(samples.astype(np.float64)*self.value)


@dataclass(frozen=True)
class MilliGain(Gain):
    def apply(self,samples):
        # Do not replace with sample*(value/1000): float rounding can differ.
        return js_round(samples.astype(np.float64)*self.value/1000)


@dataclass(frozen=True)
class SourceRef:
    bus: Bus
    bundle: str
    asset: str

    def __post_init__(self):
        require(isinstance(self.bus,Bus) and all(isinstance(v,str) and v for v in (self.bundle,self.asset)),'Invalid source reference')


@dataclass(frozen=True)
class PlacedEvent:
    source: SourceRef
    offset_frames: int
    trim_start_frames: int
    trim_end_frames: int | None
    gain: Gain
    provenance: bytes

    def __post_init__(self):
        require(isinstance(self.source,SourceRef) and isinstance(self.gain,(RatioGain,MilliGain)),'Invalid placed event')
        integer(self.offset_frames,0,240*RATE-1,'event offset')
        integer(self.trim_start_frames,0,240*RATE,'event trim start')
        if self.trim_end_frames is not None: integer(self.trim_end_frames,self.trim_start_frames+1,240*RATE,'event trim end')
        require(isinstance(self.provenance,bytes),'Expected immutable event provenance')
        record=json.loads(self.provenance)
        require(isinstance(record,dict),'Invalid event provenance')
        integer(record.get('offsetFrames'),0,240*RATE-1,'event offset')
        integer(record.get('trimStartFrames'),0,240*RATE,'event trim start')
        if record.get('trimEndFrames') is not None: integer(record['trimEndFrames'],record['trimStartFrames']+1,240*RATE,'event trim end')
        number(record.get('gain'),2000 if isinstance(self.gain,MilliGain) else 2,'event gain')
        expected=(self.source.bus.value,self.source.bundle,self.source.asset,self.offset_frames,
                  self.trim_start_frames,self.trim_end_frames,'milli' if isinstance(self.gain,MilliGain) else 'ratio',self.gain.value)
        require(isinstance(record,dict) and expected==tuple(record.get(k) for k in
                ('bus','bundle','rootId','offsetFrames','trimStartFrames','trimEndFrames','gainMode','gain')),
                'Placed event differs from imported data')

    def to_wire(self):
        return json.loads(self.provenance)


@dataclass(frozen=True)
class RoomRouting:
    recipe: Recipe
    window_frames: int
    preroll_frames: int
    input_port: str


@dataclass(frozen=True)
class SongData:
    """Validated, immutable import of an authored Wiggle sequence.

    Prefer ``from_json`` for JSON text/bytes or ``from_dict`` for a decoded record.
    The imported bundles, events, room recipe, gains, and frame counts must agree
    with the preserved ``provenance``; replacing executable fields while retaining
    old pins is rejected. ``expected_wav_sha256`` is enforced during normal replay.
    ``frames`` is the processing timeline and ``output_frames`` is its exported
    prefix; both use the 24,000 Hz clock. ``to_wire`` returns a detached record.

    This type imports an existing performance. To compose notes in Python, use
    MusicalSong and EquipmentStudio instead of modifying a pinned import."""
    frames: int
    output_frames: int
    bundles: Mapping[str, AssetBundle]
    events: tuple[PlacedEvent, ...]
    drum_gain: int | float
    master_gain: int | float
    room: RoomRouting
    expected_wav_sha256: str
    provenance: bytes
    title: str | None = None
    sample_rate: int = RATE

    def __post_init__(self):
        integer(self.frames,1,240*RATE,'frame count')
        integer(self.output_frames,1,self.frames,'output frame count')
        require(type(self.sample_rate) is int and self.sample_rate==RATE,'Unsupported sample rate')
        require(isinstance(self.bundles,Mapping) and all(isinstance(b,AssetBundle) for b in self.bundles.values()),'Expected typed asset bundles')
        object.__setattr__(self,'bundles',readonly(self.bundles))
        object.__setattr__(self,'events',tuple(self.events))
        require(bool(self.events) and all(isinstance(e,PlacedEvent) for e in self.events),'Expected typed placed events')
        for event in self.events:
            integer(event.offset_frames,0,self.frames-1,'event offset')
            integer(event.trim_start_frames,0,240*RATE,'event trim start')
            require(isinstance(event.gain,(RatioGain,MilliGain)) and isinstance(event.source,SourceRef) and
                    isinstance(event.source.bus,Bus),'Invalid event gain or source')
            require(event.source.bundle in self.bundles and event.source.asset in self.bundles[event.source.bundle].assets,'Unknown event source')
            require(not isinstance(self.bundles[event.source.bundle].assets[event.source.asset],FilterAsset),'A reusable filter cannot be a sound source')
        number(self.drum_gain,2,'drum gain');number(self.master_gain,2,'master gain')
        require(isinstance(self.room,RoomRouting) and self.room.recipe.kind=='filter','Expected room routing')
        integer(self.room.window_frames,1,10*RATE,'room window')
        integer(self.room.preroll_frames,0,10*RATE,'room preroll')
        ports=[n for n in self.room.recipe.nodes if isinstance(n,InputNode)]
        require(len(ports)==1 and self.room.input_port==ports[0].name and
                self.room.window_frames+self.room.preroll_frames<=24*ports[0].max_duration_ms,'Invalid room input contract')
        import re
        require(isinstance(self.expected_wav_sha256,str) and re.fullmatch(r'[0-9a-f]{64}',self.expected_wav_sha256),'Expected a WAV SHA-256 digest')
        require(isinstance(self.provenance,bytes),'Expected immutable song provenance')
        original=json.loads(self.provenance)
        require(isinstance(original,dict) and original.get('format')=='submediant.wiggle-sequence' and
                type(original.get('version')) is int and original['version']==1 and
                type(original.get('sampleRate')) is int and original['sampleRate']==RATE,'Invalid imported song provenance')
        integer(original.get('frames'),1,240*RATE,'frame count')
        integer(original.get('outputFrames'),1,original['frames'],'output frame count')
        integer(original.get('roomWindowFrames'),1,10*RATE,'room window')
        integer(original.get('roomPrerollFrames'),0,10*RATE,'room preroll')
        number(original.get('drumGain'),2,'drum gain');number(original.get('masterGain'),2,'master gain')
        actual=(self.frames,self.output_frames,self.sample_rate,self.drum_gain,self.master_gain,
                self.room.window_frames,self.room.preroll_frames,self.expected_wav_sha256)
        require(actual==tuple(original.get(k) for k in ('frames','outputFrames','sampleRate','drumGain','masterGain',
                'roomWindowFrames','roomPrerollFrames','expectedWavSha256')),'Song execution fields differ from imported data')
        require(self.title==(original.get('title') if isinstance(original.get('title'),str) else None),'Song title differs from imported data')
        require(canonical_hash(self.room.recipe.to_wire())==canonical_hash(original.get('roomRecipe')),'Room routing differs from imported data')
        require([e.to_wire() for e in self.events]==original.get('events'),'Song events differ from imported data')
        require({key:[a.to_wire() for a in bundle.assets.values()] for key,bundle in self.bundles.items()}==original.get('assets'),
                'Song assets differ from imported data')

    @classmethod
    def from_json(cls,data):
        """Decode UTF-8 JSON bytes or text, validate the import, and preserve its provenance."""
        song=cls.from_dict(json.loads(data))
        object.__setattr__(song,'provenance',bytes(data) if not isinstance(data,str) else data.encode('utf-8'))
        return song

    @classmethod
    def from_dict(cls,s):
        """Validate a decoded sequence record; an existing SongData passes through unchanged."""
        if isinstance(s,cls): return s
        require(isinstance(s,dict) and s.get('format')=='submediant.wiggle-sequence' and type(s.get('version')) is int and s['version']==1 and type(s.get('sampleRate')) is int and s['sampleRate']==RATE,'Unsupported sequence version')
        frames=integer(s['frames'],1,240*RATE,'frame count')
        used=integer(s['outputFrames'],1,frames,'output frame count')
        raw_assets,raw_events=s['assets'],s['events']
        require(isinstance(raw_assets,dict) and 1<=len(raw_assets)<=128 and isinstance(raw_events,list) and 1<=len(raw_events)<=10000,'Invalid asset bundles or events')
        require(all(isinstance(k,str) and k for k in raw_assets),'Invalid bundle name')
        bundles={k:AssetBundle.from_list(v) for k,v in raw_assets.items()}
        events=[]
        for e in raw_events:
            require(isinstance(e,dict),'Invalid event')
            bus,bundle,root=e['bus'],e['bundle'],e['rootId']
            require(isinstance(bus,str) and bus in ('music','drums') and isinstance(bundle,str) and bundle in bundles and isinstance(root,str) and root in bundles[bundle].assets,'Unknown event bus or bundle or asset')
            at=integer(e['offsetFrames'],0,frames-1,'event offset')
            start=integer(e['trimStartFrames'],0,240*RATE,'event trim start')
            stop=None if e['trimEndFrames'] is None else integer(e['trimEndFrames'],start+1,240*RATE,'event trim end')
            mode=e['gainMode'];require(mode in ('ratio','milli'),'Invalid event gain mode')
            gain=(RatioGain if mode=='ratio' else MilliGain)(e['gain'])
            events.append(PlacedEvent(SourceRef(Bus(bus),bundle,root),at,start,stop,gain,snapshot(e)))
        window=integer(s['roomWindowFrames'],1,10*RATE,'room window')
        preroll=integer(s['roomPrerollFrames'],0,10*RATE,'room preroll')
        room=Recipe.from_dict(s['roomRecipe'])
        ports=[n for n in room.nodes if isinstance(n,InputNode)]
        require(room.kind=='filter','Room recipe must be a filter')
        require(len(ports)==1 and window+preroll<=24*ports[0].max_duration_ms,'Room window exceeds VM input bound')
        import re
        expected=s.get('expectedWavSha256')
        require(isinstance(expected,str) and re.fullmatch(r'[0-9a-f]{64}',expected),'Expected a WAV SHA-256 digest')
        return cls(frames,used,bundles,tuple(events),number(s['drumGain'],2,'drum gain'),number(s['masterGain'],2,'master gain'),
                   RoomRouting(room,window,preroll,ports[0].name),expected,snapshot(s),s.get('title') if isinstance(s.get('title'),str) else None)

    def to_wire(self):
        """Explicit adapter for the legacy excerpt/presentation boundary."""
        return json.loads(self.provenance)


@dataclass(frozen=True)
class PlannedNode:
    node: Node
    frames: int
    nested: 'RecipePlan | None'


@dataclass(frozen=True)
class RecipePlan:
    recipe: Recipe
    nodes: tuple[PlannedNode, ...]
    inputs: Mapping[str, int]
    frames: int

    def __post_init__(self):
        object.__setattr__(self,'inputs',readonly(self.inputs))
