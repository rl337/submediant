"""Reusable pyiv studios and isolated performance sessions.

A studio is a capability contract plus a trusted Config class. Each performance
constructs a new Config and injector: pyiv scope objects themselves can cache
instances, so an installed Config instance must not be reused across songs.
Song patches are data; they never select arbitrary Python classes or modules.
"""
from dataclasses import dataclass, field, replace
import json
from pathlib import Path

from pyiv import Config, get_injector

from .skin_model import ATOMCORE, SkinDefinition, resolve_skin
from .song_model import SongData, GraphAsset, PcmAsset, CompositeAsset, FilterAsset, InputNode
from .studio_instruments import (RecipeRenderer, GraphInstrument, PcmInstrument,
                                 CompositeInstrument, GraphEffect, InstrumentRack)
from .sequence_execution import SequenceMixer, SequenceRenderer
from .studio_video import (VideoRenderer, PillowVideoRenderer, SongBoardFactory,
                           VideoEncoder, VideoOptions)
from .wire_format import RATE, ENGINES, LEGACY_ENGINES, require

SEMANTIC_PROFILE='submediant.wiggle-sequence-v1'
OPERATIONS=frozenset({'sine','square','triangle','sawtooth','noise','input','gain','mix',
    'multiply','envelope','lowpass','delay','transport','tune','split3','filter'})
MODAL_OPERATIONS = OPERATIONS | {'impulse', 'modal'}


class IncompatibleSongError(ValueError):
    """A validated performance requires capabilities absent from this studio."""


@dataclass(frozen=True)
class AudioContract:
    """Positive sample-rate, channel-count, and bit-depth capability declaration."""
    sample_rate: int = RATE
    channels: int = 1
    sample_bits: int = 16

    def __post_init__(self):
        require(all(type(v) is int and v>0 for v in (self.sample_rate,self.channels,self.sample_bits)),'Invalid audio signal contract')


