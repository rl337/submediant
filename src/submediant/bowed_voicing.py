"""Report-only harmonic balance for matched bowed-note interiors."""
from dataclasses import dataclass
import numpy as np
from scipy.signal import find_peaks
from .component_model import require

@dataclass(frozen=True)
class VoicingOptions:
    window: int=4096
    max_harmonic: int=16
    def __post_init__(self):
        require(self.window==4096 and self.max_harmonic==16,'Version voicing resolution changes')

class BowedVoicingAnalyzer:
    def __init__(self,options:VoicingOptions):
        self.options=options;self.freq=np.fft.rfftfreq(options.window,1/24000);self.window=np.hanning(options.window)
    def analyze(self,x,hz_range):
        require(len(x)==self.options.window and np.isfinite(x).all(),'Expected finite complete voicing window')
        lo,hi=hz_range;require(0<lo<=hi and lo*len(x)/24000>=4,'Insufficient pitch cycles')
        band=(self.freq>=80)&(self.freq<=8000);halfwidth=2*24000/len(x)
        masks=[];occupied=np.zeros(len(self.freq),dtype=bool);shares=[]
        p=abs(np.fft.rfft((x-np.mean(x))*self.window))**2
        total=float(p[band].sum());require(total>1e-20,'Silent voicing window')
        for h in range(1,int(8000/lo)+2):
            mask=band&(self.freq>=h*lo-halfwidth)&(self.freq<=h*hi+halfwidth)
            masks.append(mask);occupied|=mask
        overlap=np.sum(masks,axis=0)>1
        for h,mask in enumerate(masks[:self.options.max_harmonic],1):
            shares.append(float(p[mask].sum()/total) if h*hi+halfwidth<=8000 and not np.any(mask&overlap) else None)
        shares.extend([None]*(self.options.max_harmonic-len(shares)))
        off=band&~occupied
        first=np.any(masks[:self.options.max_harmonic],axis=0)
        peaks,_=find_peaks(p,distance=3);peaks=[i for i in peaks if off[i] and p[i]>total*1e-5]
        peaks=sorted(peaks,key=lambda i:p[i],reverse=True)[:8]
        return dict(harmonic_shares=shares,first16_union_share=float(p[first].sum()/total),higher_harmonic_exclusive_share=float(p[occupied&~first].sum()/total),off_share=float(p[off].sum()/total),off_band_coverage=float(np.sum(off)/np.sum(band)),
                    residual_peaks=[dict(hz=float(self.freq[i]),bin_power_share=float(p[i]/total)) for i in peaks],
                    spectrum_share=p/total,off_share_qualified=bool(np.sum(off)/np.sum(band)>=.12),unresolved_harmonics=[i+1 for i,v in enumerate(shares) if v is None])
