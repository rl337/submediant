"""Continuous phrase harmonic correction with explicit note-local support."""
from dataclasses import dataclass
import numpy as np
from scipy import signal,ndimage
from submediant.component_model import require
from submediant.luthier_harmonic_combo import HarmonicCombo,HarmonicComboConfig

@dataclass(frozen=True)
class PhraseComboOptions:
    maximum_frames:int=720000
    minimum_windows:int=8
    window_frames:int=2048
    support_window_frames:int=2048
    def __post_init__(self):
        require((self.maximum_frames,self.minimum_windows,self.support_window_frames)==(720000,8,2048),'Unsupported phrase protocol')
        require(self.window_frames in (512,1024,2048),'Unsupported phrase window')

class PhraseCombo:
    def __init__(self,options:PhraseComboOptions,combo:HarmonicCombo):self.options=options;self.combo=combo
    def render(self,reference,baseline,events,strength=1.,kind='both'):
        ref=np.asarray(reference);base=np.asarray(baseline)
        require(base.ndim==2 and base.shape[0]==4 and 2048<=base.shape[1]<=self.options.maximum_frames and ref.shape==(base.shape[1],) and np.isfinite(base).all() and np.isfinite(ref).all(),'Invalid bounded phrase')
        require(strength in (0.,1.),'Fixed full strength or neutral only')
        require(kind in ('static','both'),'Supported phrase arms: static, both')
        window=self.options.window_frames;half=self.options.support_window_frames//2
        kwargs=dict(fs=24000,window='hann',nperseg=window,noverlap=window-256,boundary='zeros',padded=True)
        hz,t,z=signal.stft(base,**kwargs);_,_,rz=signal.stft(ref,**kwargs)
        inverse=lambda zz:signal.istft(zz,fs=24000,window='hann',nperseg=window,noverlap=window-256,boundary=True)[1][:,:len(ref)]
        np.testing.assert_allclose(inverse(z),base,rtol=1e-12,atol=1e-13)
        weights=np.ones(len(hz));weights[1:-1]=2
        rp=abs(rz)**2*weights[:,None];mp=np.mean(abs(z)**2,axis=0)*weights[:,None]
        centers=np.rint(t*24000).astype(int);bank=np.zeros_like(rp);owned=np.zeros(len(t),bool);reports=[];active_samples=np.zeros(len(ref),bool)
        for e in events:
            start,end=e['start'],e['end'];require(0<=start<end<=len(ref),'Event outside phrase')
            active_samples[start:end]=True
            ix=np.flatnonzero((centers-half>=start)&(centers+half<=end))
            if len(ix)<self.options.minimum_windows:
                reports.append(dict(index=e['index'],status='bypassed-short',windows=len(ix)));continue
            require(not owned[ix].any(),'Overlapping note-owned analysis windows')
            f=np.interp(centers[ix]-start,e['pitch_frames'],e['pitch_hz']);require(np.isfinite(f).all() and f.min()>=100 and f.max()<=2000,'Invalid pitch path')
            count=min(48,int(12000/f.max()-.5));rc=np.zeros((count,len(ix)));mc=rc.copy()
            for j,k in enumerate(ix):
                for h in range(1,count+1):
                    mask=(hz>=(h-.5)*f[j])&(hz<(h+.5)*f[j]);rc[h-1,j]=rp[mask,k].sum();mc[h-1,j]=mp[mask,k].sum()
            rt=rp[:,ix].sum(axis=0);mt=mp[:,ix].sum(axis=0);valid=(rt>rt.max()*1e-6)&(mt>mt.max()*1e-6)
            if valid.sum()<8:
                reports.append(dict(index=e['index'],status='bypassed-energy',windows=int(valid.sum())));continue
            rm=rc[:,valid].sum(axis=1)/rt[valid].sum();mm=mc[:,valid].sum(axis=1)/mt[valid].sum();floor=1e-10
            static=.5*np.log(np.maximum(rm,floor)/np.maximum(mm,floor));rs=rc/np.maximum(rt,1e-30);ms=mc/np.maximum(mt,1e-30)
            reliable=valid[None,:]&(rs>=1e-8)&(ms>=1e-10)
            motion=.5*np.log(np.maximum(rs,floor)/np.maximum(rm[:,None],floor)*np.maximum(mm[:,None],floor)/np.maximum(ms,floor))
            motion=ndimage.gaussian_filter1d(np.where(reliable,motion,0.),1.,axis=1,mode='nearest')
            # Only fully contained windows are modified; soften first/last centers.
            distance=np.minimum(centers[ix]-(start+half),(end-half)-centers[ix]);gate=np.clip(distance/600.,0,1)*valid
            state=dict(hz=hz,t=t[ix],f=f,static=static,motion=motion,mc=mc,gate=gate,reliable=reliable,weak=np.flatnonzero(mm<1e-8))
            gain,metadata=self.combo.gain_field(state,kind,strength);bank[:,ix]=gain;owned[ix]=True
            reports.append(dict(index=e['index'],status=kind,windows=len(ix),reliableWindows=int(valid.sum()),reliableCellCount=int(reliable.sum()),modifiedWindows=int(np.count_nonzero(gate)),**metadata))
        raw=inverse(z*np.exp(bank)[None,:,:]);outside=~active_samples
        spill=float(np.max(abs(raw[:,outside]-base[:,outside]))) if outside.any() else 0.
        energy=float(np.sum(raw*raw)/max(np.sum(base*base),1e-30));require(np.isfinite(energy) and energy>0,'Silent/nonfinite phrase')
        gain=1/np.sqrt(energy);y=raw*gain
        if strength==0:y=base.copy()
        require(np.isfinite(y).all(),'Nonfinite output')
        return y,dict(notes=reports,energyCompensation=gain,rawEnergyRatio=energy,neutralMaxError=float(np.max(abs(inverse(z)-base))),restDeltaBeforeGlobalGain=spill,ownedWindows=int(owned.sum()),totalWindows=len(t),samplePeak=float(abs(y).max()))

class PhraseComboConfig(HarmonicComboConfig):
    """Compose continuous phrase harmonic correction with explicit note-local support.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_phrase_combo_options()``: ``PhraseComboOptions()``.
        * ``get_phrase_combo_class()``: ``PhraseCombo``.

    Examples:
        >>> config = PhraseComboConfig()
        >>> type(config.get_phrase_combo_options()).__name__
        'PhraseComboOptions'"""
    def get_phrase_combo_options(self):return PhraseComboOptions()
    def get_phrase_combo_class(self):return PhraseCombo
    def configure(self):
        super().configure();self.register_instance(PhraseComboOptions,self.get_phrase_combo_options());self.register(PhraseCombo,self.get_phrase_combo_class(),singleton=True)
