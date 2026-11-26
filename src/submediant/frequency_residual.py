"""Report-only paired frequency ablation and magnitude-difference sonification."""
from dataclasses import dataclass
import numpy as np
from scipy import signal
from .component_model import require,number

@dataclass(frozen=True)
class FrequencyResidualOptions:
    window_frames: int=2048
    hop_frames: int=256
    low_hz: float=80.
    high_hz: float=10000.
    transition_octaves: float=1/6
    minimum_retained_fraction: float=.01
    def __post_init__(self):
        require(self.window_frames==2048 and self.hop_frames==256,'Version frequency residual resolution changes')
        require((self.low_hz,self.high_hz)==(80.,10000.),'Version analysis bandwidth changes')
        number(self.transition_octaves,1/12,1,'Filter transition octaves');number(self.minimum_retained_fraction,.001,.1,'Minimum retained fraction')

class FrequencyResidualAnalyzer:
    implementation_id='submediant.paired-magnitude-ablation-v1'
    def __init__(self,options:FrequencyResidualOptions):
        self.options=options;self.freq=np.fft.rfftfreq(options.window_frames,1/24000)
        self.band=(self.freq>=options.low_hz)&(self.freq<=options.high_hz)
        self.one_sided=np.full(len(self.freq),2.);self.one_sided[[0,-1]]=1
    def transform(self,x):
        require(isinstance(x,np.ndarray) and x.ndim==1 and 2048<=len(x)<=60*24000 and np.isfinite(x).all(),'Expected finite bounded mono phrase')
        _,_,z=signal.stft(x,fs=24000,window='hann',nperseg=self.options.window_frames,noverlap=self.options.window_frames-self.options.hop_frames,boundary='zeros',padded=True)
        return z
    def restore(self,z,frames):
        require(z.ndim==2 and z.shape[0]==len(self.freq) and np.isfinite(z).all(),'Invalid complex spectral frames')
        _,x=signal.istft(z,fs=24000,window='hann',nperseg=self.options.window_frames,noverlap=self.options.window_frames-self.options.hop_frames,boundary=True)
        require(len(x)>=frames,'Insufficient synthesis frames');return x[:frames]
    def cutoff(self,hz):
        values=np.asarray(hz);require(np.isfinite(values).all() and np.all((values>=100)&(values<=10000)),'Cutoff outside100–10000Hz')
        f=self.freq[:,None] if values.ndim else self.freq
        u=np.clip(np.log2(np.maximum(f,1e-12)/values)/self.options.transition_octaves+.5,0,1)
        return np.cos(np.pi*u/2),np.sin(np.pi*u/2)
    def bandpass(self,low,high):
        require(low<high,'Reversed band limits');_,hp=self.cutoff(low);lp,_=self.cutoff(high)
        passed=hp*lp;return passed,np.sqrt(np.maximum(0,1-passed*passed))
    def frame_power(self,z):return np.sum(abs(z)**2*(self.one_sided*self.band)[:,None],axis=0)
    def whole_weights(self,r):
        energy=float(np.sum(self.frame_power(r)));require(energy>1e-18,'Silent reference in analysis bandwidth')
        return np.full(r.shape[1],1/energy)
    def weights(self,r,notes,frames):
        centers=np.arange(r.shape[1])*self.options.hop_frames;half=self.options.window_frames//2
        power=self.frame_power(r);w=np.zeros(r.shape[1]);eligible=[];omitted=[];intervals=[];previous_end=-1
        for note in sorted(notes,key=lambda n:n['start_frame']):
            start=note['start_frame'];stop=start+note['duration_frames']
            require(start>=previous_end,'Overlapping note annotations need separate handling');previous_end=stop
            mask=(centers-half>=start)&(centers+half<=stop)&(centers+half<=frames)
            energy=float(np.sum(power[mask]))
            if not np.any(mask) or energy<=max(1e-18,float(np.sum(power))*1e-10):
                omitted.append(note['index']);continue
            w[mask]=1/energy;eligible.append(note['index'])
            for c in centers[mask]:intervals.append((int(c-half),int(c+half)))
        require(eligible,'No eligible note-contained windows');w/=len(eligible)
        merged=[]
        for a,b in sorted(intervals):
            if merged and a<=merged[-1][1]:merged[-1][1]=max(merged[-1][1],b)
            else:merged.append([a,b])
        return w,dict(notes=len(eligible),note_ids=eligible,omitted_note_ids=omitted,windows=int(np.sum(w>0)),unique_seconds=sum(b-a for a,b in merged)/24000,
            weighting='Each eligible note contributes equal original-reference spectral energy; weights stay fixed for every mask/model.')
    def score(self,r,m,mask,weights):
        require(r.shape==m.shape and mask.shape==(len(self.freq),) and weights.shape==(r.shape[1],),'Mismatched spectral support')
        require(np.isfinite(mask).all() and np.all((mask>=0)&(mask<=1)) and np.isfinite(weights).all() and np.all(weights>=0),'Invalid filter/weights')
        ar,am=abs(r),abs(m);difference=ar-am
        base=(self.one_sided*self.band)[:,None]*weights[None,:];filtered=base*mask[:,None]**2
        s0=float(np.sum(base*ar*ar));sf=float(np.sum(filtered*ar*ar));m0=float(np.sum(base*am*am));mf=float(np.sum(filtered*am*am))
        e0=float(np.sum(base*difference*difference));ef=float(np.sum(filtered*difference*difference))
        require(s0>0,'Silent reference');retained=sf/s0
        return dict(squared_error=ef,reference_energy=sf,reference_retained_fraction=retained,model_retained_fraction=mf/m0 if m0>0 else None,
            error_retained_fraction=ef/e0 if e0>1e-24 else None,
            normalized_error_percent=100*np.sqrt(ef/sf) if retained>=self.options.minimum_retained_fraction else None,
            full_reference_error_percent=100*np.sqrt(ef/s0),missing_squared_error=float(np.sum(filtered*np.maximum(difference,0)**2)),
            excess_squared_error=float(np.sum(filtered*np.maximum(-difference,0)**2)),
            unavailable_reason=None if retained>=self.options.minimum_retained_fraction else 'Less than1% original reference energy retained')
    def residuals(self,r,m):
        require(r.shape==m.shape,'Mismatched residual support');ar,am=abs(r),abs(m)
        rp=np.divide(r,ar,out=np.zeros_like(r),where=ar>0);mp=np.divide(m,am,out=np.zeros_like(m),where=am>0)
        return np.maximum(ar-am,0)*rp*self.band[:,None],np.maximum(am-ar,0)*mp*self.band[:,None]
