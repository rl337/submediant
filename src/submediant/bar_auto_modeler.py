"""Offline, bounded physical-hypothesis compilation and acoustic calibration."""
from dataclasses import dataclass,asdict
import math
import numpy as np
from scipy.optimize import least_squares
from .component_model import require,integer,number,identifier
from .instrument_description import parse_json,fields,canonical_json
from .sonic_model import SonicModel,SonicNote,evidence,hash_value,digest
from .bar_geometry import UndercutShape,FreeBarSolver
from .struck_bar_response import EffectiveMode,StruckBarResponse,StruckBarRenderer
from .marimba_transfer import MarimbaFeatures,MarimbaStudyConfig
from .instrument_timbre import InstrumentTimbreAnalyzer

PARAMETERS=('gain2','gain3','t60_1','t60_2','t60_3','log10_contact_tau','level')
LOWER=np.array([.001,.001,.06,.06,.06,-5,.005])
UPPER=np.array([1.,1.,3.,3.,3.,-3,.3])
UNKNOWN=('length','width','outerThickness','density','elasticModulus')


@dataclass(frozen=True)
class AcousticPrior:
    gains: tuple[float,...]
    t60_seconds: tuple[float,...]
    contact_tau_seconds: float
    level: float
    def __post_init__(self):
        for name,lo,hi in (('gains',.001,1),('t60_seconds',.06,3)):
            values=getattr(self,name)
            require(isinstance(values,(list,tuple)) and len(values)==3,'Expected three '+name)
            for v in values:number(v,lo,hi,name)
            object.__setattr__(self,name,tuple(values))
        require(self.gains[0]==1,'Fundamental is amplitude reference')
        number(self.contact_tau_seconds,1e-5,1e-3,'contact time');number(self.level,.005,.3,'level')
    def vector(self):return np.array([*self.gains[1:],*self.t60_seconds,math.log10(self.contact_tau_seconds),self.level])
    @classmethod
    def from_vector(cls,x):return cls((1.,float(x[0]),float(x[1])),tuple(float(v) for v in x[2:5]),10**float(x[5]),float(x[6]))
    def response(self,frequencies):
        return StruckBarResponse(tuple(EffectiveMode(float(hz),self.level*g,t) for hz,g,t in zip(frequencies,self.gains,self.t60_seconds)),
            self.contact_tau_seconds,'Geometry constrains modal frequencies. Contact, amplitudes and damping are effective acoustic coefficients; no material or coupling identification.')


@dataclass(frozen=True)
class ModelRequest:
    """Validated wire document retained canonically, with typed accessors."""
    json: str
    def __post_init__(self):
        d=parse_json(self.json)
        fields(d,('format','version','modelId','physicalModel','notes','initialAcoustics','initialEvidence','maxEvaluations'),'model request')
        require(d['format']=='submediant.bar-model-request' and type(d['version']) is int and d['version']==1,'Unsupported request format')
        identifier(d['modelId']);integer(d['maxEvaluations'],1,40,'fit evaluation limit');evidence(d['initialEvidence'])
        p=d['physicalModel'];fields(p,('family','boundary','shape','shapeEvidence','scalePolicy','unknownDimensions'),'physical model')
        require(p['family']=='undercut-elastic-bar' and p['boundary']=='free-free' and p['scalePolicy']=='declared-fundamental','Unsupported physical behavior')
        fields(p['shape'],('depth_fraction','span_fraction','flat_fraction'),'normalized shape')
        UndercutShape(**p['shape'])
        fields(p['shapeEvidence'],('unit','classification','source'),'shape evidence')
        require(p['shapeEvidence']['unit']=='fraction' and p['shapeEvidence']['classification'] in ('inferred-effective','authored-prior','measured'),'Invalid shape provenance')
        evidence(p['shapeEvidence']['source'])
        fields(p['unknownDimensions'],UNKNOWN,'dimensional unknowns')
        require(all(v is None for v in p['unknownDimensions'].values()),'This version supports normalized shape and declared pitch only; dimensional scaling is not implemented')
        fields(d['initialAcoustics'],('gains','t60_seconds','contact_tau_seconds','level'),'initial acoustics');AcousticPrior(**d['initialAcoustics'])
        require(isinstance(d['notes'],list) and 1<=len(d['notes'])<=24,'Expected 1–24 notes')
        pitches=[]
        for n in d['notes']:
            fields(n,('pitch','fundamentalHz','frequencyEvidence','reference'),'note')
            integer(n['pitch'],0,127,'MIDI pitch');number(n['fundamentalHz'],100,600,'fundamental Hz');evidence(n['frequencyEvidence']);pitches.append(n['pitch'])
            r=n['reference']
            if r is not None:
                fields(r,('path','sha256','source','license','processing'),'reference')
                evidence(r['path']);hash_value(r['sha256'])
                for key in ('source','license','processing'):evidence(r[key])
        require(len(set(pitches))==len(pitches),'Duplicate pitch')
        d['notes'].sort(key=lambda n:n['pitch']);object.__setattr__(self,'json',canonical_json(d))
    @property
    def data(self):return parse_json(self.json)
    @property
    def identity(self):return digest(self.data)


