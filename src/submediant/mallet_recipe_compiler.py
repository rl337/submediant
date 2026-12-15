"""Compile resolved musical strikes into opt-in modal VM assets and placements."""
from dataclasses import dataclass
from hashlib import sha256
import struct

import numpy as np
from pyiv import Config, get_injector

from .component_model import integer, number, require, identity
from .mallet_performance import MalletExpressionOptions, MalletPerformer, MalletPerformance
from .modal_synthesis import lower_damped_mode
from .phrase_directions import BeatClock, PerformanceMode, PerformanceOptions
from .song_model import SongData, ModalNode, encode_node
from .studio import Studio, StudioDefinition
from .wiggle_vm import _plan, normalize_recipe, render_recipe
from .wire_format import MODAL_ENGINE, canonical_hash


@dataclass(frozen=True)
class MalletVoiceOptions:
    # The previously auditioned authored VM voice; no fitted-profile claim.
    ratios: tuple[float,...] = (1.,2.76,5.4)
    t60_seconds: tuple[float,...] = (.6,.3,.18)
    gains: tuple[float,...] = (.18,.08,.04)
    tail_ms: int = 900
    master_gain: float = .75

    def __post_init__(self):
        for name in ('ratios','t60_seconds','gains'):
            values = getattr(self,name)
            require(isinstance(values,(tuple,list)) and len(values)==3, 'Expected three authored modes')
            object.__setattr__(self,name,tuple(values))
        for value in self.ratios: number(value,.1,16,'mode ratio')
        for value in self.t60_seconds: number(value,.001,1.5,'mode T60')
        for value in self.gains: number(value,0,.5,'mode gain')
        require(type(self.tail_ms) is int and 100 <= self.tail_ms <= 2000, 'Invalid modal tail')
        number(self.master_gain,0,1,'common master gain')


@dataclass(frozen=True)
class MalletCompilationLimits:
    """Whole-study preparation bounds, distinct from the per-recipe VM budget."""
    max_unique_assets: int = 384
    max_asset_frames: int = 8_500_000
    max_work: int = 35_000_000
    max_placements: int = 2048

    def __post_init__(self):
        integer(self.max_unique_assets,1,1024,'unique asset limit')
        integer(self.max_asset_frames,1,16_000_000,'aggregate asset frame limit')
        integer(self.max_work,1,64_000_000,'aggregate work limit')
        integer(self.max_placements,1,10000,'placement limit')


def pcm_wav(samples):
    data = np.asarray(samples,dtype='<i2').tobytes()
    return struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',36+len(data),b'WAVE',b'fmt ',16,
                       1,1,24000,48000,2,16,b'data',len(data))+data


@dataclass(frozen=True)
class CompiledMalletArrangement:
    song: SongData
    wav: bytes
    performance: MalletPerformance
    peak_pcm: int
    asset_peak_pcm: int
    compiler_identity: str


