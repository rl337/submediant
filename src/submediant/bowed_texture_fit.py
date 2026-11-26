"""Versioned conditional texture objective; separate from report-only diagnostics."""
from dataclasses import dataclass
import numpy as np
from scipy import signal
from .component_model import require
from .spectral_energy import BandAnalysisOptions, partition

@dataclass(frozen=True)
class TextureFitOptions:
    window_frames: int=2048
    hop_frames: int=240
    relative_power_floor: float=1e-6
    band_weight: float=.45
    off_weight: float=.25
    envelope_weight: float=.15
    intermittency_weight: float=.15
    def __post_init__(self):
        require(self.window_frames==2048 and self.hop_frames==240,'Unsupported texture objective resolution')
        require(self.relative_power_floor==1e-6,'Unsupported objective floor')
        require((self.band_weight,self.off_weight,self.envelope_weight,self.intermittency_weight)==(.45,.25,.15,.15),'Version the objective before changing weights')

class TextureObjective:
    implementation_id='submediant.conditional-bite-loss-v1'
    def __init__(self,options:TextureFitOptions):
        self.options=options;self.window=np.hanning(2048);self.weights=partition(BandAnalysisOptions())
        self.freq=np.fft.rfftfreq(2048,1/24000);self.normalization=2048*float(self.window@self.window)
        self.highpass=signal.butter(2,2000,btype='highpass',fs=24000,output='sos')
    def transform(self,x):
        require(x.ndim==1 and len(x)>=2048 and len(x)<=7680 and np.isfinite(x).all(),'Invalid fit snippet')
        frames=np.lib.stride_tricks.sliding_window_view(x,2048)[::240]
        return np.fft.rfft((frames-frames.mean(axis=1)[:,None])*self.window,axis=1)
    def masks(self,row,f0):
        count=(row['stop_frame']-row['start_frame']-2048)//240+1;off=[];valid=[]
        band=(self.freq>=80)&(self.freq<=8000)
        for i in range(count):
            start=row['start_frame']+i*240;stop=start+2048
            points=f0[(f0[:,0]>=start)&(f0[:,0]<stop)]
            good=(points[:,1]>0)&(np.abs(1200*np.log2(np.maximum(points[:,1],1e-12)/row['hz']))<=100)
            points=points[good];mask=np.zeros(len(self.freq),dtype=bool)
            ok=len(points)>=3 and np.max(np.diff(np.r_[start,points[:,0],stop]),initial=0)<=960
            if ok:
                lo,hi=float(points[:,1].min()),float(points[:,1].max())
                for h in range(1,int(8000/lo)+2):mask|=(self.freq>=h*lo-2*24000/2048)&(self.freq<=h*hi+2*24000/2048)
                ok=lo*2048/24000>=4 and np.sum(band&~mask)/np.sum(band)>=.12
            off.append(band&~mask);valid.append(ok)
        return np.array(off),np.array(valid),band
    def features(self,x,z,masks,floor):
        off,valid,band=masks;p=abs(z)**2/self.normalization;p[:,1:-1]*=2
        powers=p@self.weights.T
        total=p[:,band].sum(axis=1);off_power=(p*off).sum(axis=1)
        off_share=off_power/np.maximum(total,floor)
        harmonic=np.maximum(0,total-off_power)
        count=len(x)//240;envelope=np.mean(x[:count*240].reshape(count,240)**2,axis=1)
        intermittent=None
        if len(x)>=3840:
            high=signal.sosfilt(self.highpass,x)[240:]
            hp=np.mean(high[:len(high)//120*120].reshape(-1,120)**2,axis=1)
            if float(np.mean(hp))>floor:
                cv=float(np.std(hp)/np.mean(hp));kurt=float(np.mean(high**4)/max(float(np.mean(high**2))**2,floor**2))
                intermittent=np.array([np.log1p(cv),np.log(max(kurt,1)/3)])
        return dict(bands=powers,off=off_share[valid],harmonic=harmonic[valid],envelope=envelope,intermittency=intermittent)
    def prepare(self,reference,row,f0,scale):
        masks=self.masks(row,f0);floor=max(1e-16,scale*scale*self.options.relative_power_floor)
        return dict(reference=self.features(reference,self.transform(reference),masks,floor),masks=masks,floor=floor,row=row)
    def compare(self,x,z,target):
        o=self.options;ref=target['reference'];floor=target['floor'];pred=self.features(x,z,target['masks'],floor)
        def logerr(a,b,scale=1):return float(np.mean((np.log10(np.maximum(a,floor)/np.maximum(b,floor))/scale)**2))
        terms=dict(band=logerr(pred['bands'],ref['bands']),envelope=logerr(pred['envelope'],ref['envelope'],.6))
        weights=dict(band=o.band_weight,envelope=o.envelope_weight)
        if len(ref['off']):terms['off']=float(np.mean(((pred['off']-ref['off'])/.1)**2));weights['off']=o.off_weight
        if ref['intermittency'] is not None and pred['intermittency'] is not None:
            terms['intermittency']=float(np.mean((pred['intermittency']-ref['intermittency'])**2));weights['intermittency']=o.intermittency_weight
        # Missing predicted high-band energy must not remove a supported target term.
        elif ref['intermittency'] is not None:terms['intermittency']=float(np.mean(ref['intermittency']**2)+1);weights['intermittency']=o.intermittency_weight
        score=sum(terms[k]*weights[k] for k in weights)/sum(weights.values())
        return dict(loss=float(score),terms=terms,harmonic_error=logerr(pred['harmonic'],ref['harmonic']) if len(ref['harmonic']) else None,
                    envelope_power_ratio=float(np.mean(pred['envelope'])/max(float(np.mean(ref['envelope'])),floor)),
                    off_eligible_frames=len(ref['off']),intermittency_available=ref['intermittency'] is not None)


def aggregate(rows):
    """Equal strata; equal snippets within a stratum. Also retain natural average."""
    groups={}
    for r in rows:groups.setdefault(r['stratum'],[]).append(r)
    means={name:float(np.mean([r['loss'] for r in values])) for name,values in groups.items()}
    harmonic=[r['harmonic_error'] for r in rows if r['harmonic_error'] is not None]
    low=[r['envelope_power_ratio'] for r in rows if r['stratum']=='low-bite']
    return dict(loss=float(np.mean(list(means.values()))),strata=means,natural_loss=float(np.mean([r['loss'] for r in rows])),
                harmonic_error=float(np.mean(harmonic)) if harmonic else None,low_bite_max_power_ratio=max(low) if low else None,
                snippets=len(rows),note_ids=sorted({r['note_id'] for r in rows}))
