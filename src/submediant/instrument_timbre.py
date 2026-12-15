"""Report-only onset brightness and declared partial-band decay diagnostics.

Input zero is the caller-supplied onset. No alignment, gain fit, or synthesis.
"""
from dataclasses import dataclass,asdict
from hashlib import sha256
import json
import struct
import math
import numpy as np
from .component_model import require,integer,number
from .reference_energy_bands import ReferenceBandConfig, ReferenceBandAnalyzer
from .performance_energy import PerformanceEnergyAnalyzer,PerformanceEnergyConfig

RATE=24000


@dataclass(frozen=True)
class TimbreOptions:
    window_frames: int=960
    hop_frames: int=240
    max_frames: int=240000
    max_partials: int=24
    band_fraction: float=.03
    presence_db: float=-50.
    decay_floor_db: float=-30.
    minimum_decay_seconds: float=.08
    minimum_decay_frames: int=6
    minimum_r_squared: float=.8
    def __post_init__(self):
        integer(self.window_frames,480,2400,'timbre window')
        integer(self.hop_frames,120,self.window_frames//2,'timbre hop')
        integer(self.max_frames,self.window_frames,240000,'timbre frame bound')
        integer(self.max_partials,1,24,'partial count bound')
        number(self.band_fraction,.01,.1,'partial band fraction')
        number(self.presence_db,-80,-20,'presence threshold')
        number(self.decay_floor_db,-60,-10,'decay cutoff')
        number(self.minimum_decay_seconds,.04,1,'decay span')
        integer(self.minimum_decay_frames,3,100,'decay frame count')
        number(self.minimum_r_squared,0,1,'decay fit threshold')


@dataclass(frozen=True)
class TimbreAnalysis:
    """Immutable stored report; callers receive independently owned JSON data."""
    json: str
    def report(self):return json.loads(self.json)


def unavailable(reason):return dict(status='unavailable',reason=reason)


def decay_summary(power,total_peak,options):
    """Describe the contiguous decay after the global maximum of band power."""
    o=options;peak=float(power.max());peak_index=int(power.argmax())
    cutoff=max(peak*10**(o.decay_floor_db/10),total_peak*10**((o.presence_db-10)/10))
    db=10*np.log10(np.maximum(power/peak,1e-30))
    below=np.flatnonzero(power[peak_index:]<cutoff)
    end=peak_index+int(below[0]) if len(below) else len(power)
    frames=end-peak_index
    renewed=bool(np.any(power[end:]>=cutoff))
    result=dict(status='unavailable',reason='insufficient contiguous decay support',slopeDbPerSecond=None,
        startSeconds=(peak_index*o.hop_frames+o.window_frames/2)/RATE,
        endSeconds=((end-1)*o.hop_frames+o.window_frames/2)/RATE,frames=frames,
        renewedEnergyAfterCutoff=renewed,
        minimumSpanFrames=math.ceil(o.minimum_decay_seconds*RATE))
    if frames>=o.minimum_decay_frames and (frames-1)*o.hop_frames>=result['minimumSpanFrames']:
        x=np.arange(frames)*o.hop_frames/RATE;y=db[peak_index:end]
        slope,intercept=np.polyfit(x,y,1);residual=float(np.sum((y-(slope*x+intercept))**2));variance=float(np.sum((y-y.mean())**2))
        r2=max(0.,1-residual/variance) if variance>1e-20 else 0.
        rise=bool(np.any(y-np.minimum.accumulate(y)>3))
        valid=slope<0 and y[0]-y[-1]>=3 and r2>=o.minimum_r_squared and not rise
        result.update(status='ok' if valid else 'unavailable',reason=None if valid else 'non-decaying, rise within fitted segment, or poor exponential fit',
            slopeDbPerSecond=float(slope) if valid else None,rSquared=r2,riseWithinFittedSegment=rise)
    return result,db,cutoff


class InstrumentTimbreAnalyzer:
    implementation_id='submediant.onset-partial-band-diagnostics-v3'
    def __init__(self,options: TimbreOptions,energy: PerformanceEnergyAnalyzer,bands: ReferenceBandAnalyzer):
        require(isinstance(options,TimbreOptions),'Expected typed timbre options');self.options=options;self.energy=energy;self.bands=bands

    @staticmethod
    def spectrum(values):
        window=np.hanning(len(values));centered=values-values.mean()
        power=abs(np.fft.rfft(centered*window))**2/(len(values)*float(window@window))
        power[1:-1 if len(values)%2==0 else None]*=2
        return power,np.fft.rfftfreq(len(values),1/RATE)

    def analyze(self,samples,*,sample_rate,fundamental_hz=None,partial_ratios=(),anchor_source='caller supplied',energy_spans=None,energy_series=False):
        o=self.options
        require(type(sample_rate) is int and sample_rate==RATE,'Timbre analysis requires 24 kHz')
        require(isinstance(samples,np.ndarray) and samples.ndim==1 and samples.dtype.kind=='f'
            and 0<len(samples)<=o.max_frames,'Expected bounded nonempty floating mono onset clip')
        require(np.isfinite(samples).all() and np.max(abs(samples))<=1,'Expected finite normalized samples')
        require(isinstance(anchor_source,str) and bool(anchor_source.strip()),'Declare anchor provenance')
        if fundamental_hz is not None:number(fundamental_hz,20,RATE/2-1,'frequency anchor')
        require(isinstance(partial_ratios,(tuple,list)) and len(partial_ratios)<=o.max_partials,'Partial count exceeds bound')
        ratios=tuple(partial_ratios)
        for r in ratios:number(r,.1,100,'partial ratio')
        require(all(a<b for a,b in zip(ratios,ratios[1:])),'Partial ratios must increase')
        require(not ratios or fundamental_hz is not None,'Partial ratios require frequency anchor')
        source_hash=sha256(b'submediant.timbre-f64le-v1\0'+struct.pack('<QI',len(samples),RATE)+samples.astype('<f8').tobytes()).hexdigest()
        brightness=[]
        for first,last in ((0,960),(960,3600)):
            row=dict(startSeconds=first/RATE,endSeconds=last/RATE)
            if len(samples)<last:row.update(unavailable('incomplete observation window'))
            else:
                power,hz=self.spectrum(samples[first:last]);total=float(power.sum())
                if total<=1e-30:row.update(unavailable('silent or DC-only window'))
                else:
                    centroid=float(hz@power/total)
                    row.update(status='ok',centroidHz=centroid,
                        centroidOverF0=centroid/fundamental_hz if fundamental_hz else None,
                        above4F0Share=float(power[hz>=4*fundamental_hz].sum()/total) if fundamental_hz and 4*fundamental_hz<RATE/2 else None,
                        relativeStatus='ok' if fundamental_hz and 4*fundamental_hz<RATE/2 else 'no anchor or threshold outside bandwidth')
            brightness.append(row)
        count=min(len(samples),3600)//120
        if count:
            envelope=np.mean(samples[:count*120].reshape(count,120)**2,axis=1)
            attack=dict(status='ok',peakRms=float(np.sqrt(envelope.max())),
                peakCenterSeconds=(int(envelope.argmax())+.5)*.005,observedSeconds=count*.005) if envelope.max()>1e-30 else unavailable('silent attack')
        else:attack=unavailable('less than one 5 ms attack bin')
        starts=range(0,max(0,len(samples)-o.window_frames+1),o.hop_frames)
        times=np.array([(s+o.window_frames/2)/RATE for s in starts])
        frequencies=np.array(ratios)*fundamental_hz if ratios else np.array([])
        halfwidths=np.maximum(2*RATE/o.window_frames,frequencies*o.band_fraction)
        hz=np.fft.rfftfreq(o.window_frames,1/RATE)
        masks=[(hz>=f-w)&(hz<=f+w) for f,w in zip(frequencies,halfwidths)]
        powers=np.zeros((len(times),len(ratios)));totals=np.zeros(len(times))
        for i,start in enumerate(starts):
            spectrum,_=self.spectrum(samples[start:start+o.window_frames]);totals[i]=spectrum.sum()
            for j,mask in enumerate(masks):powers[i,j]=spectrum[mask].sum()
        total_peak=float(totals.max(initial=0));partials=[]
        for j,(ratio,f,width) in enumerate(zip(ratios,frequencies,halfwidths)):
            row=dict(ratio=ratio,centerHz=float(f),supportHz=[float(f-width),float(f+width)])
            if f-width<=0 or f+width>=RATE/2:row.update(unavailable('band crosses DC or Nyquist'))
            elif any(abs(f-other)<=width+ow for k,(other,ow) in enumerate(zip(frequencies,halfwidths)) if k!=j):
                row.update(unavailable('declared bands unresolved or overlapping'))
            elif not len(times):row.update(unavailable('clip shorter than analysis window'))
            else:
                power=powers[:,j];peak=float(power.max());relative=peak/total_peak if total_peak>1e-30 else 0
                row['peakBandToPeakTotalPower']=relative
                if relative<10**(o.presence_db/10):row.update(unavailable('band below declared presence threshold; absence not proven'))
                else:
                    peak_index=int(power.argmax());decay,db,cutoff=decay_summary(power,total_peak,o)
                    row.update(status='band-energy-only',peakCenterSeconds=float(times[peak_index]),
                        power=power.tolist(),relativeDb=[float(v) if p>=cutoff else None for p,v in zip(power,db)],decay=decay)
            partials.append(row)
        payload=dict(format='submediant.instrument-timbre',version=2,implementationId=self.implementation_id,
            sourceSha256=source_hash,sourceEncoding='timbre-f64le-v1; header=<QI frames,rate; mono IEEE754-f64le',
            sampleRate=RATE,frames=len(samples),fundamentalHz=fundamental_hz,partialRatios=ratios,anchorSource=anchor_source,
            options=asdict(o),method=dict(onset='sample zero supplied by caller; no alignment',
                brightness='complete 0–40 and 40–150 ms windows; symmetric Hann, demeaned, one-sided Parseval power; centroid over all bins',
                attack='maximum 5 ms RMS bin in available first150ms, timestamp at bin center',
                partials='full unpadded Hann windows; inclusive bands +/- max(2/windowSeconds, fraction*frequency); raw band energy, not identified modes',
                decay='OLS power dB versus seconds from global band peak until first below-cutoff frame; integer-frame minimum span/count/drop and R² gates; later renewed energy separately flagged; no T60 extrapolation'),
            energyContext=self.energy.analyze(samples,energy_spans,include_series=energy_series),brightness=brightness,attack=attack,trajectorySeconds=times.tolist(),partials=partials,
            limitations=['Onset, pitch, recording chain and noise confound timbre. No unique physical cause is inferred.',
                'Band presence threshold is relative energy, not a measured noise floor or proof of a partial.',
                'Overlapping windows are correlated; R² is descriptive, not confidence. Late global peaks may indicate re-excitation.',
                'No declared partial ratios means broadband-only diagnostics. Short clips and unresolved bands remain unavailable.'])
        return TimbreAnalysis(json.dumps(payload,allow_nan=False,sort_keys=True))

    def compare(self,reference,predicted,*,reference_band_schema=None,**kwargs):
        require(len(reference)==len(predicted),'Compare equal observation lengths; crop explicitly')
        a=self.analyze(reference,**kwargs).report();b=self.analyze(predicted,**kwargs).report()
        brightness=[]
        for x,y in zip(a['brightness'],b['brightness']):
            brightness.append({k:y[k]-x[k] if x.get(k) is not None and y.get(k) is not None else None
                for k in ('centroidHz','centroidOverF0','above4F0Share')})
        decay=[]
        for x,y in zip(a['partials'],b['partials']):
            u=x.get('decay',{}).get('slopeDbPerSecond');v=y.get('decay',{}).get('slopeDbPerSecond')
            decay.append(dict(ratio=x['ratio'],slopeDbPerSecond=v-u if u is not None and v is not None else None))
        return dict(staticEnergy=self.bands.compare_samples(reference,predicted,sample_rate=kwargs['sample_rate'],schema=reference_band_schema),reference=a,predicted=b,predictedMinusReference=dict(brightness=brightness,decay=decay),
            qualification='Report-only diagnostics, not an optimization score or perceptual loudness match.')

    def compare_steady(self,reference,predicted,*,sample_rate,fundamental_hz,reference_band_schema=None):
        """Whole stable-window spectra; explicitly no attack or decay inference."""
        require(type(sample_rate) is int and sample_rate==RATE,'Steady analysis requires24k')
        number(fundamental_hz,20,RATE/2-1,'steady pitch anchor')
        require(len(reference)==len(predicted),'Equal steady observation supports required')
        def describe(x):
            require(isinstance(x,np.ndarray) and x.ndim==1 and x.dtype.kind=='f' and 0<len(x)<=self.options.max_frames,'Invalid steady window')
            require(np.isfinite(x).all() and np.max(abs(x))<=1,'Invalid steady samples')
            power,hz=self.spectrum(x);total=float(power.sum());require(total>0,'Silent steady window')
            return dict(centroidHz=float(hz@power/total),centroidOverF0=float(hz@power/total/fundamental_hz),
                above4F0Share=float(power[hz>=4*fundamental_hz].sum()/total),rms=float(np.sqrt(np.mean(x*x))),
                sourceSha256=sha256(x.astype('<f8').tobytes()).hexdigest(),energyContext=self.energy.analyze(x))
        return dict(format='submediant.steady-window-timbre',version=3,frames=len(reference),
            staticEnergy=self.bands.compare_samples(reference,predicted,sample_rate=sample_rate,schema=reference_band_schema),
            reference=describe(reference),predicted=describe(predicted),fundamentalHz=fundamental_hz,
            attack=unavailable('steady segment has no observed onset'),decay=unavailable('steady segment does not establish free decay'),
            qualification='Whole-window spectral comparison only; no bow friction, attack or release inference.')

    def compare_render(self,reference,rendered,**kwargs):
        """Compare observed support, padding only a complete finite render's end."""
        require(0<len(reference)<=self.options.max_frames,'Observation exceeds diagnostic bound')
        predicted=np.zeros(len(reference));count=min(len(reference),len(rendered));predicted[:count]=rendered[:count]
        result=self.compare(reference,predicted,**kwargs)
        result['renderObservation']=dict(renderedFrames=len(rendered),observedFrames=len(reference),
            padding='zero only beyond supplied complete finite render; excess tail cropped')
        return result


class TimbreAnalysisConfig(ReferenceBandConfig,PerformanceEnergyConfig):
    """Compose report-only onset brightness and declared partial-band decay diagnostics.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_timbre_options()``: ``TimbreOptions()``.
        * ``get_timbre_analyzer_class()``: ``InstrumentTimbreAnalyzer``.

    Examples:
        >>> config = TimbreAnalysisConfig()
        >>> type(config.get_timbre_options()).__name__
        'TimbreOptions'"""
    def get_timbre_options(self):return TimbreOptions()
    def get_timbre_analyzer_class(self):return InstrumentTimbreAnalyzer
    def configure(self):
        super().configure()
        self.register_instance(TimbreOptions,self.get_timbre_options())
        self.register(InstrumentTimbreAnalyzer,self.get_timbre_analyzer_class(),singleton=True)
