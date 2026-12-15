"""Experimental coupled-coordinate radiation proxy and direct-path ablation."""
from dataclasses import dataclass,field,asdict
import numpy as np
from scipy import signal,optimize
from .component_model import number,require,identity,RATE
from .audio_component import ComponentState
from .bowed_dsp import BowedBodyFactory
from .luthier_body_response import BodyResponseOptions,ReducedBowedBody,BodyResponseRuntimeConfig


@dataclass(frozen=True)
class CavityProxy:
    plate_hz: float=500.
    air_hz: float=280.
    coupling: float=.2
    t60: float=.12
    plate_weight: float=.25

    def __post_init__(self):
        number(self.plate_hz,350,700,'Plate-like frequency')
        number(self.air_hz,180,380,'Air-like frequency')
        number(self.coupling,0,.5,'Generalized coupling')
        number(self.t60,.02,.3,'Uncoupled amplitude damping setting')
        number(self.plate_weight,.1,1,'Relative plate radiation proxy')

    def continuous(self):
        wp=2*np.pi*self.plate_hz;wa=2*np.pi*self.air_hz;gamma=np.log(1000)/self.t60;r=self.plate_weight;k=self.coupling
        if k==0:return np.array([-r*wp,0.]),np.array([1.,2*gamma,wp*wp])
        denominator=np.convolve([1.,2*gamma,wp*wp],[1.,2*gamma,wa*wa])
        denominator[-1]-=k*k*wp*wp*wa*wa
        numerator=np.array([-r*wp,-2*r*wp*gamma,wp*(-r*wa*wa+k*wp*wa),0.])
        return numerator,denominator

    def compile(self):
        num,den=self.continuous();z,p,k=signal.tf2zpk(num,den)
        z,p,k=signal.bilinear_zpk(z,p,k,fs=RATE)
        require(np.isfinite(p).all() and np.all(abs(p)<1),'Unstable discrete cavity proxy')
        sos=signal.zpk2sos(z,p,k)
        f=np.linspace(0,RATE/2,8193);v=abs(signal.sosfreqz(sos,worN=f,fs=RATE)[1]);peak=float(v.max())
        for i in np.where((v[1:-1]>v[:-2])&(v[1:-1]>v[2:]))[0]+1:
            opt=optimize.minimize_scalar(lambda x:-float(abs(signal.sosfreqz(sos,worN=[x],fs=RATE)[1][0])),bounds=(f[i-1],f[i+1]),method='bounded')
            peak=max(peak,-float(opt.fun))
        require(np.isfinite(peak) and peak>1e-12,'Negligible cavity proxy')
        sos[0,:3]/=peak
        require(np.isfinite(sos).all(),'Nonfinite normalized cavity coefficients')
        return sos,dict(rawPeak=peak,normalization=1/peak,discretePoles=[[float(x.real),float(x.imag)] for x in p])


@dataclass(frozen=True)
class HollowBodyOptions:
    base: BodyResponseOptions=field(default_factory=BodyResponseOptions)
    direct_gain: float=1.
    cavity: CavityProxy|None=None
    cavity_gain: float=0.

    def __post_init__(self):
        require(type(self.base) is BodyResponseOptions,'Expected fixed body response')
        number(self.direct_gain,0,1,'Pitched direct coefficient')
        number(self.cavity_gain,-1,1,'Cavity correction polarity/gain')
        require((self.cavity is None and self.cavity_gain==0) or (type(self.cavity) is CavityProxy and self.cavity_gain!=0),'Use None for disabled cavity')

    def payload(self):return asdict(self)

    @classmethod
    def parse(cls,v):
        require(isinstance(v,dict) and set(v)=={'base','direct_gain','cavity','cavity_gain'},'Strict hollow-body options required')
        c=v['cavity']
        if c is not None:require(isinstance(c,dict) and set(c)==set(CavityProxy.__dataclass_fields__),'Strict cavity proxy required')
        return cls(BodyResponseOptions.parse(v['base']),v['direct_gain'],CavityProxy(**c) if c is not None else None,v['cavity_gain'])


