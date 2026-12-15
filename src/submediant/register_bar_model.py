"""Offline conditional cross-pitch calibration with bounded shared decay laws."""
from dataclasses import dataclass,asdict
import numpy as np
from scipy.optimize import least_squares
from .component_model import require,number,integer
from .bar_auto_modeler import AcousticPrior,BarAutoModeler,AutoModelerConfig,FitBudgetExceeded
from .sonic_model import SonicModel,SonicNote


@dataclass(frozen=True)
class RegisterBarLaw:
    gains: tuple[float,...]
    t60_low: tuple[float,...]
    t60_high: tuple[float,...]
    contact_tau_seconds: float
    level: float
    def __post_init__(self):
        low=AcousticPrior(self.gains,self.t60_low,self.contact_tau_seconds,self.level)
        high=AcousticPrior(self.gains,self.t60_high,self.contact_tau_seconds,self.level)
        object.__setattr__(self,'gains',low.gains)
        object.__setattr__(self,'t60_low',low.t60_seconds);object.__setattr__(self,'t60_high',high.t60_seconds)
    def profile(self,pitch):
        integer(pitch,48,71,'declared register pitch');u=(pitch-48)/23
        # Preserve exact equivalence when the register law embeds a constant.
        decay=self.t60_low if self.t60_low==self.t60_high or pitch==48 else self.t60_high if pitch==71 else tuple(float(v) for v in
            np.clip(np.exp((1-u)*np.log(self.t60_low)+u*np.log(self.t60_high)),.06,3.))
        return AcousticPrior(self.gains,decay,self.contact_tau_seconds,self.level)
    @classmethod
    def unpack(cls,x,kind):
        require(kind in ('constant','register'),'Unknown acoustic law')
        # exp(log(bound)) can overshoot by one ULP at an active endpoint.
        low=tuple(float(v) for v in np.clip(np.exp(x[4:7]),.06,3.))
        high=low if kind=='constant' else tuple(float(v) for v in np.clip(np.exp(x[7:10]),.06,3.))
        return cls((1.,float(x[0]),float(x[1])),low,high,10**float(x[2]),float(x[3]))
    def vector(self,kind):
        require(kind in ('constant','register'),'Unknown acoustic law')
        return np.r_[self.gains[1:],np.log10(self.contact_tau_seconds),self.level,
            np.log(self.t60_low),np.log(self.t60_high) if kind=='register' else []]


@dataclass(frozen=True)
class RegisterFitOptions:
    max_nfev: int=40
    max_render_calls: int=32000
    def __post_init__(self):
        integer(self.max_nfev,1,40,'register optimizer budget');integer(self.max_render_calls,1,32000,'actual training render budget')


