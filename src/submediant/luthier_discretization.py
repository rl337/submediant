"""Same-model bilinear rate diagnostics; no resampling or instrument fitting."""
from dataclasses import dataclass
import numpy as np
from scipy import signal
from .component_model import require
from .luthier_source_inference import BodyInferenceConfig

@dataclass(frozen=True)
class DiscretizationOptions:
    original_rate: int=24000
    rates: tuple=(24000,48000,96000,192000)
    minimum_relative_sum: float=1e-10
    def __post_init__(self):
        require(self.original_rate==24000 and self.rates==(24000,48000,96000,192000),'Version rate inventory changes')
        require(self.minimum_relative_sum==1e-10,'Version inversion conditioning threshold')

class DiscretizationAnalyzer:
    def __init__(self,options:DiscretizationOptions):self.options=options

    @staticmethod
    def coefficients(squared_frequency,damping,residue,rate):
        t=2*rate;den=t*t+damping*t+squared_frequency
        b=residue[:,None]*t*t*np.array([1.,-2.,1.])[None,:]/den[:,None]
        a=np.column_stack((np.ones(len(den)),2*(squared_frequency-t*t)/den,(t*t-damping*t+squared_frequency)/den))
        return np.column_stack((b,a))

    def recover(self,filters):
        a=np.asarray(filters,dtype=float)
        require(a.ndim==2 and a.shape[1]==6 and len(a)>0 and np.isfinite(a).all(),'Finite biquad rows required')
        require(np.all(a[:,3]==1) and np.allclose(a[:,:3],a[:,0,None]*[1.,-2.,1.],rtol=1e-12,atol=1e-15),'Expected acceleration numerator and normalized denominator')
        q=1-a[:,4]+a[:,5];v=1+a[:,4]+a[:,5];d=1-a[:,5];scale=1+abs(a[:,4])+abs(a[:,5])
        require(np.all(np.minimum.reduce((q/scale,v/scale,d/(1+abs(a[:,5]))))>self.options.minimum_relative_sum),'Ill-conditioned or nonpositive analog inversion')
        t=2*self.options.original_rate;w=t*t*v/q;c=2*t*d/q;r=4*a[:,0]/q
        rebuilt=self.coefficients(w,c,r,self.options.original_rate)
        np.testing.assert_allclose(rebuilt,a,rtol=1e-11,atol=1e-13)
        return w,c,r

    def responses(self,body,hz,receivers):
        w,c,r=self.recover(body.filters);hz=np.asarray(hz,dtype=float)
        require(hz.ndim==1 and len(hz)>0 and np.isfinite(hz).all() and np.all((hz>0)&(hz<self.options.original_rate/2)),'Shared physical frequency grid below original Nyquist')
        actual=body.modal_transfer(hz);rebuilt=self.coefficients(w,c,r,self.options.original_rate)
        modal=np.array([signal.freqz(row[:3],row[3:],worN=hz,fs=self.options.original_rate)[1] for row in rebuilt])
        np.testing.assert_allclose(modal,actual,rtol=1e-8,atol=1e-12)
        omega=2*np.pi*hz
        banks={'continuous':r[:,None]*(-omega**2)/(w[:,None]-omega**2+1j*c[:,None]*omega)}
        for rate in self.options.rates:
            filters=self.coefficients(w,c,r,rate)
            require(all(max(abs(np.roots(row[3:])))<1 for row in filters),'Unstable reconstructed filter')
            banks[str(rate)]=np.array([signal.freqz(row[:3],row[3:],worN=hz,fs=rate)[1] for row in filters])
        propagation=[]
        for receiver in receivers:
            distance=np.linalg.norm(body.positions-receiver,axis=1)
            propagation.append(body.options.reference_distance_m/distance[:,None]*np.exp(-1j*omega[None,:]*(distance[:,None]-body.options.reference_distance_m)/343))
        outputs={name:np.array([np.sum(p*(body.observations@bank),axis=0) for p in propagation]) for name,bank in banks.items()}
        return outputs,dict(maximumModalRoundTripDifference=float(np.max(abs(modal-actual))),minimumSquaredNaturalFrequency=float(w.min()),maximumSquaredNaturalFrequency=float(w.max()),zeroResidueModes=int(np.sum(r==0)))

class DiscretizationConfig(BodyInferenceConfig):
    """Compose same-model bilinear rate diagnostics; no resampling or instrument fitting.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_discretization_options()``: ``DiscretizationOptions()``.
        * ``get_discretization_analyzer_class()``: ``DiscretizationAnalyzer``.

    Examples:
        >>> config = DiscretizationConfig()
        >>> type(config.get_discretization_options()).__name__
        'DiscretizationOptions'"""
    def get_discretization_options(self):return DiscretizationOptions()
    def get_discretization_analyzer_class(self):return DiscretizationAnalyzer
    def configure(self):
        super().configure();self.register_instance(DiscretizationOptions,self.get_discretization_options())
        self.register(DiscretizationAnalyzer,self.get_discretization_analyzer_class(),singleton=True)
