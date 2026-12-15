"""Reference-only, protocol-scoped energy quantiles for paired diagnostics.

These reports do not change historical fitting objectives or synthesis.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
import numpy as np
from .component_model import require, integer
from .spectral_energy import BandAnalysisConfig, BandEnergyAnalyzer, immutable


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)


@dataclass(frozen=True)
class ReferenceBandOptions:
    """Reference-energy partition resolution, independent of an optimizer.

    ``target_bands`` requests 2–32 equal-energy regions. ``minimum_bins`` requires
    2 bins by default (allowed 1–16). Weak regions may yield fewer actual bands;
    inspect effective_bands and unresolved_targets instead of assuming equality.

    Examples:
        >>> options = ReferenceBandOptions(target_bands=16, minimum_bins=2)
        >>> options.target_bands, options.minimum_bins
        (16, 2)"""
    target_bands: int=11
    minimum_bins: int=2
    def __post_init__(self):
        integer(self.target_bands,2,32,'Reference band count')
        integer(self.minimum_bins,1,16,'Minimum band width in FFT bins')


@dataclass(frozen=True)
class ReferenceSpectrum:
    """Owned mean powers plus an exact serialized measurement protocol."""
    power: np.ndarray
    protocol_json: str
    source_sha256: str
    observation_json: str
    sample_rate: int=24000
    window_frames: int=2048
    def __post_init__(self):
        integer(self.sample_rate,24000,24000,'Reference sample rate')
        integer(self.window_frames,128,8192,'Reference FFT length')
        require(self.window_frames%2==0,'Even FFT length required')
        p=np.asarray(self.power,dtype=float)
        require(p.shape==(self.window_frames//2+1,) and np.isfinite(p).all() and np.all(p>=0),'Invalid spectral powers')
        require(isinstance(self.source_sha256,str) and len(self.source_sha256)==64 and all(c in '0123456789abcdef' for c in self.source_sha256),'Expected SHA256 source identity')
        for value in (self.protocol_json,self.observation_json):
            require(isinstance(json.loads(value),dict),'Expected protocol/observation object')
            require(value==canonical(json.loads(value)),'Expected canonical JSON')
        object.__setattr__(self,'power',immutable(p))
    @classmethod
    def from_analysis(cls,a):
        return cls(a.mean_power_spectrum,canonical(dict(implementationId=a.implementation_id,method=a.options.method())),
            a.source_sha256,canonical(dict(sourceName=a.source_name,analysisId=a.analysis_id,startFrame=a.start_frame,frames=a.sample_frames)),
            window_frames=a.options.window_frames)


@dataclass(frozen=True)
class ReferenceBandSchema:
    """Frozen reference-only FFT-bin partition and its measurement provenance.

    Edges span DC through Nyquist; no candidate contributes to their placement.
    Frequency edges are in Hz, cumulative quantiles are fractions in [0, 1], and
    ``window_frames`` identifies the FFT support. Keep the same schema for all
    candidates in a comparison. ``identity`` includes resolved edges and protocol,
    so scores under different schemas must not be presented as like-for-like gains."""
    bin_edges: tuple
    achieved_quantiles: tuple
    unresolved_targets: tuple
    options: ReferenceBandOptions
    protocol_json: str
    source_sha256: str
    observation_json: str
    sample_rate: int
    window_frames: int
    def __post_init__(self):
        require(isinstance(self.options,ReferenceBandOptions),'Expected reference band options')
        integer(self.sample_rate,24000,24000,'Schema sample rate')
        integer(self.window_frames,128,8192,'Schema FFT length')
        require(self.window_frames%2==0,'Even schema FFT length required')
        require(type(self.bin_edges) is tuple and 2<=len(self.bin_edges)<=self.options.target_bands+1,'Invalid schema band count')
        require(all(type(e) is int for e in self.bin_edges),'Integer bin edges required')
        require(self.bin_edges[0]==0 and self.bin_edges[-1]==self.window_frames//2+1,'Schema must cover all FFT bins')
        require(all(b-a>=self.options.minimum_bins for a,b in zip(self.bin_edges,self.bin_edges[1:])),'Unresolved schema edges')
        require(type(self.achieved_quantiles) is tuple and len(self.achieved_quantiles)==len(self.bin_edges),'Invalid achieved quantiles')
        require(self.achieved_quantiles[0]==0 and self.achieved_quantiles[-1]==1 and all(np.isfinite(q) and 0<=q<=1 for q in self.achieved_quantiles),'Invalid cumulative shares')
        require(all(a<=b for a,b in zip(self.achieved_quantiles,self.achieved_quantiles[1:])),'Unordered cumulative shares')
        require(type(self.unresolved_targets) is tuple and all(type(t) is int and 1<=t<self.options.target_bands for t in self.unresolved_targets),'Invalid unresolved targets')
        require(tuple(sorted(set(self.unresolved_targets)))==self.unresolved_targets and len(self.unresolved_targets)==self.options.target_bands-self.effective_bands,'Invalid unresolved target accounting')
        ReferenceSpectrum(np.zeros(self.window_frames//2+1),self.protocol_json,self.source_sha256,self.observation_json,self.sample_rate,self.window_frames)
    @property
    def effective_bands(self):return len(self.bin_edges)-1
    @property
    def frequency_edges(self):
        return tuple(float(np.clip((e-.5)*self.sample_rate/self.window_frames,0,self.sample_rate/2)) for e in self.bin_edges)
    def weights(self):
        w=np.zeros((self.effective_bands,self.window_frames//2+1))
        for i,(a,b) in enumerate(zip(self.bin_edges,self.bin_edges[1:])):w[i,a:b]=1
        return immutable(w)
    def to_json(self):
        return dict(format='submediant.reference-energy-bands',version=1,binEdges=list(self.bin_edges),frequencyEdgesHz=list(self.frequency_edges),
            targetBands=self.options.target_bands,minimumBins=self.options.minimum_bins,effectiveBands=self.effective_bands,
            requestedQuantiles=np.linspace(0,1,self.options.target_bands+1).tolist(),achievedQuantiles=list(self.achieved_quantiles),unresolvedTargetIndices=list(self.unresolved_targets),
            protocol=json.loads(self.protocol_json),sourceSha256=self.source_sha256,observation=json.loads(self.observation_json),sampleRate=self.sample_rate,windowFrames=self.window_frames)
    @property
    def identity(self):return sha256(canonical(self.to_json()).encode()).hexdigest()
    @classmethod
    def parse(cls,value):
        require(isinstance(value,dict),'Expected schema object')
        s=cls(tuple(value['binEdges']),tuple(value['achievedQuantiles']),tuple(value['unresolvedTargetIndices']),ReferenceBandOptions(value['targetBands'],value['minimumBins']),
            canonical(value['protocol']),value['sourceSha256'],canonical(value['observation']),value['sampleRate'],value['windowFrames'])
        require(canonical(value)==canonical(s.to_json()),'Unknown or inconsistent schema fields')
        return s


class ReferenceBandAnalyzer:
    """Fit reference-energy quantiles and compare spectra without fitting sound.

    Constructor dependencies separate partition options from the injected energy
    analyzer. ``fit`` consumes one reference analysis; ``compare_analyses`` consumes
    reference and prediction under that schema. Full-domain missing/excess energy
    remains visible even in low-reference-energy tails. This is not a perceptual
    loudness metric or a unique explanation of instrument physics."""
    implementation_id='submediant.reference-energy-quantiles-v1'
    def __init__(self,options:ReferenceBandOptions,energy:BandEnergyAnalyzer):
        self.options=options;self.energy=energy
    def fit_spectrum(self,reference:ReferenceSpectrum):
        p=reference.power;total=float(p.sum());require(total>1e-30,'Silent reference cannot define energy quantiles')
        cdf=np.r_[0,np.cumsum(p)/total];cdf[-1]=1
        edges=[0];unresolved=[]
        for i in range(1,self.options.target_bands):
            # Nearest actual cell boundary; lower index wins exact ties.
            edge=int(np.argmin(abs(cdf-i/self.options.target_bands)))
            if edge-edges[-1]>=self.options.minimum_bins and len(p)-edge>=self.options.minimum_bins:edges.append(edge)
            else:unresolved.append(i)
        edges.append(len(p))
        return ReferenceBandSchema(tuple(edges),tuple(float(cdf[e]) for e in edges),tuple(unresolved),self.options,
            reference.protocol_json,reference.source_sha256,reference.observation_json,reference.sample_rate,reference.window_frames)
    def fit(self,reference):return self.fit_spectrum(ReferenceSpectrum.from_analysis(reference))
    def compare_spectra(self,reference,predicted,schema=None):
        require(reference.protocol_json==predicted.protocol_json and reference.sample_rate==predicted.sample_rate and reference.window_frames==predicted.window_frames,'Mismatched reference/candidate spectral protocols')
        local=schema is None
        if local and reference.power.sum()<=1e-30:return dict(status='unavailable',reason='Silent reference cannot define energy quantiles')
        schema=self.fit_spectrum(reference) if local else schema
        require(isinstance(schema,ReferenceBandSchema) and schema.protocol_json==reference.protocol_json and schema.sample_rate==reference.sample_rate and schema.window_frames==reference.window_frames,'Frozen schema protocol mismatch')
        w=schema.weights();r=reference.power;m=predicted.power;rp=w@r;mp=w@m;err=w@(np.sqrt(r)-np.sqrt(m))**2
        def describe(s,p):
            total=float(s.power.sum())
            return dict(sourceSha256=s.source_sha256,observation=json.loads(s.observation_json),totalPower=total,bandPower=p.tolist(),shares=(p/total).tolist() if total>1e-30 else None)
        return dict(status='ok',implementationId=self.implementation_id,schema=schema.to_json(),schemaId=schema.identity,
            schemaScope='current reference observation' if local else 'explicit frozen reference observation',
            reference=describe(reference,rp),predicted=describe(predicted,mp),
            predictedToReferencePower=float(m.sum()/r.sum()) if r.sum()>1e-30 else None,
            bands=[dict(index=i,staticMagnitudeErrorPercent=float(100*np.sqrt(e/s)) if s>1e-30 else None,squaredDiscrepancy=float(e),referencePower=float(s),predictedPower=float(mp[i])) for i,(e,s) in enumerate(zip(err,rp))],
            method='Mean-power-spectrum magnitude discrepancy; full DC–Nyquist coverage; hard disjoint FFT cells. Not framewise error or proof of temporal matching.',
            qualification='Report only. Minimum bin width does not establish independent bands. No fitting objective changes.')
    def compare_analyses(self,reference,predicted,schema=None):
        return self.compare_spectra(ReferenceSpectrum.from_analysis(reference),ReferenceSpectrum.from_analysis(predicted),schema)
    def compare_samples(self,reference,predicted,*,sample_rate,schema=None):
        require(len(reference)==len(predicted),'Equal comparison observation lengths required')
        return self.compare_analyses(self.energy.analyze_samples(reference,sample_rate=sample_rate),self.energy.analyze_samples(predicted,sample_rate=sample_rate),schema)


class ReferenceBandConfig(BandAnalysisConfig):
    """Compose reference-only, protocol-scoped energy quantiles for paired diagnostics.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_reference_band_options()``: ``ReferenceBandOptions()``.
        * ``get_reference_band_analyzer_class()``: ``ReferenceBandAnalyzer``.

    Examples:
        >>> config = ReferenceBandConfig()
        >>> type(config.get_reference_band_options()).__name__
        'ReferenceBandOptions'"""
    def get_reference_band_options(self):return ReferenceBandOptions()
    def get_reference_band_analyzer_class(self):return ReferenceBandAnalyzer
    def configure(self):
        super().configure()
        self.register_instance(ReferenceBandOptions,self.get_reference_band_options())
        self.register(ReferenceBandAnalyzer,self.get_reference_band_analyzer_class(),singleton=True)


def framewise_band_report(reference, predicted, schema, *, protocol_json, minimum_fraction=.01):
    """Full-domain framewise accounting; arrays are frequency x time complex STFT.

