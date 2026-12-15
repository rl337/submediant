"""Bounded opt-in performance of a portable sonic model through component graphs."""
from dataclasses import dataclass
import math
import numpy as np
from .component_model import RATE,require,integer,number,identity,InstrumentFamily
from .performance_model import MusicalSong,Note
from .sonic_model import SonicModel,SonicModelRenderer,SonicModelConfig


@dataclass(frozen=True)
class SonicScoreOptions:
    master_gain: float=.55
    max_events: int=1024
    max_output_frames: int=24000*94
    max_asset_frames: int=24000*100
    max_mix_samples: int=64000000
    def __post_init__(self):
        number(self.master_gain,0,1,'score master gain')
        for name,hi in (('max_events',4096),('max_output_frames',24000*244),('max_asset_frames',24000*100),('max_mix_samples',128000000)):
            integer(getattr(self,name),1,hi,name)


@dataclass(frozen=True)
class SonicScoreRender:
    samples: np.ndarray
    render_identity: str
    prepared_pitches: tuple[int,...]
    max_simultaneous_rings: int


class SonicScoreRenderer:
    implementation_id='submediant.sonic-model-musical-score-v2'
    def __init__(self,renderer: SonicModelRenderer,options: SonicScoreOptions):self.renderer,self.options=renderer,options
    def render(self,model,song):
        require(isinstance(model,SonicModel) and isinstance(song,MusicalSong),'Expected sonic model and musical song')
        require(len(song.parts)==1 and song.parts[0].family is InstrumentFamily.PERCUSSION and not song.parts[0].events
            and not song.phrases,'Only one plain note-driven percussion part is supported')
        notes=song.parts[0].notes
        require(0<len(notes)<=self.options.max_events,'Score event budget exceeded')
        lookup={n.pitch:n.response for n in model.notes};attacks={};lengths={}
        for n in notes:
            require(type(n) is Note and not n.bends and n.slide_from is None and n.finger_lift,'Unsupported sonic-model gesture')
            require(n.pitch in lookup,'Unavailable score pitch')
            attacks.setdefault(n.start_frame,[]).append(n.pitch)
            response=lookup[n.pitch]
            lengths[n.pitch]=max(math.ceil(m.t60_seconds*RATE) for m in response.modes)+max(2,math.ceil(12*response.contact_tau_seconds*RATE))-1
        require(all(len(ps)<=2 and len(set(ps))==len(ps) for ps in attacks.values()),'Expected at most two distinct attacks per frame')
        frames=max(song.duration_frames,max(n.start_frame+lengths[n.pitch] for n in notes))
        require(frames<=self.options.max_output_frames and sum(lengths.values())<=self.options.max_asset_frames
            and sum(lengths[n.pitch] for n in notes)<=self.options.max_mix_samples,'Score render resource budget exceeded')
        transitions=sorted([(n.start_frame,1) for n in notes]+[(n.start_frame+lengths[n.pitch],-1) for n in notes])
        ringing=maximum=0
        for _,delta in transitions:ringing+=delta;maximum=max(maximum,ringing)
        # Every unsupported gesture, missing pitch and work limit fails before DSP.
        kernels={p:self.renderer.render(model,p) for p in sorted(lengths)}
        require(all(len(kernels[p])==lengths[p] for p in kernels),'Response lifetime changed')
        output=np.zeros(frames)
        for n in notes:output[n.start_frame:n.start_frame+lengths[n.pitch]]+=kernels[n.pitch]*n.velocity
        output*=self.options.master_gain
        require(np.isfinite(output).all() and max(abs(output))<1,'Score mix exceeds fixed-gain headroom')
        output.setflags(write=False)
        return SonicScoreRender(output,identity((self.implementation_id,self.renderer.implementation_identity(),model.identity,song,self.options.master_gain)),tuple(sorted(kernels)),maximum)


class SonicScoreConfig(SonicModelConfig):
    """Compose bounded opt-in performance of a portable sonic model through component graphs.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_score_renderer_class()``: ``SonicScoreRenderer``.
        * ``get_score_options()``: ``SonicScoreOptions()``.

    Examples:
        >>> config = SonicScoreConfig()
        >>> type(config.get_score_options()).__name__
        'SonicScoreOptions'"""
    def get_score_renderer_class(self):return SonicScoreRenderer
    def get_score_options(self):return SonicScoreOptions()
    def configure(self):
        super().configure()
        self.register_instance(SonicScoreOptions,self.get_score_options())
        self.register(SonicScoreRenderer,self.get_score_renderer_class(),singleton=True)
