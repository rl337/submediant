"""Report-only short-window energy relative to a rest-aware local baseline."""
from dataclasses import dataclass,asdict
import numpy as np
from pyiv import Config
from .component_model import require,integer,number

@dataclass(frozen=True)
class EnergyOptions:
    sample_rate: int=24000
    window_frames: int=960
    hop_frames: int=240
    baseline_seconds: float=2.
    rest_boundary_seconds: float=.3
    minimum_active_seconds: float=.1
    activity_floor_db: float=-60.
    absolute_floor_db: float=-100.
    max_frames: int=24000*244
    def __post_init__(self):
        require(self.sample_rate==24000,'Energy diagnostics require24kHz')
        integer(self.window_frames,240,2400,'Energy window');integer(self.hop_frames,120,self.window_frames,'Energy hop')
        number(self.baseline_seconds,.2,10,'Energy baseline');number(self.rest_boundary_seconds,.05,2,'Rest boundary')
        number(self.minimum_active_seconds,.02,self.baseline_seconds,'Minimum activity');number(self.activity_floor_db,-100,-20,'Activity floor')
        number(self.absolute_floor_db,-160,-40,'Absolute energy floor')
        integer(self.max_frames,self.window_frames,24000*244,'Energy observation bound')

@dataclass(frozen=True)
class EnergySpan:
    id: str
    start_frame: int
    stop_frame: int
    def __post_init__(self):
        require(isinstance(self.id,str) and bool(self.id),'Expected span identifier')
        integer(self.start_frame,0,24000*244-1,'Energy span start');integer(self.stop_frame,self.start_frame+1,24000*244,'Energy span stop')

@dataclass(frozen=True)
class EnergyTrace:
    centers: np.ndarray
    rms: np.ndarray
    energy_db: np.ndarray
    baseline: np.ndarray
    residual_db: np.ndarray
    active: np.ndarray
    support_seconds: np.ndarray

