"""Opt-in reduced acoustic body correction, not an identified mechanical model."""
from dataclasses import dataclass, asdict
import numpy as np
from scipy import signal
from .component_model import number, require, identity, RATE
from .bowed_dsp import PassiveBowedBody, BowedBodyFactory, BodyState
from .bowed_source_response import SourceResponseConfig


@dataclass(frozen=True)
class ResponseMode:
    frequency: float
    t60: float
    gain: float

    def __post_init__(self):
        number(self.frequency, 100, 4000, 'Response frequency')
        number(self.t60, .02, .2, 'Response amplitude T60')
        number(self.gain, -.5, .5, 'Signed response residue')

    def coefficients(self):
        theta = 2*np.pi*self.frequency/RATE
        rho = 10**(-3/(RATE*self.t60))
        a = np.array([1., -2*rho*np.cos(theta), rho*rho])
        b = np.array([1., 0., -1.])
        z = np.exp(-1j*theta*np.arange(3))
        b *= self.gain/abs(np.dot(b,z)/np.dot(a,z))
        return b,a


@dataclass(frozen=True)
class BodyResponseOptions:
    body_multiplier: float = 1.
    modes: tuple[ResponseMode,...] = ()

    def __post_init__(self):
        number(self.body_multiplier, 0, 8, 'Existing body multiplier')
        require(isinstance(self.modes,(tuple,list)), 'Expected response modes')
        object.__setattr__(self,'modes',tuple(self.modes))
        require(len(self.modes)<=3 and all(type(m) is ResponseMode for m in self.modes), 'At most three typed correction modes')
        require(len({(m.frequency,m.t60) for m in self.modes})==len(self.modes), 'Duplicate response mode')

    def payload(self):
        return asdict(self)

    @classmethod
    def parse(cls,value):
        require(isinstance(value,dict) and set(value)=={'body_multiplier','modes'}, 'Strict body response options required')
        require(isinstance(value['modes'],(list,tuple)), 'Expected mode sequence')
        for m in value['modes']:
            require(isinstance(m,dict) and set(m)=={'frequency','t60','gain'}, 'Strict response mode required')
        return cls(value['body_multiplier'],tuple(ResponseMode(**m) for m in value['modes']))


class ReducedBowedBody(PassiveBowedBody):
    def __init__(self,definition,options):
        super().__init__(definition)
        self.options=options
        self.extra=tuple(m.coefficients() for m in options.modes)

    def block_state(self,notes,frames):
        return BodyState(np.zeros((1,2)),[np.zeros(2) for _ in (*self.filters,*self.extra)])

    def apply(self,x,state):
        # Keep the inherited path and its floating-point operation order exact.
        y=super().apply(x,state)
        if self.options.body_multiplier!=1:
            y=y*self.options.body_multiplier
        for i,(b,a) in enumerate(self.extra,len(self.filters)):
            v,state.modes[i]=signal.lfilter(b,a,x,zi=state.modes[i])
            y=y+v
        return y

    def transfer(self,frequencies):
        _,feed=signal.sosfreqz(self.feed,worN=frequencies,fs=RATE)
        body=sum(signal.freqz(b,a,worN=frequencies,fs=RATE)[1] for b,a in self.filters)
        total=1+feed*body*self.definition.body_gain.as_dsp_float()*self.options.body_multiplier
        for b,a in self.extra:
            total=total+signal.freqz(b,a,worN=frequencies,fs=RATE)[1]
        return total


class BodyResponseFactory(BowedBodyFactory):
    def __init__(self,options:BodyResponseOptions):
        self.options=options

    @property
    def implementation_id(self):
        return 'submediant.reduced-body-response-v1:'+identity(self.options)

    def create(self,definition):
        return ReducedBowedBody(definition,self.options)


class BodyResponseRuntimeConfig(SourceResponseConfig):
    """Compose opt-in reduced acoustic body correction, not an identified mechanical model.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_body_response_options()``: ``BodyResponseOptions()``.
        * ``get_bowed_body_factory_class()``: ``BodyResponseFactory``."""
    def get_body_response_options(self):
        return BodyResponseOptions()

    def get_bowed_body_factory_class(self):
        return BodyResponseFactory

    def configure(self):
        super().configure()
        self.register_instance(BodyResponseOptions,self.get_body_response_options())
