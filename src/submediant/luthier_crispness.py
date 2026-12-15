"""Causal shelf and onset-local brightness diagnostics, outside native synthesis."""
from dataclasses import dataclass
import numpy as np
from scipy import signal
from .component_model import require
from .luthier_spectral_balance import SpectralBalanceConfig,SpectralBalanceAnalyzer
from .luthier_violin_candidate import ViolinFitAnalyzer


@dataclass(frozen=True)
class CrispnessOptions:
    attack_cutoff: float=2500.
    attack_window: int=1024
    attack_hop: int=256
    attack_last_start: int=1792
    def __post_init__(self):
        require((self.attack_cutoff,self.attack_window,self.attack_hop,self.attack_last_start)==(2500.,1024,256,1792),'Version crispness protocol changes')


class CrispnessAnalyzer:
    def __init__(self,options:CrispnessOptions,spectra:ViolinFitAnalyzer,balance:SpectralBalanceAnalyzer):self.options=options;self.spectra=spectra;self.balance=balance
    @staticmethod
    def validate(x):
        x=np.asarray(x,dtype=float);require(x.shape==(4,24000) and np.isfinite(x).all(),'Four finite one-second receiver waves required');return x
    @staticmethod
    def shelf_coefficients(corner,boost):
        require(np.isfinite([corner,boost]).all() and 100<=corner<=6000 and 0<=boost<=12,'Bounded shelf required')
        t=48000.;w=t*np.tan(np.pi*corner/24000);g=10**(boost/20)
        return np.array([g*t+w,w-g*t])/(t+w),np.array([1.,(w-t)/(w+t)])
    @staticmethod
    def filtered(x,b,a,steady):
        if steady:
            zi=signal.lfilter_zi(b,a)[None,:]*x[:,0,None]
            return signal.lfilter(b,a,x,axis=1,zi=zi)[0]
        return signal.lfilter(b,a,x,axis=1)
    def shelf(self,waves,corner,boost,steady=True):
        x=self.validate(waves)
        b,a=self.shelf_coefficients(corner,boost)
        if boost==0:return x.copy()
        return self.filtered(x,b,a,steady)
    def attack(self,waves,duration_ms,amount,steady=True,broadband=False):
        x=self.validate(waves);require(duration_ms in (20,40,80,120) and amount in (0.,.5,1.,2.),'Registered attack grid required')
        if amount==0:return x.copy()
        t=np.arange(24000)/24000;duration=duration_ms/1000
        gate=np.where(t<duration,np.sin(np.pi*np.minimum(t/duration,1))**2,0)
        w=48000*np.tan(np.pi*self.options.attack_cutoff/24000);b=np.array([48000.,-48000.])/(48000+w);a=np.array([1.,(w-48000)/(w+48000)])
        detail=x if broadband else self.filtered(x,b,a,steady)
        return x+amount*gate[None,:]*detail
    def normalize(self,waves,baseline):
        waves=self.validate(waves);base=self.validate(baseline);y,gain=self.balance.preserve_energy(waves,base)
        require(.01<=gain<=100,'Diagnostic normalization outside numerical bounds');return y,gain
    def attack_powers(self,x):
        x=np.asarray(x);require(x.shape in ((24000,),(24000,1),(24000,2)) and np.isfinite(x).all(),'Bounded reference required')
        if x.ndim==1:x=x[:,None]
        starts=list(range(0,self.options.attack_last_start+1,self.options.attack_hop))
        return np.mean([self.spectra.spectra.powers(x[:,ch],self.options.attack_window,starts) for ch in range(x.shape[1])],axis=0)
    def measure(self,reference,waves):
        x=self.validate(waves);rp=self.attack_powers(reference);energy=rp.sum(axis=1);require(energy.sum()>1e-30,'Silent reference attack')
        weights=energy/energy.sum();sustain_ref=self.spectra.power(reference);require(sustain_ref.sum()>1e-30,'Silent reference sustain')
        attacks=[];sustains=[];temporal=[];attack_totals=[]
        for y in x:
            qp=self.attack_powers(y);qe=qp.sum(axis=1);loss=[]
            for r,q,e in zip(rp,qp,energy):
                loss.append(self.spectra.loss(r/e,q/q.sum() if q.sum()>1e-30 else None) if e>1e-30 else 0.)
            attacks.append(float(weights@loss));q=self.spectra.power(y);sustains.append(self.spectra.loss(sustain_ref/sustain_ref.sum(),q/q.sum() if q.sum()>1e-30 else None))
            temporal.append(self.spectra.loss(weights,qe/qe.sum() if qe.sum()>1e-30 else None));attack_totals.append(float(qe.sum()/energy.sum()))
        a=float(np.mean(attacks));s=float(np.mean(sustains))
        return dict(loss=.5*(a+s),attackLoss=a,sustainLoss=s,attackEnergyShapeLoss=float(np.mean(temporal)),attackPowerRatio=float(np.mean(attack_totals)),referenceAttackWindowWeights=weights.tolist())


class CrispnessConfig(SpectralBalanceConfig):
    """Compose causal shelf and onset-local brightness diagnostics, outside native synthesis.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_crispness_options()``: ``CrispnessOptions()``.
        * ``get_crispness_analyzer_class()``: ``CrispnessAnalyzer``.

    Examples:
        >>> config = CrispnessConfig()
        >>> type(config.get_crispness_options()).__name__
        'CrispnessOptions'"""
    def get_crispness_options(self):return CrispnessOptions()
    def get_crispness_analyzer_class(self):return CrispnessAnalyzer
    def configure(self):
        super().configure();self.register_instance(CrispnessOptions,self.get_crispness_options())
        self.register(CrispnessAnalyzer,self.get_crispness_analyzer_class(),singleton=True)