class PerformanceEnergyAnalyzer:
    implementation_id='submediant.performance-energy-v1'
    def __init__(self,options:EnergyOptions):self.options=options
    def measure(self,samples,spans=None):
        o=self.options
        require(isinstance(samples,np.ndarray) and samples.ndim==1 and samples.dtype.kind=='f' and 0<len(samples)<=o.max_frames and np.isfinite(samples).all(),'Invalid energy samples')
        annotated=spans is not None;spans=() if spans is None else spans
        require(isinstance(spans,(tuple,list)) and all(isinstance(s,EnergySpan) and s.stop_frame<=len(samples) for s in spans),'Invalid energy spans')
        require(len({s.id for s in spans})==len(spans),'Duplicate energy span identifiers')
        centers=np.arange(0,len(samples),o.hop_frames)
        # Explicitly normalize truncated boundary windows by their actual support.
        sums=np.r_[0.,np.cumsum(samples*samples)];left=np.maximum(0,centers-o.window_frames//2);right=np.minimum(len(samples),centers+o.window_frames//2)
        power=np.maximum(0,(sums[right]-sums[left])/(right-left));peak=float(power.max());floor=max(peak*1e-8,10**(o.absolute_floor_db/10))
        if annotated:
            active=np.zeros(len(centers),dtype=bool)
            for s in spans:active|=(centers>=s.start_frame)&(centers<s.stop_frame)
        else:active=(power>max(peak*10**(o.activity_floor_db/10),10**(o.absolute_floor_db/10))) if peak>10**(o.absolute_floor_db/10) else np.zeros(len(centers),dtype=bool)
        baseline=np.full(len(centers),np.nan);support=np.zeros(len(centers));indices=np.flatnonzero(active);radius=round(o.baseline_seconds*o.sample_rate/o.hop_frames/2)
        if len(indices):
            breaks=np.flatnonzero(np.diff(indices)*o.hop_frames/o.sample_rate>o.rest_boundary_seconds)+1
            for group in np.split(indices,breaks):
                first,last=int(group[0]),int(group[-1])+1;mask=active[first:last].astype(float);weighted=power[first:last]*mask
                acc=np.r_[0.,np.cumsum(weighted)];counts=np.r_[0.,np.cumsum(mask)];i=np.arange(last-first);a=np.maximum(0,i-radius);b=np.minimum(last-first,i+radius+1)
                count=counts[b]-counts[a];support[first:last]=count*o.hop_frames/o.sample_rate;valid=(count*o.hop_frames/o.sample_rate>=o.minimum_active_seconds)&(mask>0)
                values=np.full(len(mask),np.nan);values[valid]=(acc[b[valid]]-acc[a[valid]])/count[valid];baseline[first:last]=values
        db=10*np.log10(np.maximum(power,floor));residual=np.full(len(power),np.nan);valid=np.isfinite(baseline)
        residual[valid]=10*np.log10(np.maximum(power[valid],floor)/np.maximum(baseline[valid],floor))
        arrays=(centers,np.sqrt(power),db,baseline,residual,active,support)
        for a in arrays:a.setflags(write=False)
        return EnergyTrace(*arrays)
    def analyze(self,samples,spans=None,*,include_series=False):
        o=self.options;t=self.measure(samples,spans);rows=[];annotated=spans is not None;spans=() if spans is None else spans
        for s in spans:
            duration=s.stop_frame-s.start_frame;edge=min(round(.06*o.sample_rate),duration//4);tail=min(round(.05*o.sample_rate),duration//4)
            interior=(t.centers>=s.start_frame+edge)&(t.centers<s.stop_frame-tail);values=t.energy_db[interior];residual=t.residual_db[interior];valid=residual[np.isfinite(residual)]
            if len(values)<2 or float(np.max(t.rms[interior],initial=0))**2<=10**(o.absolute_floor_db/10):rows.append(dict(id=s.id,status='unavailable',reason='Insufficient interior support'));continue
            q=max(1,len(values)//4);change=float(np.median(values[-q:])-np.median(values[:q]));relative=float(np.median(valid)) if len(valid) else None
            attack=(t.centers>=s.start_frame)&(t.centers<s.start_frame+edge);release=(t.centers>=s.stop_frame-tail)&(t.centers<s.stop_frame)
            rows.append(dict(id=s.id,status='observed',overlappingAnnotations=any(other.id!=s.id and other.start_frame<s.stop_frame and s.start_frame<other.stop_frame for other in spans),startSeconds=s.start_frame/o.sample_rate,stopSeconds=s.stop_frame/o.sample_rate,
                interiorChangeDb=change,interiorRelativeToLocalDb=relative,attackMeanEnergyDb=float(np.mean(t.energy_db[attack])) if attack.any() else None,
                releaseMeanEnergyDb=float(np.mean(t.energy_db[release])) if release.any() else None,
                tags=([ 'above-local-energy' ] if relative is not None and relative>=2 else [])+(['rising-energy'] if change>=3 else ['falling-energy'] if change<=-3 else [])))
        def finite(a):return [float(v) if np.isfinite(v) else None for v in a]
        valid=t.residual_db[np.isfinite(t.residual_db)];support=t.support_seconds[t.active]
        result=dict(version=1,implementation=self.implementation_id,options=asdict(o),status='insufficient-signal-or-activity' if not t.active.any() or float(np.max(t.rms))**2<=10**(o.absolute_floor_db/10) else 'short-context' if len(samples)<o.baseline_seconds*o.sample_rate else 'observed',
            context='Annotated note spans (possibly explicitly empty)' if annotated else 'No note/phrase labels supplied; energy-derived activity only',
            windowSeconds=o.window_frames/o.sample_rate,hopSeconds=o.hop_frames/o.sample_rate,baselineSeconds=o.baseline_seconds,
            activityCoverage=float(np.mean(t.active)),activityThresholdApplied=not annotated,activityThresholdPower=max(float(np.max(t.rms))**2*10**(o.activity_floor_db/10),10**(o.absolute_floor_db/10)),relativeActivityFloorDb=o.activity_floor_db,absoluteFloorDb=o.absolute_floor_db,
            effectiveBaselineSupportSeconds=dict(min=float(support.min()),max=float(support.max()),median=float(np.median(support))) if len(support) else None,
            residualDbPercentiles=dict(zip(('p10','p50','p90'),map(float,np.percentile(valid,[10,50,90])))) if len(valid) else None,
            noteObservations=rows,
            limits=['Centered baseline uses future context; offline diagnostic, not causal control.',
                'Local mean power weights active frames only; rests longer than the configured boundary separate contexts. Boundary windows use available support.',
                'Energy changes also reflect pitch, instrument response, attacks/decays, interference and recording chain; not identified player intent or technique.',
                'Short observations cannot establish phrase-scale expression. Note-edge energy and sustained-interior change are reported separately.',
                'Activity uses a declared threshold, not a measured noise floor. Overlapping notes share observed waveform energy; individual contribution is not separated.'])
        if include_series:result['timeseries']=dict(timeSeconds=(t.centers/o.sample_rate).tolist(),rms=t.rms.tolist(),spotEnergyDb=t.energy_db.tolist(),localMeanPower=finite(t.baseline),spotMinusLocalDb=finite(t.residual_db),active=t.active.tolist(),supportSeconds=t.support_seconds.tolist())
        return result

class PerformanceEnergyConfig(Config):
    """Compose report-only short-window energy relative to a rest-aware local baseline.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_energy_options()``: ``EnergyOptions()``.
        * ``get_energy_analyzer_class()``: ``PerformanceEnergyAnalyzer``.

    Examples:
        >>> config = PerformanceEnergyConfig()
        >>> type(config.get_energy_options()).__name__
        'EnergyOptions'"""
    def get_energy_options(self):return EnergyOptions()
    def get_energy_analyzer_class(self):return PerformanceEnergyAnalyzer
    def configure(self):
        super().configure();self.register_instance(EnergyOptions,self.get_energy_options());self.register(PerformanceEnergyAnalyzer,self.get_energy_analyzer_class(),singleton=True)
