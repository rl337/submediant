"""Training-only coordinate diagnostics; no accepted instrument equalization."""
from dataclasses import dataclass
import numpy as np
from scipy import signal,ndimage
from .component_model import require
from .luthier_violin_candidate import ViolinCandidateConfig,ViolinFitAnalyzer
from .bowed_pulse import PulseEnvelope,PulseResponse


@dataclass(frozen=True)
class SpectralBalanceOptions:
    knots: int=12
    maximum_db: float=12.
    taps: int=1025
    regularization: float=.02
    def __post_init__(self):
        require((self.knots,self.maximum_db,self.taps,self.regularization)==(12,12.,1025,.02),'Version diagnostic balance protocol changes')


class SpectralBalanceAnalyzer:
    def __init__(self,options:SpectralBalanceOptions,analysis:ViolinFitAnalyzer,pulse:PulseEnvelope):self.options=options;self.analysis=analysis;self.pulse=pulse
    def nodes(self,coordinate):
        require(coordinate in ('frequency','harmonic'),'Unknown diagnostic coordinate')
        return np.geomspace(100,3600,self.options.knots) if coordinate=='frequency' else np.geomspace(.5,24,self.options.knots)
    def design(self,hz,f0,coordinate):
        require(np.isfinite(f0) and 50<=f0<=2000,'Supported reference frequency required')
        nodes=np.log(self.nodes(coordinate));x=np.log(np.maximum(hz/(f0 if coordinate=='harmonic' else 1),1e-6))
        return np.column_stack([np.interp(x,nodes,row) for row in np.eye(len(nodes))])
    def fit(self,observations,coordinate):
        """Caller supplies training rows only; each has reference, model, f0 and weight."""
        hz=np.fft.rfftfreq(8192,1/24000);domain=(hz>=30)&(hz<=3600);matrices=[];targets=[]
        for reference,model,f0,weight in observations:
            require(weight>0 and np.isfinite(weight),'Positive training weight required')
            for p in (reference,model):require(p.shape==(4097,) and np.isfinite(p).all() and np.all(p>=0) and p.sum()>1e-30,'Finite positive spectrum required')
            r=ndimage.gaussian_filter1d(reference/reference.sum(),2);q=ndimage.gaussian_filter1d(model/model.sum(),2)
            floor=max(float(r.max())*1e-6,1e-10)
            target=np.clip(.5*np.log((r+floor)/(q+floor)),-np.log(10)*self.options.maximum_db/20,np.log(10)*self.options.maximum_db/20)
            importance=np.sqrt(weight*(r[domain]/r[domain].sum()+.001/domain.sum()))
            matrices.append(self.design(hz[domain],f0,coordinate)*importance[:,None]);targets.append(target[domain]*importance)
        require(len(matrices)>0,'Training observations required')
        coverage=np.sum(np.vstack(matrices)**2,axis=0);active=coverage>1e-10
        curvature=np.diff(np.eye(self.options.knots),2,axis=0)
        matrix=np.vstack([*matrices,np.sqrt(self.options.regularization)*curvature,.001*np.eye(self.options.knots)])
        values=np.zeros(self.options.knots)
        values[active]=np.linalg.lstsq(matrix[:,active],np.r_[np.concatenate(targets),np.zeros(len(curvature)+self.options.knots)],rcond=None)[0]
        return dict(db=np.clip(values*20/np.log(10),-self.options.maximum_db,self.options.maximum_db).tolist(),coverage=coverage.tolist(),activeKnots=active.tolist(),nodes=self.nodes(coordinate).tolist())
    def coefficients(self,f0,coordinate,db,strength):
        hz=np.linspace(0,12000,4097);taper=np.clip((hz-30)/70,0,1)*np.clip((3600-hz)/300,0,1)
        gains=10**(self.design(hz,f0,coordinate)@db*strength*taper/20)
        fir=signal.firwin2(self.options.taps,hz,gains,fs=24000,window='hann')
        return fir,hz,gains
    def filter(self,waves,f0,coordinate,db,strength):
        x=np.asarray(waves);db=np.asarray(db,dtype=float);require(x.shape==(4,24000) and np.isfinite(x).all(),'Four complete observer waves required')
        require(np.asarray(db).shape==(self.options.knots,) and np.isfinite(db).all() and np.max(abs(db))<=self.options.maximum_db+1e-10,'Bounded frozen curve required')
        require(0<=strength<=1,'Bounded diagnostic strength required')
        if strength==0:return x.copy()
        fir,_,_=self.coefficients(f0,coordinate,db,strength);delay=(len(fir)-1)//2
        return signal.fftconvolve(x,fir[None,:],axes=1)[:,delay:delay+24000]
    @staticmethod
    def preserve_energy(waves,baseline):
        energy=float(np.sum(np.asarray(waves)**2));target=float(np.sum(np.asarray(baseline)**2))
        require(np.isfinite([energy,target]).all() and energy>1e-30 and target>1e-30,'Finite nonzero diagnostic observations required')
        gain=float(np.sqrt(target/energy));return waves*gain,gain
    def texture(self,drive,rate,mix,steady=False):
        require(np.asarray(drive).shape==(24000,) and np.isfinite(drive).all(),'One-second drive required')
        if mix==0:return drive.copy()
        response=PulseResponse(rate_hz=rate,clone_gain=mix,steady=steady)
        return drive*(1+mix*self.pulse.cycle(response,np.arange(len(drive))))


class SpectralBalanceConfig(ViolinCandidateConfig):
    """Compose training-only coordinate diagnostics; no accepted instrument equalization.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_spectral_balance_options()``: ``SpectralBalanceOptions()``.
        * ``get_spectral_balance_analyzer_class()``: ``SpectralBalanceAnalyzer``.
        * ``get_pulse_envelope_class()``: ``PulseEnvelope``.

    Examples:
        >>> config = SpectralBalanceConfig()
        >>> type(config.get_spectral_balance_options()).__name__
        'SpectralBalanceOptions'"""
    def get_spectral_balance_options(self):return SpectralBalanceOptions()
    def get_spectral_balance_analyzer_class(self):return SpectralBalanceAnalyzer
    def get_pulse_envelope_class(self):return PulseEnvelope
    def configure(self):
        super().configure();self.register_instance(SpectralBalanceOptions,self.get_spectral_balance_options())
        self.register(PulseEnvelope,self.get_pulse_envelope_class(),singleton=True)
        self.register(SpectralBalanceAnalyzer,self.get_spectral_balance_analyzer_class(),singleton=True)