class FitBudgetExceeded(RuntimeError):pass


@dataclass(frozen=True)
class AutoModelerOptions:
    max_residual_calls: int=24000
    def __post_init__(self):integer(self.max_residual_calls,1,24000,'actual fit work budget')


class BarAutoModeler:
    implementation_id='submediant.bar-auto-modeler-v1'
    def __init__(self,solver: FreeBarSolver,renderer: StruckBarRenderer,features: MarimbaFeatures,options: AutoModelerOptions,timbre: InstrumentTimbreAnalyzer):
        self.solver,self.renderer,self.features,self.options=solver,renderer,features,options
        self.timbre=timbre
    def compile(self,request):
        require(isinstance(request,ModelRequest),'Expected validated model request');d=request.data
        shape=UndercutShape(**d['physicalModel']['shape'])
        coarse=self.solver.solve(shape,64,3);fine=self.solver.solve(shape,128,3)
        error=1200*np.log2(fine.ratios/coarse.ratios)
        require(max(abs(error))<3,'Geometry is not mesh-qualified')
        prior=AcousticPrior(**d['initialAcoustics']);notes=[]
        for n in d['notes']:
            # No hidden pruning: every mode is preflighted before any synthesis.
            response=prior.response(fine.ratios*n['fundamentalHz']);notes.append(SonicNote(n['pitch'],response))
        model=SonicModel(d['modelId'],tuple(notes),request.identity,'Uncalibrated prior: geometry-derived ratios, declared fundamental anchors and explicit authored acoustic coefficients. Exact pitches only.')
        return model,dict(ratios=fine.ratios.tolist(),mesh_cents=error.tolist(),solver=self.solver.implementation_id,
            omitted=['shear','torsion','supports','radiation','resonator coupling','material identification','velocity-dependent timbre'])
    def metrics(self,response,samples,f0):
        reference=self.features.measure(samples,f0)
        rendered=self.renderer.render(response).samples;predicted=self.features.measure(rendered,f0)
        residual=(predicted['vector']-reference['vector'])*self.features.scale
        def portable(value):return {k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in value.items() if k!='vector'}
        return dict(loss=float(residual@residual),absolute_l1_pp=float(100*np.abs(predicted['absolute']-reference['absolute']).sum()),
            relative_l1_pp=float(100*np.abs(predicted['relative']-reference['relative']).sum()),
            rms_error_db=float(predicted['rms_db']-reference['rms_db']),late_error_db=(predicted['late_db']-reference['late_db']).tolist(),
            reference=portable(reference),predicted=portable(predicted),peak=float(abs(rendered).max()),frames=len(rendered),
            timbre=self.timbre.compare_render(samples,rendered,sample_rate=24000,fundamental_hz=f0,
                partial_ratios=tuple(m.frequency_hz/f0 for m in response.modes),anchor_source='declared reference f0; candidate modal ratios, not measured mode identities'))
    def fit(self,request,references,cancel=lambda:False):
        prior,geometry=self.compile(request);d=request.data
        require(set(references)=={n.pitch for n in prior.notes},'Reference coverage must exactly match request')
        for samples in references.values():
            require(isinstance(samples,np.ndarray) and samples.shape==(48000,) and samples.dtype.kind=='f'
                and np.isfinite(samples).all() and np.max(np.abs(samples))<=1 and samples@samples>1e-12,'Expected finite non-silent two-second mono reference')
        calls=0;rows=[];notes=[]
        initial=AcousticPrior(**d['initialAcoustics']).vector()
        for old,n in zip(prior.notes,d['notes']):
            if cancel():raise InterruptedError('Model fitting cancelled')
            target=references[n['pitch']];f0=n['fundamentalHz'];frequencies=[m.frequency_hz for m in old.response.modes]
            baseline=self.metrics(old.response,target,f0);reference=self.features.measure(target,f0)
            starts=(initial,np.array([.1,.03,1.,.4,.2,-4.,.15]),np.array([.3,.1,2.,1.,.5,-3.3,.1]))
            trials=[];selected=initial;best=baseline['loss'];status='prior-retained-no-improvement'
            for start in starts:
                before=calls
                def residual(x):
                    nonlocal calls
                    if cancel():raise InterruptedError('Model fitting cancelled')
                    if calls>=self.options.max_residual_calls:raise FitBudgetExceeded('Actual residual/render call budget exhausted')
                    calls+=1
                    actual=self.features.measure(self.renderer.render(AcousticPrior.from_vector(x).response(frequencies)).samples,f0)
                    return (actual['vector']-reference['vector'])*self.features.scale
                try:
                    result=least_squares(residual,start,bounds=(LOWER,UPPER),max_nfev=d['maxEvaluations'],diff_step=1e-3,ftol=1e-5,xtol=1e-5,gtol=1e-5)
                except FitBudgetExceeded:
                    trials.append(dict(status='budget-exhausted',actual_residual_calls=calls-before));break
                loss=float(result.fun@result.fun)
                trials.append(dict(start=start.tolist(),parameters=result.x.tolist(),loss=loss,converged=bool(result.success),
                    termination=str(result.message),nfev=int(result.nfev),actual_residual_calls=calls-before,
                    bounds=[dict(name=name,at_bound=bool(abs(v-lo)<1e-4 or abs(v-hi)<1e-4),value=float(v),lower=float(lo),upper=float(hi)) for name,v,lo,hi in zip(PARAMETERS,result.x,LOWER,UPPER)]))
                if result.success and loss<best:selected=result.x;best=loss;status='calibrated-in-sample'
            response=old.response if status=='prior-retained-no-improvement' else AcousticPrior.from_vector(selected).response(frequencies)
            notes.append(SonicNote(n['pitch'],response))
            rows.append(dict(pitch=n['pitch'],status=status,baseline=baseline,fitted=self.metrics(response,target,f0),trials=trials))
        model=SonicModel(d['modelId'],tuple(notes),request.identity,'Exploratory exact-pitch acoustic calibration; report records per-pitch prior fallbacks. All fitting recordings are in-sample. Two-second observation; longer tails unvalidated; dimensions and coupling unknown.')
        return model,dict(implementation=self.implementation_id,geometry=geometry,rows=rows,actual_residual_calls=calls,
            actual_metric_render_calls=2*len(rows),max_residual_calls=self.options.max_residual_calls,
            qualification='Fixed geometry, three starts per pitch. Contact/gain/decay are confounded effective coefficients; this is not a learned cross-pitch law or held-out validation.',
            objective=self.features.implementation_id,model_identity=model.identity,request=request.data)


class AutoModelerConfig(MarimbaStudyConfig):
    """Compose offline, bounded physical-hypothesis compilation and acoustic calibration.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_bar_solver_class()``: ``FreeBarSolver``.
        * ``get_auto_modeler_class()``: ``BarAutoModeler``.
        * ``get_auto_modeler_options()``: ``AutoModelerOptions()``.

    Examples:
        >>> config = AutoModelerConfig()
        >>> type(config.get_auto_modeler_options()).__name__
        'AutoModelerOptions'"""
    def get_bar_solver_class(self):return FreeBarSolver
    def get_auto_modeler_class(self):return BarAutoModeler
    def get_auto_modeler_options(self):return AutoModelerOptions()
    def configure(self):
        super().configure()
        self.register(FreeBarSolver,self.get_bar_solver_class(),singleton=True)
        self.register_instance(AutoModelerOptions,self.get_auto_modeler_options())
        self.register(BarAutoModeler,self.get_auto_modeler_class(),singleton=True)
