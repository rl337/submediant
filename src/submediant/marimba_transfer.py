"""Offline two-prior marimba comparison with explicit fitted acoustic coefficients."""
from dataclasses import dataclass,asdict
import math
import numpy as np
from scipy.optimize import least_squares
from pyiv import Config
from .component_model import RATE,integer,number,require,identity
from .spectral_energy import BandAnalysisConfig,BandAnalysisOptions,BandEnergyAnalyzer,partition
from .struck_bar_response import EffectiveMode,StruckBarResponse,StruckBarRenderer
from .xylophone_compiler import BEAM_ROOTS
from .instrument_timbre import InstrumentTimbreAnalyzer,TimbreAnalysisConfig

RELATIVE_CENTERS=(.5,.75,1.,1.5,2.,3.,4.,6.,8.,10.,12.)
TRAIN=(60,62,64,65,67,69)
VALIDATION=(61,63,66,68,70,71)
TEST=tuple(range(48,60))
PRIORS=('uniform-beam','tuned-marimba')


@dataclass(frozen=True)
class MarimbaProfile:
    prior: str
    gains: tuple[float,...]
    t60_seconds: tuple[float,...]
    contact_tau_seconds: float
    level: float
    tuning_cents: float
    def __post_init__(self):
        require(self.prior in PRIORS,'Unsupported modal prior')
        for name,lo,hi in (('gains',.001,1),('t60_seconds',.06,3)):
            values=getattr(self,name)
            require(isinstance(values,(tuple,list)) and len(values)==3,'Expected three modal coefficients')
            for v in values:number(v,lo,hi,name)
            object.__setattr__(self,name,tuple(values))
        require(self.gains[0]==1,'Fundamental participation is the reference')
        number(self.contact_tau_seconds,1e-5,1e-3,'effective contact time')
        number(self.level,.005,.5,'effective level');number(self.tuning_cents,-50,50,'training tuning')
    @property
    def ratios(self):return (1.,4.,10.) if self.prior=='tuned-marimba' else tuple((r/BEAM_ROOTS[0])**2 for r in BEAM_ROOTS[:3])
    def response(self,pitch):
        integer(pitch,48,71,'study pitch')
        f0=440*2**((pitch-69)/12)*2**(self.tuning_cents/1200)
        modes=[]
        for ratio,gain,t60 in zip(self.ratios,self.gains,self.t60_seconds):
            hz=f0*ratio;alias=max(0,min(1,(.98*RATE/2-hz)/(.08*RATE/2)))
            if alias:modes.append(EffectiveMode(hz,self.level*gain*alias,t60))
        return StruckBarResponse(tuple(modes),self.contact_tau_seconds,
            'Audio-only yarn/mf combined bar, resonator and capture response. Ratios are priors; participation, decay and contact are effective fits. Geometry and coupling unknown.')


class MarimbaFeatures:
    implementation_id='submediant.marimba-two-second-11-absolute-11-relative-v1'
    def __init__(self,analyzer: BandEnergyAnalyzer):
        self.analyzer=analyzer
        self.scale=np.sqrt(np.r_[np.full(8,.25/8),np.full(11,.25/11),np.full(11,.25/11),.25])
        self.weights={}
    def measure(self,samples,f0):
        number(f0,100,600,'analysis fundamental')
        window=np.zeros(48000);window[:min(len(samples),len(window))]=samples[:len(window)]
        energy=float(window@window);require(energy>1e-20,'Silent response')
        analysis=self.analyzer.analyze_samples(window,sample_rate=RATE)
        absolute=analysis.composition_share;spectrum=analysis.mean_power_spectrum
        hz=np.fft.rfftfreq(self.analyzer.options.window_frames,1/RATE);ratios=hz/f0
        covered=(ratios>=.5)&(ratios<=12)
        if f0 not in self.weights:
            options=BandAnalysisOptions(centers_hz=tuple(c*f0 for c in RELATIVE_CENTERS),window_frames=self.analyzer.options.window_frames)
            weights=partition(options);weights[:,~covered]=0
            require(np.allclose(weights.sum(0),covered.astype(float),atol=2e-15,rtol=0),'Relative partition does not conserve power')
            self.weights[f0]=weights
        bands=self.weights[f0]@spectrum;inside=float(bands.sum());total=float(spectrum.sum())
        require(inside>1e-20,'No covered relative energy')
        relative=bands/inside
        edges=(0,240,720,1920,3840,7680,12000,24000,48000)
        temporal=np.array([window[a:b]@window[a:b] for a,b in zip(edges,edges[1:])])/energy
        rms=10*np.log10(energy/48000)
        vector=np.r_[np.log10(np.maximum(np.r_[temporal,absolute,relative],1e-6)),rms/6]
        late=10*np.log10(np.maximum(temporal[-2:],1e-20)/max(temporal[1]+temporal[2],1e-20))
        return dict(vector=vector,absolute=absolute,relative=relative,temporal=temporal,rms_db=float(rms),late_db=late,
                    coverage=[inside/total,float(spectrum[ratios<.5].sum()/total),float(spectrum[ratios>12].sum()/total)])


@dataclass(frozen=True)
class MarimbaFitOptions:
    max_nfev: int=60
    def __post_init__(self):integer(self.max_nfev,1,60,'optimizer evaluation budget')