@dataclass(frozen=True)
class StudioDefinition:
    """Immutable capability contract for imported sequence execution.

    The default ``wiggle()`` profile supports the imported mono, 24 kHz, signed
    16-bit sequence format. ``modal()`` additionally enables Submediant's opt-in
    modal engine. ``engines``, ``operations``, ``instrument_kinds``, and ``buses``
    restrict execution capabilities; ``check(song)`` rejects incompatible data
    before synthesis. These declarations do not bypass approved WAV verification.
    ``load`` reads version-1 studio JSON and records its source for path protection.
    ``default_skin`` controls optional visualization, not the song's DSP."""
    id: str = 'wiggle'
    semantic_profile: str = SEMANTIC_PROFILE
    audio: AudioContract = field(default_factory=AudioContract)
    engines: frozenset[str] = LEGACY_ENGINES
    operations: frozenset[str] = OPERATIONS
    instrument_kinds: frozenset[str] = frozenset({'graph','pcm','composite'})
    buses: frozenset[str] = frozenset({'music','drums'})
    source_path: Path | None = None
    default_skin: SkinDefinition = ATOMCORE

    def __post_init__(self):
        require(isinstance(self.id,str) and self.id.strip() and isinstance(self.semantic_profile,str),'Invalid studio identity')
        require(isinstance(self.default_skin,SkinDefinition),'Expected typed studio skin')
        require(isinstance(self.audio,AudioContract),'Expected typed audio contract')
        if self.source_path is not None: object.__setattr__(self,'source_path',Path(self.source_path).resolve())
        for name in ('engines','operations','instrument_kinds','buses'):
            object.__setattr__(self,name,frozenset(getattr(self,name)))

    @classmethod
    def wiggle(cls):
        """Construct the default imported-sequence capability profile."""
        return cls()

    @classmethod
    def modal(cls):
        """Construct the opt-in Submediant modal profile alongside legacy engines."""
        return cls(id='submediant-modal', engines=ENGINES, operations=MODAL_OPERATIONS)

    @classmethod
    def load(cls,path):
        """Read version-1 studio JSON and retain its resolved file path."""
        return replace(cls.from_dict(json.loads(Path(path).read_text(encoding='utf-8'))),source_path=Path(path).resolve())

    @classmethod
    def from_dict(cls,data):
        """Validate a decoded studio descriptor without importing executable classes."""
        require(isinstance(data,dict) and data.get('format')=='submediant.studio' and
                type(data.get('version')) is int and data['version']==1,'Unsupported studio descriptor')
        require(set(data)<= {'format','version','id','semanticProfile','audio','engines','operations','instruments','buses','skin'},'Unknown studio descriptor field')
        id_=data.get('id');require(isinstance(id_,str) and id_.strip(),'Invalid studio ID')
        audio=data.get('audio',{})
        require(isinstance(audio,dict) and set(audio)<= {'sampleRate','channels','sampleBits'},'Invalid studio audio contract')
        values=tuple(audio.get(k,v) for k,v in (('sampleRate',RATE),('channels',1),('sampleBits',16)))
        require(all(type(v) is int and v>0 for v in values),'Invalid studio audio contract')
        def choices(key,allowed,default=None):
            value=data.get(key,sorted(allowed if default is None else default))
            require(isinstance(value,list) and all(isinstance(x,str) and x in allowed for x in value)
                    and len(value)==len(set(value)),f'Invalid studio {key}')
            return frozenset(value)
        profile=data.get('semanticProfile',SEMANTIC_PROFILE)
        require(isinstance(profile,str),'Invalid studio semantic profile')
        return cls(id_,profile,AudioContract(*values),choices('engines',ENGINES,LEGACY_ENGINES),choices('operations',MODAL_OPERATIONS,OPERATIONS),
                   choices('instruments',{'graph','pcm','composite'}),choices('buses',{'music','drums'}),
                   default_skin=resolve_skin(data.get('skin','atomcore')))

    def check(self,song: SongData):
        """Raise IncompatibleSongError if validated song capabilities do not match."""
        problems=[]
        if self.semantic_profile!=SEMANTIC_PROFILE: problems.append('unsupported semantic profile')
        if self.audio!=AudioContract(song.sample_rate,1,16): problems.append('audio format requires mono 24 kHz signed 16-bit PCM')
        required_buses={'music','drums'}  # The versioned room/mix profile owns both routes.
        if not required_buses<=self.buses: problems.append('missing buses: '+', '.join(sorted(required_buses-self.buses)))
        for bundle_id,bundle in song.bundles.items():
            for patch in bundle.assets.values():
                kind='graph' if isinstance(patch,GraphAsset) else 'pcm' if isinstance(patch,PcmAsset) else 'composite' if isinstance(patch,CompositeAsset) else None
                if kind is not None and kind not in self.instrument_kinds:
                    problems.append(f'{bundle_id}/{patch.id}: missing {kind} instrument')
                if isinstance(patch,(GraphAsset,FilterAsset)):
                    self._check_recipe(patch.recipe,f'{bundle_id}/{patch.id}',problems)
        self._check_recipe(song.room.recipe,'room',problems)
        if problems:
            raise IncompatibleSongError(f'Studio {self.id} cannot perform song: '+ '; '.join(dict.fromkeys(problems)))

    def _check_recipe(self,recipe,location,problems):
        if recipe.engine not in self.engines: problems.append(f'{location}: unsupported engine {recipe.engine}')
        for node in recipe.nodes:
            if node.op not in self.operations: problems.append(f'{location}/{node.id}: unsupported operation {node.op}')


class StudioSession:
    """A validated imported song bound to isolated rendering services.

    Obtain sessions from ``Studio.session`` rather than constructing service
    objects manually. Rendering resets per-execution buffers and observations.
    Definitions and Config classes can be reused, while services belong to this
    session. ``render_audio`` returns WAV bytes, not a raw PCM array."""
    def __init__(self,song: SongData,renderer: SequenceRenderer,video: VideoRenderer,definition: StudioDefinition):
        self.song,self.renderer,self.video,self.definition=song,renderer,video,definition

    def render_audio(self,*,trace=None,signals=None):
        """Return verified mono 24 kHz signed 16-bit WAV bytes.

        Optional ``trace`` captures a bounded RenderTrace interval; ``signals``
        is a placement/bus observer. Each render resets observations. Clipping
        or a mismatch with the song's approved WAV hash raises ValueError.
        Decode the WAV with ``wave`` rather than assuming a fixed header size.
        """
        return self.renderer.render(self.song,trace=trace,signals=signals)

    def render_video(self,audio,video,options: VideoOptions | None=None):
        """Export WAV and full-song MP4 from one verified audio execution.

        ``audio`` and ``video`` are destination paths; options use VideoOptions
        from ``submediant.studio_video``. Requires Pillow and FFmpeg. Inputs
        and outputs are checked for aliases, then files are staged before
        publication. Each replacement is atomic; the pair is not a transaction.
        """
        from .output_paths import check_output_paths
        options=options or VideoOptions()
        require(isinstance(options,VideoOptions),'Expected typed video options')
        options=replace(options,skin=options.skin if options.skin is not None else self.definition.default_skin)
        check_output_paths([self.definition.source_path,options.sequence_path,options.config_path,options.cover],[audio,video])
        return self.video.render(self.song,self.renderer,Path(audio),Path(video),options)