Unlike static share equality, this discrepancy retains time-local differences.
    """
    require(schema.protocol_json==protocol_json,'Framewise schema protocol mismatch')
    require(reference.ndim==2 and reference.shape==predicted.shape and reference.shape[0]==schema.window_frames//2+1 and reference.shape[1]>0,'Invalid spectral supports')
    require(np.isfinite(reference).all() and np.isfinite(predicted).all(),'Nonfinite spectra')
    require(0<minimum_fraction<=1,'Invalid reporting floor')
    one=np.full(reference.shape[0],2.);one[[0,-1]]=1
    r=abs(reference);m=abs(predicted);w=schema.weights()
    ref=w@(np.mean(r*r,axis=1)*one);model=w@(np.mean(m*m,axis=1)*one)
    missing=w@(np.mean(np.maximum(r-m,0)**2,axis=1)*one)
    excess=w@(np.mean(np.maximum(m-r,0)**2,axis=1)*one)
    total=float(ref.sum());require(total>1e-30,'Silent reference')
    error=missing+excess;total_error=float(error.sum())
    def row(indices):
        energy=float(ref[indices].sum());err=float(error[indices].sum());fraction=energy/total
        return dict(referenceShare=fraction,modelShare=float(model[indices].sum()/model.sum()) if model.sum()>1e-30 else None,
            errorShare=err/total_error if total_error>1e-30 else None,
            normalizedErrorPercent=100*float(np.sqrt(err/energy)) if fraction>=minimum_fraction else None,
            fullReferenceErrorPercent=100*float(np.sqrt(err/total)),
            squaredErrorOverFullReference=err/total,missingOverFullReference=float(missing[indices].sum()/total),excessOverFullReference=float(excess[indices].sum()/total))
    return dict(bands=[dict(index=i,**row([i])) for i in range(schema.effective_bands)],unfiltered=row(list(range(schema.effective_bands))),
        predictedToReferencePower=float(model.sum()/total),
        method='One-sided framewise STFT magnitude discrepancy; equal frame weights; full DC–Nyquist; ratios unavailable below declared reference-energy floor.',minimumReferenceFraction=minimum_fraction)


def removal_curve(report, order):
    """Additive remaining evidence in a declared, shared band-removal order."""
    bands=report['bands'];require(sorted(order)==list(range(len(bands))),'Removal order must be a permutation')
    total_error=report['unfiltered']['squaredErrorOverFullReference'];remaining=set(range(len(bands)));rows=[]
    for count in range(len(order)+1):
        energy=sum(bands[i]['referenceShare'] for i in remaining)
        error=sum(bands[i]['squaredErrorOverFullReference'] for i in remaining)
        rows.append(dict(removedBands=order[:count],referenceRetained=energy,errorRetained=error/total_error if total_error>1e-30 else None,
            normalizedErrorPercent=100*float(np.sqrt(error/energy)) if energy>=report['minimumReferenceFraction'] else None,
            fullReferenceErrorPercent=100*float(np.sqrt(error)),
            missingOverFullReference=sum(bands[i]['missingOverFullReference'] for i in remaining),excessOverFullReference=sum(bands[i]['excessOverFullReference'] for i in remaining)))
        if count<len(order):remaining.remove(order[count])
    return rows