class MarimbaStudy:
    def __init__(self,renderer: StruckBarRenderer,features: MarimbaFeatures,options: MarimbaFitOptions,timbre: InstrumentTimbreAnalyzer):
        self.renderer,self.features,self.options=renderer,features,options
        self.timbre=timbre
    def reference(self,hits):return {h.pitch:self.features.measure(h.samples,h.measured_f0) for h in hits}
    def metrics(self,profile,hits):
        rows=[]
        for h in hits:
            reference=self.features.measure(h.samples,h.measured_f0)
            rendered=self.renderer.render(profile.response(h.pitch))
            predicted=self.features.measure(rendered.samples,h.measured_f0)
            residual=(predicted['vector']-reference['vector'])*self.features.scale
            rows.append(dict(pitch=h.pitch,loss=float(residual@residual),
                absolute_l1_pp=float(100*np.abs(predicted['absolute']-reference['absolute']).sum()),
                relative_l1_pp=float(100*np.abs(predicted['relative']-reference['relative']).sum()),
                rms_error_db=predicted['rms_db']-reference['rms_db'],
                late_error_db=(predicted['late_db']-reference['late_db']).tolist(),
                reference={k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in reference.items() if k!='vector'},
                predicted={k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in predicted.items() if k!='vector'},
                rendered_frames=len(rendered.samples),peak=float(np.max(np.abs(rendered.samples))),
                timbre=self.timbre.compare_render(h.samples,rendered.samples,sample_rate=RATE,
                    fundamental_hz=h.measured_f0,partial_ratios=profile.ratios,
                    anchor_source='measured reference f0; candidate prior ratios, not measured mode identities')))
        return dict(mean_loss=float(np.mean([r['loss'] for r in rows])),rows=rows)
    def fit(self,hits):
        require({h.pitch for h in hits}==set(TRAIN+VALIDATION) and len(hits)==12,'Expected complete development octave')
        lookup={h.pitch:h for h in hits};references=self.reference(hits)
        tuning=float(np.median([1200*np.log2(lookup[p].measured_f0/(440*2**((p-69)/12))) for p in TRAIN]))
        x0=np.array([.2,.05,1.2,.4,.2,-3.5,.15])
        lower=np.array([.001,.001,.06,.06,.06,-5,.005]);upper=np.array([1.,1.,3.,3.,3.,-3,.5])
        candidates={}
        for prior in PRIORS:
            print('Fitting '+prior,flush=True)
            def unpack(x):return MarimbaProfile(prior,(1.,float(x[0]),float(x[1])),tuple(float(v) for v in x[2:5]),10**float(x[5]),float(x[6]),tuning)
            def residual(x):
                profile=unpack(x);rows=[]
                for pitch in TRAIN:
                    wave=self.renderer.render(profile.response(pitch)).samples
                    actual=self.features.measure(wave,lookup[pitch].measured_f0)
                    rows.append((actual['vector']-references[pitch]['vector'])*self.features.scale/np.sqrt(len(TRAIN)))
                return np.concatenate(rows)
            solved=least_squares(residual,x0,bounds=(lower,upper),max_nfev=self.options.max_nfev,
                diff_step=1e-3,ftol=1e-5,xtol=1e-5,gtol=1e-5)
            profile=unpack(solved.x)
            candidates[prior]=dict(profile=asdict(profile),identity=identity(profile),
                training_loss=float(solved.fun@solved.fun),converged=bool(solved.success),nfev=int(solved.nfev),
                termination=solved.message,bounds=[dict(name=name,value=float(v),lower=float(lo),upper=float(hi),
                at_bound=bool(abs(v-lo)<1e-4 or abs(v-hi)<1e-4)) for name,v,lo,hi in zip(
                    ('gain2','gain3','t60_1','t60_2','t60_3','log10_contact_tau','level'),solved.x,lower,upper)],
                validation=self.metrics(profile,tuple(lookup[p] for p in VALIDATION)))
            print(prior+' validation='+str(candidates[prior]['validation']['mean_loss']),flush=True)
        selected=min(PRIORS,key=lambda p:candidates[p]['validation']['mean_loss'])
        return dict(candidates=candidates,selected=selected,training_tuning_cents=tuning)


class MarimbaStudyConfig(TimbreAnalysisConfig):
    """Compose offline two-prior marimba comparison with explicit fitted acoustic coefficients.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_struck_bar_renderer_class()``: ``StruckBarRenderer``.
        * ``get_marimba_features_class()``: ``MarimbaFeatures``.
        * ``get_marimba_study_class()``: ``MarimbaStudy``.
        * ``get_marimba_fit_options()``: ``MarimbaFitOptions()``.

    Examples:
        >>> config = MarimbaStudyConfig()
        >>> type(config.get_marimba_fit_options()).__name__
        'MarimbaFitOptions'"""
    def get_struck_bar_renderer_class(self):return StruckBarRenderer
    def get_marimba_features_class(self):return MarimbaFeatures
    def get_marimba_study_class(self):return MarimbaStudy
    def get_marimba_fit_options(self):return MarimbaFitOptions()
    def configure(self):
        super().configure()
        self.register_instance(MarimbaFitOptions,self.get_marimba_fit_options())
        self.register(StruckBarRenderer,self.get_struck_bar_renderer_class(),singleton=True)
        self.register(MarimbaFeatures,self.get_marimba_features_class(),singleton=True)
        self.register(MarimbaStudy,self.get_marimba_study_class(),singleton=True)