class InstrumentConfig(Config):
    """Typed instrument bindings; every instance owns fresh pyiv scopes.

    Compose reusable pyiv studios and isolated performance sessions.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_recipe_renderer_class()``: ``RecipeRenderer``.
        * ``get_graph_instrument_class()``: ``GraphInstrument``.
        * ``get_pcm_instrument_class()``: ``PcmInstrument``.
        * ``get_composite_instrument_class()``: ``CompositeInstrument``.
        * ``get_effect_class()``: ``GraphEffect``.
        * ``get_mixer_class()``: ``SequenceMixer``."""
    def get_recipe_renderer_class(self): return RecipeRenderer
    def get_graph_instrument_class(self): return GraphInstrument
    def get_pcm_instrument_class(self): return PcmInstrument
    def get_composite_instrument_class(self): return CompositeInstrument
    def get_effect_class(self): return GraphEffect
    def get_mixer_class(self): return SequenceMixer

    def configure(self):
        self.register(RecipeRenderer,self.get_recipe_renderer_class(),singleton=True)
        self.register(GraphInstrument,self.get_graph_instrument_class(),singleton=True)
        self.register(PcmInstrument,self.get_pcm_instrument_class(),singleton=True)
        self.register(CompositeInstrument,self.get_composite_instrument_class(),singleton=True)
        self.register(GraphEffect,self.get_effect_class(),singleton=True)
        self.register(SequenceMixer,self.get_mixer_class(),singleton=True)
        self.register(InstrumentRack,InstrumentRack,singleton=True)


class StudioConfig(InstrumentConfig):
    """Subclass implementation hooks, not songs. Config instances are session-local.

    Override configure() only for additional bindings and call super().configure().
    Reuse the class through Studio rather than sharing configured instances.

    Compose reusable pyiv studios and isolated performance sessions.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_sequence_renderer_class()``: ``SequenceRenderer``.
        * ``get_session_class()``: ``StudioSession``.
        * ``get_video_renderer_class()``: ``PillowVideoRenderer``.
        * ``get_board_factory_class()``: ``SongBoardFactory``.
        * ``get_video_encoder_class()``: ``VideoEncoder``."""
    def __init__(self,song: SongData,definition: StudioDefinition):
        self.song,self.definition=song,definition
        super().__init__()

    def get_sequence_renderer_class(self): return SequenceRenderer
    def get_session_class(self): return StudioSession
    def get_video_renderer_class(self): return PillowVideoRenderer
    def get_board_factory_class(self): return SongBoardFactory
    def get_video_encoder_class(self): return VideoEncoder

    def configure(self):
        super().configure()
        self.register_instance(SongData,self.song)
        self.register_instance(StudioDefinition,self.definition)
        self.register(SequenceRenderer,self.get_sequence_renderer_class(),singleton=True)
        self.register(SongBoardFactory,self.get_board_factory_class(),singleton=True)
        self.register(VideoEncoder,self.get_video_encoder_class(),singleton=True)
        self.register(VideoRenderer,self.get_video_renderer_class(),singleton=True)
        self.register(StudioSession,self.get_session_class(),singleton=True)


class Studio:
    """Reusable execution environment for already authored Wiggle sequences.

    Args:
        definition: Capability contract; omitted selects StudioDefinition.wiggle().
        config_type: Trusted StudioConfig subclass used to create fresh per-session
            services. Pass the class, not an existing Config instance.

    Use ``session(SongData)`` to validate compatibility and bind an independent
    performance. ``session.render_audio()`` returns verified WAV bytes. Use an
    EquipmentStudio for newly authored note-driven performances."""
    def __init__(self,definition: StudioDefinition | None=None,config_type: type[StudioConfig]=StudioConfig):
        self.definition=definition or StudioDefinition.wiggle()
        require(isinstance(config_type,type) and issubclass(config_type,StudioConfig),'Expected a StudioConfig class')
        self.config_type=config_type

    def session(self,song: SongData):
        """Validate SongData compatibility and construct an isolated StudioSession.

        Raises IncompatibleSongError (a ValueError) when capabilities do not
        match. No audio is rendered until a session render method is called.
        """
        require(isinstance(song,SongData),'Studio.session requires validated SongData')
        self.definition.check(song)
        config=self.config_type(song,self.definition)
        return get_injector(config).inject(StudioSession)


def default_instrument_rack():
    """Composition root for legacy standalone asset calls, without a fake song."""
    return get_injector(InstrumentConfig()).inject(InstrumentRack)
