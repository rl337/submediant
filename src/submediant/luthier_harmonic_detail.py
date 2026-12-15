"""Report-only sustained harmonic balance and motion measurements."""
from dataclasses import dataclass
import numpy as np
from submediant.component_model import require
from submediant.luthier_crispness import CrispnessConfig


@dataclass(frozen=True)
class HarmonicDetailOptions:
    rate: int = 24000
    hop: int = 256
    first_center: int = 6848
    last_center: int = 19072
    def __post_init__(self):
        require((self.rate, self.hop, self.first_center, self.last_center) == (24000,256,6848,19072), 'Unsupported detail protocol')


class HarmonicDetailAnalyzer:
    def __init__(self, options: HarmonicDetailOptions):
        self.options = options

    def centers(self):
        o = self.options
        return np.arange(o.first_center, o.last_center + 1, o.hop)

    def powers(self, audio, window):
        x = np.asarray(audio, dtype=float)
        if x.ndim == 1:
            x = x[:, None]
        require(x.ndim == 2 and x.shape[0] == 24000 and 1 <= x.shape[1] <= 2 and np.isfinite(x).all(), 'Expected finite one-second mono/stereo observation')
        require(window in (2048,4096), 'Unsupported window')
        w = np.hanning(window)
        frames = np.stack([x[c-window//2:c+window//2] for c in self.centers()])
        frames = (frames-frames.mean(axis=1,keepdims=True))*w[None,:,None]
        p = np.mean(abs(np.fft.rfft(frames,axis=1))**2,axis=2)/(window*np.sum(w*w))
        p[:,1:-1] *= 2
        return p

    def partition(self, powers, f0, count):
        p = np.asarray(powers)
        f0 = np.asarray(f0)
        require(p.ndim == 2 and len(p) == len(self.centers()) and p.shape[1] in (1025,2049) and np.isfinite(p).all() and np.all(p>=0), 'Invalid power array')
        require(f0.shape == (len(p),) and 4 <= count <= 24, 'Invalid harmonic support')
        require(np.all(np.isnan(f0) | ((f0>=50)&(f0*(count+.5)<=12000))), 'Incomplete harmonic cells')
        hz = np.linspace(0,12000,p.shape[1]); step = hz[1]
        left = np.maximum(0,hz-step/2); right = np.minimum(12000,hz+step/2)
        def integrate(lo,hi):
            weights = np.maximum(0,np.minimum(right,hi)-np.maximum(left,lo))/(right-left)
            return float(p[i]@weights)
        cells = np.full((len(p),count+1),np.nan); core = np.full(len(p),np.nan); upper = core.copy(); high = core.copy()
        for i,f in enumerate(f0):
            if not np.isfinite(f):continue
            cells[i,:count] = [integrate((h-.5)*f,(h+.5)*f) for h in range(1,count+1)]
            cells[i,-1] = max(0.,p[i].sum()-cells[i,:count].sum())
            width = min(.45*f,max(24000/1024,.08*f))
            core[i] = sum(integrate(h*f-width,h*f+width) for h in range(1,count+1))
            upper[i] = integrate(4.5*f,12000)
            high[i] = integrate(3500,12000)
        return dict(cells=cells,core=core,upper=upper,high=high,total=p.sum(axis=1))

    def summarize(self, data, valid):
        cells=data['cells'];total=data['total'];valid=np.asarray(valid,dtype=bool)&np.isfinite(cells).all(axis=1)&(total>1e-12)
        if valid.sum()<8:return dict(available=False,frames=int(valid.sum()))
        shares=cells/np.maximum(total[:,None],1e-30)
        neighbors=valid[1:]&valid[:-1]
        flux=np.sqrt(.5*np.sum(np.diff(np.sqrt(np.maximum(shares,0)),axis=0)**2,axis=1))
        upper=cells[:,4:-1];u=upper.sum(axis=1);uv=valid&(u/np.maximum(total,1e-30)>=.001)
        upper_shares=upper/np.maximum(u[:,None],1e-30)
        upper_flux=np.sqrt(.5*np.sum(np.diff(np.sqrt(np.maximum(upper_shares,0)),axis=0)**2,axis=1))
        un=uv[1:]&uv[:-1];harm=cells[:,:-1].sum(axis=1)
        ratio=lambda a,b:float(np.sum(a[valid])/np.sum(b[valid]))
        return dict(available=True,frames=int(valid.sum()),neighborPairs=int(neighbors.sum()),
            meanShares=(cells[valid].sum(axis=0)/total[valid].sum()).tolist(),
            upperShare=ratio(data['upper'],total),high3500Share=ratio(data['high'],total),
            upperHarmonicShare=ratio(u,harm),coreConcentration=ratio(data['core'],harm),
            motionMedian=float(np.median(flux[neighbors])) if neighbors.any() else None,
            motionP90=float(np.quantile(flux[neighbors],.9)) if neighbors.any() else None,
            upperMotionMedian=float(np.median(upper_flux[un])) if un.any() else None,
            upperNeighborPairs=int(un.sum()))


class HarmonicDetailConfig(CrispnessConfig):
    """Compose report-only sustained harmonic balance and motion measurements.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_harmonic_detail_options()``: ``HarmonicDetailOptions()``.
        * ``get_harmonic_detail_analyzer_class()``: ``HarmonicDetailAnalyzer``.

    Examples:
        >>> config = HarmonicDetailConfig()
        >>> type(config.get_harmonic_detail_options()).__name__
        'HarmonicDetailOptions'"""
    def get_harmonic_detail_options(self):return HarmonicDetailOptions()
    def get_harmonic_detail_analyzer_class(self):return HarmonicDetailAnalyzer
    def configure(self):
        super().configure()
        self.register_instance(HarmonicDetailOptions,self.get_harmonic_detail_options())
        self.register(HarmonicDetailAnalyzer,self.get_harmonic_detail_analyzer_class(),singleton=True)
