"""Versioned approximate lowering of effective mallet profiles to the modal VM.

No fitting, recording access, or changes to existing instrument defaults.
"""
from dataclasses import dataclass
from hashlib import sha256
import math
import numpy as np
from pyiv import Config, get_injector

from .component_model import identity, integer, require
from .mallet_response_graph import ResponseParameters, REFERENCE_TAU, RATIOS
from .xylophone_compiler import BEAM_ROOTS
from .xylophone_runtime import shape_weight
from .modal_synthesis import LoweredDampedMode, lower_damped_mode
from .song_model import Recipe, SongData, ModalNode, encode_node
from .studio import Studio, StudioDefinition
from .studio_instruments import RecipeRenderer
from .mallet_recipe_compiler import pcm_wav
from .wiggle_vm import normalize_recipe, _plan
from .wire_format import MODAL_ENGINE, RATE, canonical_hash


@dataclass(frozen=True)
class FittedMalletLowering:
    recipe: Recipe
    parameters: ResponseParameters
    pitch: int
    mallet: str
    contact_tau_seconds: float
    contact_alpha_milli: int
    contact_frames: int
    modes: tuple[LoweredDampedMode,...]
    mode_indices: tuple[int,...]
    tail_ms: tuple[int,...]
    release_ms: tuple[int,...]
    internal_gain: int
    source_profile_identity: str
    identity: str


@dataclass(frozen=True)
class CompiledFittedHit:
    lowering: FittedMalletLowering
    song: SongData
    samples: np.ndarray
    wav: bytes


