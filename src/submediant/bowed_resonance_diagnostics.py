"""Report-only persistent spectral-shape and temporal-discrepancy diagnostics."""
from dataclasses import dataclass,asdict
import numpy as np
from .component_model import require
from .reference_energy_bands import ReferenceBandConfig,ReferenceBandAnalyzer,ReferenceSpectrum,canonical
from hashlib import sha256

ABSOLUTE_EDGES=(0,160,205,260,320,400,500,630,800,1000,1250,1600,1900,2200,2600,3000,3400,4000,5000,6300,8000,12000)

@dataclass(frozen=True)
class ResonanceOptions:
    sustained_window: int=8192
    sustained_hop: int=2048
    event_window: int=1024
    event_hop: int=256
    sustained_start: int=4800
    sustained_stop: int=21600
    minimum_power: float=1e-12
    maximum_frames: int=720000
    def __post_init__(self):
        require((self.sustained_window,self.sustained_hop,self.event_window,self.event_hop,self.sustained_start,self.sustained_stop)==(8192,2048,1024,256,4800,21600),'Version resonance resolution/support changes')
        require(self.minimum_power==1e-12 and self.maximum_frames==720000,'Version resonance bounds/floor changes')

class ResonanceAnalyzer:
    implementation_id='submediant.bowed-resonance-diagnostic-v1'
    def __init__(self,options:ResonanceOptions,bands:ReferenceBandAnalyzer):self.options=options;self.bands=bands
    def validate(self,x):
        require(isinstance(x,np.ndarray) and x.ndim==1 and 0<len(x)<=self.options.maximum_frames and np.isfinite(x).all(),'Invalid bounded mono observation')
    def powers(self,x,n,starts):
        self.validate(x);require(all(type(a) is int and 0<=a and a+n<=len(x) for a in starts),'Incomplete FFT windows')
        window=np.hanning(n);scale=n*float(window@window);rows=[]
        for start in starts:
            v=x[start:start+n];p=abs(np.fft.rfft((v-v.mean())*window))**2/scale;p[1:-1]*=2;rows.append(p)
        require(rows,'No eligible FFT windows');return np.asarray(rows)
    @staticmethod
    def masks(hz,edges):
        return np.array([(hz>=a)&((hz<b) if i<len(edges)-2 else (hz<=b)) for i,(a,b) in enumerate(zip(edges,edges[1:]))])
    def mean_spectrum(self,x):
        o=self.options;starts=list(range(o.sustained_start,o.sustained_stop-o.sustained_window+1,o.sustained_hop))
        return self.powers(x,o.sustained_window,starts).mean(axis=0)
    def compare(self,reference,model,f0_range,model_f0):
        self.validate(reference);self.validate(model);require(len(reference)==len(model)==24000,'Isolated comparison requires one second')
        lo,hi=f0_range;require(np.isfinite([lo,hi,model_f0]).all() and 20<lo<=hi<12000 and lo<=model_f0<=hi,'Invalid paired pitch support')
        p=self.mean_spectrum(reference);q=self.mean_spectrum(model)
        require(min(p.sum(),q.sum())>self.options.minimum_power,'Weak sustained spectrum')
        rp=p/p.sum();mp=q/q.sum();n=self.options.sustained_window;hz=np.fft.rfftfreq(n,1/24000)
        masks=self.masks(hz,ABSOLUTE_EDGES);r=masks@rp;m=masks@mp
        difference=(np.sqrt(mp)-np.sqrt(rp))**2
        halfwidth=2*24000/n;harmonic_masks=[]
        for h in range(1,17):harmonic_masks.append((hz>=h*lo-halfwidth)&(hz<=h*hi+halfwidth))
        overlaps=np.sum(harmonic_masks,axis=0)>1;harmonics=[]
        for h,mask in enumerate(harmonic_masks,1):
            valid=h*hi+halfwidth<8000 and h*lo-halfwidth>0 and not np.any(mask&overlaps)
            rshare=float(rp[mask].sum());mshare=float(mp[mask].sum())
            harmonics.append(dict(harmonic=h,hz=h*model_f0,resolved=bool(valid),bins=int(mask.sum()),referenceShare=rshare if valid else None,modelShare=mshare if valid else None,
                deltaDb=float(10*np.log10(max(mshare,1e-12)/rshare)) if valid and rshare>=.001 else None))
        proto=canonical(dict(id=self.implementation_id,sampleRate=24000,options=asdict(self.options),window='symmetric Hann',demean=True,oneSided=True,normalization='Parseval; mean complete sustained windows',bandwidth='DC–Nyquist'))
        def spectrum(x,power):return ReferenceSpectrum(power,proto,sha256(x.astype('<f8').tobytes()).hexdigest(),canonical(dict(encoding='mono f64le waveform bytes',frames=len(x),startFrame=4800,stopFrame=21184,scope='complete windows inside200–900ms')),window_frames=n)
        quantile=self.bands.compare_spectra(spectrum(reference,p),spectrum(model,q))
        # Shares/edges retained compactly; static magnitude diagnostics retain raw level semantics.
        return dict(shapeErrorPercent=100*float(np.sqrt(difference.sum())),rawModelToReferenceRms=float(np.sqrt(np.mean(model*model)/np.mean(reference*reference))),
            sustainedPowerRatio=float(q.sum()/p.sum()),quantile=quantile,
            absolute=dict(edgesHz=list(ABSOLUTE_EDGES),referenceShares=r.tolist(),modelShares=m.tolist(),deltaShare=(m-r).tolist(),
                deltaDb=[float(10*np.log10(max(b,1e-12)/a)) if a>=.001 else None for a,b in zip(r,m)],squaredShapeError=(masks@difference).tolist()),
            harmonics=harmonics,above4F0=dict(reference=float(rp[hz>=4*model_f0].sum()),model=float(mp[hz>=4*model_f0].sum())),
            support=dict(windows=5,uniqueSeconds=(21184-4800)/24000,windowSeconds=n/24000,binSpacingHz=24000/n,halfMainLobeHz=halfwidth),
            qualification='Unit-normalized sustained mean spectral shape; not calibrated level or historical objective. Shared paired harmonic masks; overlapping windows are not independent observations.')
    def events(self,reference,model,intervals):
        self.validate(reference);self.validate(model);require(len(reference)==len(model),'Mismatched event lengths')
        require(np.mean(model*model)>self.options.minimum_power and np.mean(reference*reference)>self.options.minimum_power,'Silent event comparison')
        gain=float(np.sqrt(np.mean(reference*reference)/np.mean(model*model)));o=self.options;rows=[]
        hz=np.fft.rfftfreq(o.event_window,1/24000);masks=self.masks(hz,ABSOLUTE_EDGES)
        for start,stop,label in intervals:
            starts=list(range(start,stop-o.event_window+1,o.event_hop))
            if not starts:
                rows.append(dict(label=label,status='unavailable',reason='No complete short FFT window',start=start,stop=stop));continue
            r=self.powers(reference,o.event_window,starts);m=self.powers(model,o.event_window,starts)*gain**2
            re=r.sum(axis=1);me=m.sum(axis=1);valid=(re>o.minimum_power)&(me>o.minimum_power)
            fixed_error=(np.sqrt(r)-np.sqrt(m))**2
            row=dict(label=label,status='ok' if valid.any() else 'shape-unavailable',start=start,stop=stop,windows=len(starts),qualifiedShapeWindows=int(valid.sum()),
                uniqueSeconds=(starts[-1]+o.event_window-starts[0])/24000,wholeObservationRmsGain=gain,
                referenceEnergy=float(re.sum()),squaredError=float(fixed_error.sum()),
                fixedGainErrorPercent=100*float(np.sqrt(fixed_error.sum()/re.sum())) if re.sum()>o.minimum_power else None,
                spectralPowerRatio=float(me.sum()/re.sum()) if re.sum()>o.minimum_power else None)
            if valid.any():
                rp=r[valid]/re[valid,None];mp=m[valid]/me[valid,None];errors=((np.sqrt(rp)-np.sqrt(mp))**2).sum(axis=1)
                rs=rp@masks.T;ms=mp@masks.T;support=rs>=.001;delta=ms-rs
                row.update(shapeErrorPercent=100*float(np.sqrt(errors.mean())),
                    signedPresence=[dict(eligibleWindows=int(support[:,i].sum()),missingFraction=float(np.mean(delta[support[:,i],i]<-.01)) if support[:,i].any() else None,
                    excessFraction=float(np.mean(delta[support[:,i],i]>.01)) if support[:,i].any() else None) for i in range(len(masks))])
            else:row['shapeErrorPercent']=None
            rows.append(row)
        return rows

class ResonanceConfig(ReferenceBandConfig):
    """Compose report-only persistent spectral-shape and temporal-discrepancy diagnostics.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_resonance_options()``: ``ResonanceOptions()``.
        * ``get_resonance_analyzer_class()``: ``ResonanceAnalyzer``.

    Examples:
        >>> config = ResonanceConfig()
        >>> type(config.get_resonance_options()).__name__
        'ResonanceOptions'"""
    def get_resonance_options(self):return ResonanceOptions()
    def get_resonance_analyzer_class(self):return ResonanceAnalyzer
    def configure(self):
        super().configure();self.register_instance(ResonanceOptions,self.get_resonance_options());self.register(ResonanceAnalyzer,self.get_resonance_analyzer_class(),singleton=True)