class MalletRecipeCompiler:
    implementation_id = 'submediant.mallet-score-to-modal-recipes-v1'

    def __init__(self, performer: MalletPerformer, options: MalletVoiceOptions, performance: PerformanceOptions,
                 limits: MalletCompilationLimits):
        self.performer,self.options,self.performance = performer,options,performance
        self.limits = limits

    def recipe(self, strike):
        fundamental = 440*2**((strike.authored.pitch-69)/12)
        modes = []
        for index,(ratio,t60,gain) in enumerate(zip(self.options.ratios,self.options.t60_seconds,self.options.gains)):
            hz = fundamental*ratio
            # Same documented 90–98% Nyquist fade as the research family.
            alias = max(0., min(1.,(.98*12000-hz)/(.08*12000)))
            if alias == 0: continue
            upper = 10**((strike.brightness_tenths_db/10)*(index/2)/20)
            mode = lower_damped_mode(hz,t60,gain*upper*alias).mode
            modes.append(mode)
        require(modes, 'No representable xylophone modes')
        bar = ModalNode('bar',{'in':'strike'},tuple(modes),self.options.tail_ms)
        return normalize_recipe(dict(version=1,engine=MODAL_ENGINE,kind='sound',output='bar',nodes=[
            dict(id='strike',op='impulse',params=dict(amplitudeMilli=strike.amplitude_milli),inputs={}),
            encode_node(bar)]))

    def compile(self, score):
        require(len(score.strikes) <= self.limits.max_placements, 'Compilation placement budget exceeded')
        performance = self.performer.resolve(score,self.performance.mode)
        recipes = {}; keys = []; total_frames = total_work = 0
        # Finish every shape and aggregate budget check before any synthesis.
        for strike in performance.strikes:
            recipe = self.recipe(strike); key = canonical_hash(recipe); keys.append(key)
            if key not in recipes:
                budget = [0,0]; plan = _plan(recipe,{}, {},budget)
                total_frames += plan.frames; total_work += budget[1]
                recipes[key] = recipe
                require(len(recipes) <= self.limits.max_unique_assets and
                        total_frames <= self.limits.max_asset_frames and
                        total_work <= self.limits.max_work, 'Aggregate mallet compilation budget exceeded')
        cache = {}; bundles = {}; events = []; asset_peak = 0
        frames = max(BeatClock(score.tempo_bpm).frame(score.beats),
                     max(s.frame for s in performance.strikes)+24*(1+self.options.tail_ms))
        mixed = np.zeros(frames,dtype=np.int64)
        for strike,key in zip(performance.strikes,keys):
            recipe = recipes[key]
            if key not in cache:
                samples = render_recipe(recipe)
                peak = int(np.max(np.abs(samples))); asset_peak = max(asset_peak,peak)
                require(peak < 32767, 'Modal asset saturated; reduce authored voicing')
                bundle = f'bars-{len(cache)//96}'
                manifest = dict(id='bar-'+key[:24],kind='Wiggle',schemaVersion=2,
                    rendererVersion=MODAL_ENGINE,recipe=recipe,recipeHash=key)
                patch = dict(manifest,manifestHash=canonical_hash(manifest))
                bundles.setdefault(bundle,[]).append(patch)
                cache[key] = (bundle,patch['id'],samples)
            bundle,asset,samples = cache[key]
            mixed[strike.frame:strike.frame+len(samples)] += samples
            events.append(dict(bus='music',bundle=bundle,rootId=asset,offsetFrames=strike.frame,
                trimStartFrames=0,trimEndFrames=None,gainMode='ratio',gain=1))
        pcm = np.floor(mixed*self.options.master_gain+.5).astype(np.int64)
        peak = int(np.max(np.abs(pcm))); require(peak < 32767, 'Arrangement exceeds headroom')
        wav = pcm_wav(pcm)
        room = normalize_recipe(dict(version=1,engine='wiggle-vm-v1',kind='filter',output='dry',nodes=[
            dict(id='dry',op='input',params=dict(name='dry',maxDurationMs=1000),inputs={})]))
        compiler_key = identity((self.implementation_id,self.options,performance.interpretation_identity))
        wire = dict(format='submediant.wiggle-sequence',version=1,title=score.title,sampleRate=24000,
            frames=frames,outputFrames=frames,assets=bundles,events=events,drumGain=1,
            masterGain=self.options.master_gain,roomRecipe=room,roomWindowFrames=24000,roomPrerollFrames=0,
            expectedWavSha256=sha256(wav).hexdigest(),
            malletCompilation=dict(implementation=self.implementation_id,identity=compiler_key,
                interpretation=performance.interpretation_identity,mode=self.performance.mode.value))
        song = SongData.from_dict(wire)
        rendered = Studio(StudioDefinition.modal()).session(song).render_audio()
        require(rendered == wav, 'Compiled arrangement differs from ordinary Studio playback')
        return CompiledMalletArrangement(song,wav,performance,peak,asset_peak,compiler_key)


class MalletArrangementConfig(Config):
    """Fresh compiler/performer per run; custom interpretation stays injectable.

    Compose compile resolved musical strikes into opt-in modal vm assets and placements.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_performer_class()``: ``MalletPerformer``.
        * ``get_expression_options()``: ``MalletExpressionOptions()``.
        * ``get_voice_options()``: ``MalletVoiceOptions()``.
        * ``get_compilation_limits()``: ``MalletCompilationLimits()``.

    Examples:
        >>> config = MalletArrangementConfig()
        >>> type(config.get_expression_options()).__name__
        'MalletExpressionOptions'"""
    def __init__(self, mode=PerformanceMode.NORMAL):
        self.performance = PerformanceOptions(mode)
        super().__init__()

    def get_performer_class(self): return MalletPerformer
    def get_expression_options(self): return MalletExpressionOptions()
    def get_voice_options(self): return MalletVoiceOptions()
    def get_compilation_limits(self): return MalletCompilationLimits()

    def configure(self):
        self.register_instance(PerformanceOptions,self.performance)
        self.register_instance(MalletExpressionOptions,self.get_expression_options())
        self.register_instance(MalletVoiceOptions,self.get_voice_options())
        self.register_instance(MalletCompilationLimits,self.get_compilation_limits())
        self.register(MalletPerformer,self.get_performer_class(),singleton=True)
        self.register(MalletRecipeCompiler,MalletRecipeCompiler,singleton=True)


def compile_mallet_arrangement(score, mode=PerformanceMode.NORMAL, config_type=MalletArrangementConfig):
    return get_injector(config_type(mode)).inject(MalletRecipeCompiler).compile(score)
