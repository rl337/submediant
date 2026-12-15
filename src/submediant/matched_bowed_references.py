"""Matched reference variability without waveform retuning or privileged targets."""
from dataclasses import dataclass
import numpy as np
from .component_model import require
from .bowed_resonance_diagnostics import ResonanceConfig,ResonanceAnalyzer,ABSOLUTE_EDGES

@dataclass(frozen=True)
class MatchedReferenceOptions:
    window_frames: int=8192
    max_harmonics: int=16
    def __post_init__(self):require((self.window_frames,self.max_harmonics)==(8192,16),'Version matched-reference resolution')

def share_distance(a,b):
    a=np.asarray(a);b=np.asarray(b)
    require(a.shape==b.shape and a.ndim==1 and np.isfinite(a).all() and np.isfinite(b).all() and min(a.min(),b.min())>=0 and abs(a.sum()-1)<1e-10 and abs(b.sum()-1)<1e-10,'Expected probability vectors')
    return 100*float(np.sqrt(.5*np.sum((np.sqrt(a)-np.sqrt(b))**2)))

class MatchedReferenceAnalyzer:
    def __init__(self,options:MatchedReferenceOptions):self.options=options
    def compare(self,spectra,anchors,ranges):
        require(set(spectra)=={'iowa','tinysol','modelIowa','modelTinysol'} and set(anchors)==set(ranges)=={'iowa','tinysol'},'Expected matched quartet')
        n=self.options.window_frames;hz=np.fft.rfftfreq(n,1/24000);resolution=2*24000/n;halfwidths=[];resolved=[]
        for name in anchors:
            lo,hi=ranges[name];f=anchors[name];require(np.isfinite([lo,hi,f]).all() and 20<lo<=f<=hi<12000,'Invalid measured pitch interval')
        for h in range(1,self.options.max_harmonics+1):
            halfwidths.append(max(h*max(abs(lo/f-1),abs(hi/f-1))+resolution/f for name,f in anchors.items() for lo,hi in (ranges[name],)))
        for i,width in enumerate(halfwidths):
            h=i+1;overlap=any(abs(h-(j+1))<=width+w for j,w in enumerate(halfwidths) if j!=i)
            if not overlap and all((h-width)*f>0 and (h+width)*f<12000 for f in anchors.values()):resolved.append(h)
        vectors={};coverage={}
        for name,power in spectra.items():
            p=np.asarray(power,dtype=float);require(p.shape==hz.shape and np.isfinite(p).all() and np.all(p>=0) and p.sum()>1e-12,'Invalid mean powers')
            owner='iowa' if name in ('iowa','modelIowa') else 'tinysol';f=anchors[owner];used=np.zeros(len(hz),bool);values=[]
            for h in resolved:
                mask=(hz/f>=h-halfwidths[h-1])&(hz/f<=h+halfwidths[h-1]);require(not np.any(used&mask),'Overlapping measured harmonic bins');used|=mask;values.append(float(p[mask].sum()/p.sum()))
            values.append(float(p[~used].sum()/p.sum()));vectors[name]=values;coverage[name]=dict(harmonicBinFraction=float(used.mean()),complementShare=values[-1])
        pairs={'referenceReference':('iowa','tinysol'),'modelIowa':('modelIowa','iowa'),'modelTinysol':('modelTinysol','tinysol'),'modelModel':('modelIowa','modelTinysol')}
        absolute_masks=ResonanceAnalyzer.masks(hz,ABSOLUTE_EDGES);absolute={k:(absolute_masks@v/np.sum(v)).tolist() for k,v in spectra.items()}
        signed=[]
        for i,h in enumerate([*resolved,'complement']):
            ri,rt,mi,mt=(vectors[k][i] for k in ('iowa','tinysol','modelIowa','modelTinysol'))
            signed.append(dict(harmonic=h,iowa=ri,tinysol=rt,modelIowa=mi,modelTinysol=mt,
                iowaDeltaDb=float(10*np.log10(max(mi,1e-12)/ri)) if ri>=.001 else None,tinysolDeltaDb=float(10*np.log10(max(mt,1e-12)/rt)) if rt>=.001 else None))
        return dict(resolvedHarmonics=resolved,unresolvedHarmonics=[h for h in range(1,17) if h not in resolved],halfWidthsInHarmonicOrder=halfwidths,
            vectors=vectors,coverage=coverage,harmonicShareDistance={k:share_distance(vectors[a],vectors[b]) for k,(a,b) in pairs.items()},
            absoluteShareDistance={k:share_distance(absolute[a],absolute[b]) for k,(a,b) in pairs.items()},signedShares=signed,
            method='100*Hellinger distance,0..100; relative harmonic shares plus unassigned complement; full DC–Nyquist. Same paired relative support, differing native FFT resolution in harmonic units. Not percent physical error or an irreducible floor.')

class MatchedReferenceConfig(ResonanceConfig):
    """Compose matched reference variability without waveform retuning or privileged targets.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_matched_reference_options()``: ``MatchedReferenceOptions()``.
        * ``get_matched_reference_analyzer_class()``: ``MatchedReferenceAnalyzer``.

    Examples:
        >>> config = MatchedReferenceConfig()
        >>> type(config.get_matched_reference_options()).__name__
        'MatchedReferenceOptions'"""
    def get_matched_reference_options(self):return MatchedReferenceOptions()
    def get_matched_reference_analyzer_class(self):return MatchedReferenceAnalyzer
    def configure(self):
        super().configure();self.register_instance(MatchedReferenceOptions,self.get_matched_reference_options());self.register(MatchedReferenceAnalyzer,self.get_matched_reference_analyzer_class(),singleton=True)