@dataclass
class HollowBodyState(ComponentState):
    body: ComponentState
    cavity: np.ndarray
    def close(self):self.body.close();self.cavity=np.empty((0,2))


class HollowBowedBody(ReducedBowedBody):
    def __init__(self,definition,options):
        super().__init__(definition,options.base);self.hollow=options
        self.cavity_sos,self.cavity_evidence=options.cavity.compile() if options.cavity else (np.empty((0,6)),None)

    def block_state(self,notes,frames):
        return HollowBodyState(super().block_state(notes,frames),np.zeros((len(self.cavity_sos),2)))

    def apply(self,x,state):
        y=super().apply(x,state.body)
        if self.hollow.direct_gain!=1:y=y+(self.hollow.direct_gain-1)*x
        if self.hollow.cavity is not None:
            c,state.cavity=signal.sosfilt(self.cavity_sos,x,zi=state.cavity)
            y=y+self.hollow.cavity_gain*c
        return y

    def transfer(self,frequencies):
        y=super().transfer(frequencies)+(self.hollow.direct_gain-1)
        if self.hollow.cavity is not None:y=y+self.hollow.cavity_gain*signal.sosfreqz(self.cavity_sos,worN=frequencies,fs=RATE)[1]
        return y


class HollowBodyFactory(BowedBodyFactory):
    def __init__(self,options:HollowBodyOptions):self.options=options
    @property
    def implementation_id(self):return 'submediant.hollow-body-proxy-v1:'+identity(self.options)
    def create(self,definition):return HollowBowedBody(definition,self.options)


class HollowBodyRuntimeConfig(BodyResponseRuntimeConfig):
    """Compose experimental coupled-coordinate radiation proxy and direct-path ablation.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_hollow_body_options()``: ``HollowBodyOptions()``.
        * ``get_bowed_body_factory_class()``: ``HollowBodyFactory``."""
    def get_hollow_body_options(self):return HollowBodyOptions()
    def get_bowed_body_factory_class(self):return HollowBodyFactory
    def configure(self):
        super().configure();self.register_instance(HollowBodyOptions,self.get_hollow_body_options())


@dataclass(frozen=True)
class ReflectionProxy:
    kind: str='early'
    decay_seconds: float=.2
    wet: float=0.

    def __post_init__(self):
        require(self.kind in ('early','diffuse'),'Unknown reflection proxy')
        number(self.decay_seconds,.05,.4,'Reflection weight decay setting')
        number(self.wet,0,.5,'Reflection mix')

    def impulse(self):
        if self.kind=='early':
            frames=np.rint(np.array([12,19,31,43,59,73,89])*RATE/1000).astype(int)
            h=np.zeros(frames[-1]+1);h[frames]=10**(-3*frames/(RATE*self.decay_seconds));h/=sum(abs(h))
        else:
            # Fixed deterministic diffuse-tail hypothesis, not a measured room IR.
            t=np.arange(int(.6*RATE))/RATE
            h=np.random.default_rng(337).normal(size=len(t))*10**(-3*t/self.decay_seconds)
            h=signal.sosfilt(signal.butter(2,4000,fs=RATE,output='sos'),h)
            h[:int(.03*RATE)]=0
            peak=float(abs(np.fft.rfft(h,131072)).max());require(peak>1e-12,'Silent room proxy');h/=peak
        return h

    def apply(self,x):
        if self.wet==0:return x.copy()
        return x+self.wet*signal.fftconvolve(x,self.impulse(),mode='full')[:len(x)]

    def peak_upper_bound(self):
        h=self.impulse()
        # Between DFT samples |dH/domega| <= sum(n*abs(h[n])). The rFFT
        # includes DC/Nyquist, so every frequency is within pi/N of a sample.
        nfft=131072
        sampled=float(abs(np.fft.rfft(h,nfft)).max())
        derivative=float(np.dot(np.arange(len(h)),abs(h)))
        return min(float(sum(abs(h))),sampled+np.pi/nfft*derivative)
