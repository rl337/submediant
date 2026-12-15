"""Reference-defined low-band envelopes and bounded cached physical rendering."""
from dataclasses import dataclass
import numpy as np
from scipy import fft
from .component_model import require
from .bowed_resonance_diagnostics import ResonanceConfig,ResonanceAnalyzer


@dataclass(frozen=True)
class InferenceOptions:
    low_hz: float=30.
    high_hz: float=900.
    material_share: float=.01
    def __post_init__(self):
        require((self.low_hz,self.high_hz,self.material_share)==(30.,900.,.01),'Version inference support changes')


class BodyInferenceAnalyzer:
    """The model never supplies harmonic masks or eligibility decisions."""
    def __init__(self,options:InferenceOptions,spectra:ResonanceAnalyzer):self.options=options;self.spectra=spectra

    def masks(self,anchors,ranges):
        o=self.options;hz=np.fft.rfftfreq(8192,1/24000);domain=(hz>=o.low_hz)&(hz<=o.high_hz)
        require(len(anchors)==len(ranges)==2,'Expected two reference pitch ranges')
        for f,(lo,hi) in zip(anchors,ranges):require(np.isfinite([f,lo,hi]).all() and 20<lo<=f<=hi<12000,'Invalid pitch range')
        widths=[max(h*max(abs(lo/f-1),abs(hi/f-1))+2*24000/8192/f for f,(lo,hi) in zip(anchors,ranges)) for h in range(1,9)]
        harmonics=[h for h,w in enumerate(widths,1) if all((h-w)*f>=o.low_hz and (h+w)*f<=o.high_hz for f in anchors)
            and not any(abs(h-j)<=w+v for j,v in enumerate(widths,1) if h!=j)]
        masks=[]
        for f in anchors:
            rows=np.array([(hz/f>=h-widths[h-1])&(hz/f<=h+widths[h-1]) for h in harmonics],dtype=bool).reshape(len(harmonics),len(hz))
            used=rows.any(axis=0);require(not np.any(used&~domain),'Harmonics outside checked domain')
            masks.append(np.vstack((rows,domain&~used)))
        return dict(harmonics=harmonics,widths=widths,anchors=anchors,ranges=ranges),masks

    @staticmethod
    def vector(power,mask):
        p=np.asarray(power);require(p.shape==(4097,) and np.isfinite(p).all() and np.all(p>=0),'Invalid power spectrum')
        values=mask@p;total=float(values.sum())
        return values/total if total>1e-30 else None,total

    @staticmethod
    def loss(reference,predicted):
        require(reference is not None and np.isfinite(reference).all() and np.all(reference>=0) and abs(reference.sum()-1)<1e-10,'Silent/invalid reference envelope')
        if predicted is None:return 1.
        require(predicted.shape==reference.shape and np.isfinite(predicted).all() and np.all(predicted>=0) and abs(predicted.sum()-1)<1e-10,'Invalid predicted envelope')
        return float(.5*np.sum((np.sqrt(reference)-np.sqrt(predicted))**2))

    def reference_pair(self,powers,anchors,ranges):
        metadata,masks=self.masks(anchors,ranges);items=[self.vector(p,m) for p,m in zip(powers,masks)]
        require(all(v is not None for v,_ in items),'Silent reference domain')
        vectors=[v for v,_ in items];present=[h for i,h in enumerate(metadata['harmonics']) if all(v[i]>=self.options.material_share for v in vectors)]
        return dict(**metadata,materialHarmonics=present,eligible=len(present)>=2,referenceVectors=[v.tolist() for v in vectors],referenceBandPowers=[p for _,p in items],
            retainedReferencePower=[float(p/np.sum(raw)) for (_,p),raw in zip(items,powers)],referenceLoss=self.loss(*vectors)),masks


class BodyInferenceRenderer:
    """Cache only a linear transfer, including the common causal delay."""
    def __init__(self,options:InferenceOptions):self.options=options
    def kernel(self,body,receivers):
        require(len(receivers)==4,'Four fixed observer scenarios required')
        n=fft.next_fast_len(24000+body.tail_frames()+body.options.delay_taps)
        modal=body.modal_transfer(np.fft.rfftfreq(n,1/24000))
        responses=np.array([np.sum(modal*np.fft.rfft(body.kernels(r),n,axis=1),axis=0) for r in receivers])
        require(np.isfinite(responses).all(),'Nonfinite transfer');responses.setflags(write=False)
        return n,body.options.common_delay_frames,responses
    def render(self,drive,kernel):
        x=np.asarray(drive);require(x.shape==(24000,) and np.isfinite(x).all(),'Exactly one second of finite drive required')
        n,delay,responses=kernel
        return np.fft.irfft(responses*np.fft.rfft(x,n)[None,:],n,axis=1)[:,delay:delay+len(x)]


class BodyInferenceConfig(ResonanceConfig):
    """Compose reference-defined low-band envelopes and bounded cached physical rendering.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_inference_options()``: ``InferenceOptions()``.
        * ``get_inference_analyzer_class()``: ``BodyInferenceAnalyzer``.
        * ``get_inference_renderer_class()``: ``BodyInferenceRenderer``.

    Examples:
        >>> config = BodyInferenceConfig()
        >>> type(config.get_inference_options()).__name__
        'InferenceOptions'"""
    def get_inference_options(self):return InferenceOptions()
    def get_inference_analyzer_class(self):return BodyInferenceAnalyzer
    def get_inference_renderer_class(self):return BodyInferenceRenderer
    def configure(self):
        super().configure();self.register_instance(InferenceOptions,self.get_inference_options())
        self.register(BodyInferenceAnalyzer,self.get_inference_analyzer_class(),singleton=True)
        self.register(BodyInferenceRenderer,self.get_inference_renderer_class(),singleton=True)
