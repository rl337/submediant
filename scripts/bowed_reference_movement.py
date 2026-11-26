"""Bounded, pitch-conditioned movement observations for isolated bowed notes."""
from dataclasses import dataclass
import numpy as np
from scipy.signal import fftconvolve
from scripts.urmp_expression_study import ObservationConfig,PerformanceObserver
from submediant.component_model import require

@dataclass(frozen=True)
class MovementOptions:
    rate:int=24000
    hop:int=240
    min_window:int=960
    max_window:int=1920
    max_frames:int=24000
    minimum_correlation:float=.8
    search_cents:float=100.
    def __post_init__(self):
        require(self.rate==24000 and self.hop==240 and 960<=self.min_window<=self.max_window<=1920 and self.max_frames==24000,'Unsupported movement time support')
        require(.5<=self.minimum_correlation<1 and 0<self.search_cents<=100,'Invalid pitch qualification')

class ReferenceMovementTracker:
    def __init__(self,options:MovementOptions):self.options=options
    def track(self,audio,anchor):
        o=self.options;x=np.asarray(audio,dtype=float)
        require(x.ndim==1 and o.min_window<=len(x)<=o.max_frames and np.isfinite(x).all(),'Invalid bounded movement observation')
        require(np.isfinite(anchor) and 50<=anchor<=3500,'Unsupported qualified pitch anchor')
        half=int(np.ceil(np.clip(4*o.rate/anchor,o.min_window,o.max_window)/2));centers=np.arange(0,len(x),o.hop)
        f0=np.zeros(len(centers));quality=np.zeros(len(centers));lo=anchor*2**(-o.search_cents/1200);hi=anchor*2**(o.search_cents/1200)
        first=max(2,int(np.floor(o.rate/hi))-1);last=int(np.ceil(o.rate/lo))+1;lags=np.arange(first,last+1)
        for j,c in enumerate(centers):
            if c<half or c+half>len(x):continue
            frame=x[c-half:c+half];frame=frame-frame.mean();n=len(frame)
            if np.mean(frame*frame)<1e-12:continue
            corr=fftconvolve(frame,frame[::-1],mode='full')[n-1:n+last]
            energy=np.r_[0.,np.cumsum(frame*frame)];den=np.sqrt(np.maximum(energy[n-lags]*(energy[n]-energy[lags]),1e-30));v=corr[lags]/den;k=int(np.argmax(v));quality[j]=float(v[k])
            if k in (0,len(v)-1) or v[k]<o.minimum_correlation:continue
            a,b,d=v[k-1:k+2];curvature=a-2*b+d
            if curvature>=-1e-12:continue
            delta=.5*(a-d)/curvature;freq=o.rate/(lags[k]+delta)
            if lo<freq<hi:f0[j]=freq
        return np.column_stack((centers/o.rate,f0)),dict(method='Pitch-conditioned normalized autocorrelation with parabolic lag interpolation; no octave repair',window_frames=2*half,hop_frames=o.hop,search_cents=o.search_cents,minimum_correlation=o.minimum_correlation,accepted=int(np.count_nonzero(f0)),total=len(f0),correlation=quality.tolist(),track_hz=f0.tolist(),times_seconds=(centers/o.rate).tolist(),limits='Finite windows smooth fast motion; unsupported boundaries/low periodicity are missing, not zero pitch. Pitch anchor inherited from independently qualified sample.')

class MovementConfig(ObservationConfig):
    def get_movement_options(self):return MovementOptions()
    def get_movement_tracker_class(self):return ReferenceMovementTracker
    def configure(self):
        super().configure();self.register_instance(MovementOptions,self.get_movement_options());self.register(ReferenceMovementTracker,self.get_movement_tracker_class(),singleton=True)
