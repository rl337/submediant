"""Bounded offline violin candidate fitting; independent of accepted VM instruments."""
from dataclasses import dataclass
from hashlib import sha256
import numpy as np
from scipy import signal
from scipy.stats import qmc
from .component_model import require
from .luthier_fixed_boundary import FixedBoundaryConfig
from .luthier_source_inference import BodyInferenceAnalyzer
from .luthier_oversampled_body import OversampledBodyRenderer
from .bowed_resonance_diagnostics import ResonanceAnalyzer
from .reference_energy_bands import ReferenceSpectrum,canonical


@dataclass(frozen=True)
class ViolinFitOptions:
    """Frozen fitting and kernel-cache protocol for the detailed violin study.

    Frequency support is 30–3600 Hz and harmonic count at most 24. Kernel onset is
    1024 frames; maximum signal support is 90 seconds at 24 kHz. These values form
    a registered protocol: changing them requires a new version, not an unchecked
    Config override. Numerical convergence and acoustic fitness remain separate.

    Examples:
        >>> options = ViolinFitOptions()
        >>> options.low_hz, options.high_hz, options.maximum_harmonic
        (30.0, 3600.0, 24)"""
    low_hz: float = 30.
    high_hz: float = 3600.
    maximum_harmonic: int = 24
    kernel_onset: int = 1024
    maximum_frames: int = 24000*90
    def __post_init__(self):
        require((self.low_hz,self.high_hz,self.maximum_harmonic,self.kernel_onset,self.maximum_frames)==(30.,3600.,24,1024,24000*90),
                'Version bounded violin objective and cache protocol changes')


class ViolinFitAnalyzer:
    """Harmonic fitting and separate reference-percentile reporting, stereo power safe."""
    def __init__(self,options:ViolinFitOptions,spectra:ResonanceAnalyzer):self.options=options;self.spectra=spectra
    def power(self,x):
        x=np.asarray(x,dtype=float)
        require(x.shape in ((24000,),(24000,1),(24000,2)) and np.isfinite(x).all(),'One second mono/stereo required')
        if x.ndim==1:return self.spectra.mean_spectrum(x)
        return np.mean([self.spectra.mean_spectrum(x[:,i]) for i in range(x.shape[1])],axis=0)
    def masks(self,anchors,ranges):
        o=self.options;hz=np.fft.rfftfreq(8192,1/24000);domain=(hz>=o.low_hz)&(hz<=o.high_hz)
        require(len(anchors)==len(ranges)==2,'Two reference pitch ranges required')
        for f,(lo,hi) in zip(anchors,ranges):require(np.isfinite([f,lo,hi]).all() and 20<lo<=f<=hi<12000,'Invalid reference pitch support')
        widths=[max(h*max(abs(lo/f-1),abs(hi/f-1))+2*24000/8192/f for f,(lo,hi) in zip(anchors,ranges)) for h in range(1,o.maximum_harmonic+1)]
        harmonics=[h for h,w in enumerate(widths,1) if all((h-w)*f>=o.low_hz and (h+w)*f<=o.high_hz for f in anchors)
                   and not any(abs(h-j)<=w+v for j,v in enumerate(widths,1) if h!=j)]
        masks=[]
        for f in anchors:
            rows=np.array([(hz/f>=h-widths[h-1])&(hz/f<=h+widths[h-1]) for h in harmonics],dtype=bool).reshape(len(harmonics),len(hz))
            masks.append(np.vstack((rows,domain&~rows.any(axis=0))))
        return dict(harmonics=harmonics,widths=widths,anchors=anchors,ranges=ranges),masks
    vector=staticmethod(BodyInferenceAnalyzer.vector)
    loss=staticmethod(BodyInferenceAnalyzer.loss)
    @staticmethod
    def score(losses,records):
        require(len(losses)==len(records)>0 and np.isfinite(losses).all(),'Finite complete scoring cohort required')
        return float(np.mean([np.mean([v for v,r in zip(losses,records) if r['pitch']==p]) for p in sorted({r['pitch'] for r in records})]))
    @staticmethod
    def grid():
        return qmc.scale(qmc.Sobol(2,scramble=True,seed=271828).random_base2(6),[0.,.01],[300000.,.15])
    @staticmethod
    def local(center):
        delta=qmc.Sobol(2,scramble=True,seed=314159).random_base2(4)*2-1
        return np.clip(np.asarray(center)+delta*[37500.,.0175],[0.,.01],[300000.,.15])
    def spectrum(self,power,label):
        return ReferenceSpectrum(power,canonical(dict(version='violin-channel-power-v1',sampleRate=24000,windowFrames=8192,
            starts=list(range(4800,21600-8192+1,2048)),window='symmetric Hann',demean=True,oneSided=True,
            normalization='Parseval; mean complete windows, then mean channel powers; no waveform downmix')),
            sha256(np.asarray(power,dtype='<f8').tobytes()).hexdigest(),canonical(dict(label=label,encoding='f64le mean powers; waveform pins in study',scope='200–882.667ms complete sustained windows')),window_frames=8192)
    def report(self,reference,predicted,label):
        r=np.asarray(reference);q=np.asarray(predicted);require(r.sum()>1e-30,'Silent reference')
        rs=self.spectrum(r,'reference');qs=self.spectrum(q,label)
        difference=np.sqrt(q)-np.sqrt(r)
        return dict(percentiles=self.spectra.bands.compare_spectra(rs,qs),
            fineShapePercent=100*np.sqrt(self.loss(r/r.sum(),q/q.sum() if q.sum()>1e-30 else None)),
            magnitudePercent=100*np.sqrt(np.sum(difference**2)/r.sum()),
            missingPercent=100*np.sqrt(np.sum(np.minimum(difference,0)**2)/r.sum()),
            excessPercent=100*np.sqrt(np.sum(np.maximum(difference,0)**2)/r.sum()),
            powerRatio=float(q.sum()/r.sum()))