class FittedMalletBridge:
    implementation_id = 'submediant.fitted-mallet-existing-ops-approximation-v2'

    def __init__(self, renderer: RecipeRenderer):
        self.renderer = renderer

    def lower(self, parameters, pitch, mallet):
        require(isinstance(parameters,ResponseParameters), 'Expected typed frozen response parameters')
        integer(pitch,53,108,'bridge pitch')
        require(mallet in ('hardrubber','rosewood'), 'Unknown mallet condition')
        tau = 10**parameters.parameter if mallet=='rosewood' and parameters.kind=='contact-pulse' else REFERENCE_TAU
        alpha = math.floor(1000*(-math.expm1(-1/(RATE*tau)))+.5)
        contact_tail_ms = math.ceil(12*tau*1000)
        contact_frames = 24*(1+contact_tail_ms)
        nodes = [dict(id='strike',op='impulse',params=dict(durationMs=1,amplitudeMilli=1000),inputs={}),
                 dict(id='contact',op='lowpass',params=dict(alphaMilli=alpha,tailMs=contact_tail_ms),inputs={'in':'strike'})]
        modes = []; indices = []; tails = []; releases = []; outputs = {}
        f0 = 440*2**((pitch-69)/12)*2**(parameters.tuning_cents/1200)
        condition = 10**(parameters.relative_level_db/20) if mallet=='rosewood' else 1.
        for index,(root,ratio,gain,t60) in enumerate(zip(BEAM_ROOTS,RATIOS,parameters.gains,parameters.t60_seconds)):
            hz = f0*ratio
            alias = max(0.,min(1.,(.98*RATE/2-hz)/(.08*RATE/2)))
            if alias == 0: continue
            tilt = parameters.parameter*math.log2(hz/1000) if mallet=='rosewood' and parameters.kind=='empirical-tilt' else 0.
            # Fixed internal gain reduces losses at PCM boundaries. This is not
            # peak normalization; excessive intermediate levels fail below.
            lowered = lower_damped_mode(hz,t60,4*parameters.level*condition*gain*shape_weight(root,.37)*alias*10**(tilt/20))
            tail = math.ceil(t60*1000)
            release = max(1,math.floor(.05*t60*1000+.5))
            mode_id = f'mode-{index}'; out_id = f'taper-{index}'
            nodes.append(encode_node(ModalNode(mode_id,{'in':'contact'},(lowered.mode,),tail)))
            nodes.append(dict(id=out_id,op='envelope',params=dict(attackMs=0,releaseMs=release),inputs={'in':mode_id}))
            outputs[f'm{index}'] = out_id
            modes.append(lowered); indices.append(index); tails.append(tail); releases.append(release)
        require(modes, 'No surviving modes')
        output = next(iter(outputs.values()))
        if len(outputs)>1:
            output='sum'
            nodes.append(dict(id=output,op='mix',params=dict(weights=dict.fromkeys(outputs,1000)),inputs=outputs))
        nodes.append(dict(id='restore-level',op='gain',params=dict(gainMilli=250),inputs={'in':output}))
        output='restore-level'
        wire = normalize_recipe(dict(version=1,engine=MODAL_ENGINE,kind='sound',nodes=nodes,output=output))
        recipe = Recipe.from_normalized(wire)
        key = identity((self.implementation_id,parameters,pitch,mallet,canonical_hash(wire)))
        return FittedMalletLowering(recipe,parameters,pitch,mallet,tau,alpha,contact_frames,
                                   tuple(modes),tuple(indices),tuple(tails),tuple(releases),4,identity(parameters),key)

    def compile(self, parameters, pitch, mallet):
        lowered = self.lower(parameters,pitch,mallet)
        _plan(lowered.recipe,{}, {},[0,0])  # resource validation before any execution
        def check_node(node, samples, scope):
            if node['op'] in ('modal','mix'):
                require(np.max(np.abs(samples),initial=0)<32767, 'Bridge intermediate saturation')
        samples = self.renderer.render(lowered.recipe,observe=check_node)
        require(np.max(np.abs(samples),initial=0)<32767,'Bridge output saturation')
        samples = np.frombuffer(samples.astype('<i4').tobytes(),dtype='<i4')
        wav = pcm_wav(samples)
        recipe = lowered.recipe.to_wire()
        manifest = dict(id='fitted-hit',kind='Wiggle',schemaVersion=2,rendererVersion=MODAL_ENGINE,
                        recipe=recipe,recipeHash=canonical_hash(recipe))
        patch = dict(manifest,manifestHash=canonical_hash(manifest))
        room = normalize_recipe(dict(version=1,engine='wiggle-vm-v1',kind='filter',output='dry',nodes=[
            dict(id='dry',op='input',params=dict(name='dry',maxDurationMs=1000),inputs={})]))
        wire = dict(format='submediant.wiggle-sequence',version=1,title='Frozen effective mallet model',
                    sampleRate=RATE,frames=len(samples),outputFrames=len(samples),assets={'fitted':[patch]},
                    events=[dict(bus='music',bundle='fitted',rootId='fitted-hit',offsetFrames=0,
                                 trimStartFrames=0,trimEndFrames=None,gainMode='ratio',gain=1)],
                    drumGain=1,masterGain=1,roomRecipe=room,roomWindowFrames=24000,roomPrerollFrames=0,
                    expectedWavSha256=sha256(wav).hexdigest(),
                    fittedMalletBridge=dict(implementation=self.implementation_id,identity=lowered.identity,
                                           approximation=True,profile=parameters.to_dict(),pitch=pitch,mallet=mallet))
        song = SongData.from_dict(wire)
        require(Studio(StudioDefinition.modal()).session(song).render_audio()==wav,
                'Bridge differs from ordinary Studio replay')
        return CompiledFittedHit(lowered,song,samples,wav)


class FittedMalletBridgeConfig(Config):
    """Compose versioned approximate lowering of effective mallet profiles to the modal vm.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_bridge_class()``: ``FittedMalletBridge``.
        * ``get_recipe_renderer_class()``: ``RecipeRenderer``."""
    def get_bridge_class(self): return FittedMalletBridge
    def get_recipe_renderer_class(self): return RecipeRenderer
    def configure(self):
        self.register(RecipeRenderer,self.get_recipe_renderer_class(),singleton=True)
        self.register(FittedMalletBridge,self.get_bridge_class(),singleton=True)


def compile_fitted_hit(parameters,pitch,mallet,config_type=FittedMalletBridgeConfig):
    return get_injector(config_type()).inject(FittedMalletBridge).compile(parameters,pitch,mallet)
