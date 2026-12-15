"""Opt-in body-excitation filter experiment; existing body modes remain fixed."""
from dataclasses import dataclass,asdict
import numpy as np
from scipy import signal
from .component_model import number,require,identity,RATE
from .bowed_dsp import PassiveBowedBody,BowedBodyFactory
from .bowed_source_response import SourceResponseConfig

@dataclass(frozen=True)
class BodyFeedOptions:
    cutoff_hz: float|None=1000.
    body_multiplier: float=1.
    def __post_init__(self):
        if self.cutoff_hz is not None:number(self.cutoff_hz,20,RATE/2-1,'Body feed cutoff')
        number(self.body_multiplier,0,16,'Diagnostic body compensation')
    def payload(self):return asdict(self)
    @classmethod
    def parse(cls,value):
        require(isinstance(value,dict) and set(value)=={'cutoff_hz','body_multiplier'},'Expected strict body feed options')
        return cls(**value)

class FeedBody(PassiveBowedBody):
    def __init__(self,definition,options):
        super().__init__(definition);self.options=options
        if options.cutoff_hz is None:self.feed=np.array([[1.,0.,0.,1.,0.,0.]])
        elif options.cutoff_hz!=1000:self.feed=signal.butter(2,options.cutoff_hz,btype='low',fs=RATE,output='sos')
    def apply(self,x,state):
        y=super().apply(x,state)
        return y if self.options.body_multiplier==1 else y*self.options.body_multiplier

class FeedBodyFactory(BowedBodyFactory):
    def __init__(self,options:BodyFeedOptions):self.options=options
    @property
    def implementation_id(self):return 'submediant.luthier-body-feed-v1:'+identity(self.options)
    def create(self,definition):return FeedBody(definition,self.options)

class BodyFeedRuntimeConfig(SourceResponseConfig):
    """Compose opt-in body-excitation filter experiment; existing body modes remain fixed.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_body_feed_options()``: ``BodyFeedOptions()``.
        * ``get_bowed_body_factory_class()``: ``FeedBodyFactory``."""
    def get_body_feed_options(self):return BodyFeedOptions()
    def get_bowed_body_factory_class(self):return FeedBodyFactory
    def configure(self):
        super().configure();self.register_instance(BodyFeedOptions,self.get_body_feed_options())