class ViolinKernelRenderer:
    """Render a continuous pitched drive through a qualified body kernel.

    The injected oversampled renderer owns the numerical implementation. Body state
    must span note boundaries; reference-dependent corrections are separate stages.
    This existing linear-body implementation is not a universal requirement for
    future piano, course-coupled strings or time-varying vocal-tract models."""
    def __init__(self,options:ViolinFitOptions,renderer:OversampledBodyRenderer):self.options=options;self.renderer=renderer
    def measure(self,body,receivers):
        x=np.zeros(2048);x[self.options.kernel_onset]=1
        kernels=np.array([self.renderer.render(body,x,r,include_tail=True) for r in receivers])
        peak=max(float(np.max(abs(kernels))),1e-30)
        require(np.max(abs(kernels[:,:512]))<peak*1e-10,'Kernel pre-response reaches left support boundary')
        require(np.max(abs(kernels[:,-256:]))<peak*1e-10,'Kernel tail truncation is material')
        return kernels
    def render(self,drive,kernels):
        x=np.asarray(drive);k=np.asarray(kernels)
        require(x.ndim==1 and 0<len(x)<=self.options.maximum_frames and np.isfinite(x).all(),'Bounded finite mono input required')
        require(k.ndim==2 and 1<=len(k)<=4 and 2048<=k.shape[1]<=242304 and np.isfinite(k).all(),'Bounded measured kernels required')
        y=signal.fftconvolve(k,x[None,:],axes=1)
        return y[:,self.options.kernel_onset:self.options.kernel_onset+len(x)]
    def check(self,body,kernels,receivers,drives):
        errors=[]
        for drive in drives:
            cached=self.render(drive,kernels)
            actual=np.array([self.renderer.render(body,drive,r,257) for r in receivers])
            error=float(np.linalg.norm(cached-actual)/max(np.linalg.norm(actual),1e-30));errors.append(error)
            require(error<1e-7,'Measured cache differs from finite multirate rendering')
        return errors


class ViolinCandidateConfig(FixedBoundaryConfig):
    """Compose bounded offline violin candidate fitting; independent of accepted vm instruments.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_violin_fit_options()``: ``ViolinFitOptions()``.
        * ``get_violin_fit_analyzer_class()``: ``ViolinFitAnalyzer``.
        * ``get_violin_kernel_renderer_class()``: ``ViolinKernelRenderer``.

    Examples:
        >>> config = ViolinCandidateConfig()
        >>> type(config.get_violin_fit_options()).__name__
        'ViolinFitOptions'"""
    def get_violin_fit_options(self):return ViolinFitOptions()
    def get_violin_fit_analyzer_class(self):return ViolinFitAnalyzer
    def get_violin_kernel_renderer_class(self):return ViolinKernelRenderer
    def configure(self):
        super().configure();self.register_instance(ViolinFitOptions,self.get_violin_fit_options())
        self.register(ViolinFitAnalyzer,self.get_violin_fit_analyzer_class(),singleton=True)
        self.register(ViolinKernelRenderer,self.get_violin_kernel_renderer_class(),singleton=True)