class RegisterBarFitter:
    implementation_id='submediant.register-decay-diagnostic-v1'
    def __init__(self,modeler: BarAutoModeler,options: RegisterFitOptions):self.modeler,self.options=modeler,options
    def fit(self,request,references,training,cancel=lambda:False):
        prior,geometry=self.modeler.compile(request);data=request.data
        lookup={n['pitch']:n for n in data['notes']};responses={n.pitch:n.response for n in prior.notes}
        require(set(references)==set(lookup) and 2<=len(training)<=24 and len(set(training))==len(training)
            and set(training)<=set(lookup),'Invalid reference/training coverage')
        for pitch,samples in references.items():
            integer(pitch,48,71,'register reference pitch')
            require(isinstance(samples,np.ndarray) and samples.shape==(48000,) and np.isfinite(samples).all()
                and 1e-12<samples@samples and max(abs(samples))<=1,'Invalid two-second reference')
        training=tuple(sorted(training))
        targets={p:self.modeler.features.measure(references[p],lookup[p]['fundamentalHz']) for p in training}
        initial=AcousticPrior(**data['initialAcoustics'])
        starts=(RegisterBarLaw(initial.gains,initial.t60_seconds,initial.t60_seconds,initial.contact_tau_seconds,initial.level),
                RegisterBarLaw((1.,.3,.1),(2.,1.,.5),(2.,1.,.5),.0005,.1))
        calls=0;residual_calls=0;results={}
        for kind in ('constant','register'):
            print('Fitting shared '+kind+' acoustic law',flush=True)
            count=7 if kind=='constant' else 10
            lower=np.r_[.001,.001,-5.,.005,np.full(count-4,np.log(.06))]
            upper=np.r_[1.,1.,-3.,.3,np.full(count-4,np.log(3.))]
            def objective(x):
                nonlocal calls,residual_calls
                if cancel():raise InterruptedError('Register fit cancelled')
                if calls+len(training)>self.options.max_render_calls:raise FitBudgetExceeded('Actual training render budget exhausted')
                residual_calls+=1;law=RegisterBarLaw.unpack(x,kind);rows=[]
                for p in training:
                    if cancel():raise InterruptedError('Register fit cancelled')
                    calls+=1;frequencies=[m.frequency_hz for m in responses[p].modes]
                    samples=self.modeler.renderer.render(law.profile(p).response(frequencies)).samples
                    actual=self.modeler.features.measure(samples,lookup[p]['fundamentalHz'])
                    rows.append((actual['vector']-targets[p]['vector'])*self.modeler.features.scale/np.sqrt(len(training)))
                return np.concatenate(rows)
            fallback=starts[0] if kind=='constant' else RegisterBarLaw(**results['constant']['law'])
            x=fallback.vector(kind)
            try:r=objective(x);loss=float(r@r)
            except FitBudgetExceeded:
                if kind=='constant':raise
                loss=results['constant']['training_loss']
            best=fallback;best_loss=loss;selection='authored-prior' if kind=='constant' else 'embedded-constant-training-fallback'
            trials=[]
            for start in starts:
                before=calls
                try:
                    fitted=least_squares(objective,start.vector(kind),bounds=(lower,upper),max_nfev=self.options.max_nfev,
                        diff_step=1e-3,ftol=1e-5,xtol=1e-5,gtol=1e-5)
                except FitBudgetExceeded:
                    trials.append(dict(status='render-budget-exhausted',render_calls=calls-before));break
                value=float(fitted.fun@fitted.fun)
                trials.append(dict(start=start.vector(kind).tolist(),parameters=fitted.x.tolist(),loss=value,
                    converged=bool(fitted.success),termination=str(fitted.message),nfev=int(fitted.nfev),render_calls=calls-before,
                    at_bounds=[bool(abs(v-lo)<1e-4 or abs(v-hi)<1e-4) for v,lo,hi in zip(fitted.x,lower,upper)]))
                if fitted.success and value<best_loss:best=RegisterBarLaw.unpack(fitted.x,kind);best_loss=value;selection='converged-training-improvement'
            results[kind]=dict(law=asdict(best),training_loss=best_loss,selection=selection,trials=trials,
                parameter_count=count,lower=lower.tolist(),upper=upper.tolist())
            print(kind+' training loss '+str(best_loss),flush=True)
        return dict(candidates=results,training=list(training),geometry=geometry,actual_training_render_calls=calls,
            actual_residual_calls=residual_calls,implementation=self.implementation_id,primary='register')
    def evaluate(self,law,ratios,hits):
        rows=[]
        for hit in hits:
            response=law.profile(hit.pitch).response(np.asarray(ratios)*hit.measured_f0)
            rows.append(dict(pitch=hit.pitch,**self.modeler.metrics(response,hit.samples,hit.measured_f0)))
        return dict(mean_loss=float(np.mean([r['loss'] for r in rows])),rows=rows)
    def model(self,law,ratios,source_identity,model_id):
        notes=tuple(SonicNote(p,law.profile(p).response(np.asarray(ratios)*440*2**((p-69)/12))) for p in range(48,72))
        return SonicModel(model_id,notes,source_identity,
            'Explicit equal-temperament C3–B4 bank from an exploratory shared acoustic law. Geometry and recordings previously examined; no independent validation or measured dimensions. Velocity is linear amplitude only.')


class RegisterBarConfig(AutoModelerConfig):
    """Compose offline conditional cross-pitch calibration with bounded shared decay laws.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_register_fitter_class()``: ``RegisterBarFitter``.
        * ``get_register_fit_options()``: ``RegisterFitOptions()``.

    Examples:
        >>> config = RegisterBarConfig()
        >>> type(config.get_register_fit_options()).__name__
        'RegisterFitOptions'"""
    def get_register_fitter_class(self):return RegisterBarFitter
    def get_register_fit_options(self):return RegisterFitOptions()
    def configure(self):
        super().configure()
        self.register_instance(RegisterFitOptions,self.get_register_fit_options())
        self.register(RegisterBarFitter,self.get_register_fitter_class(),singleton=True)
