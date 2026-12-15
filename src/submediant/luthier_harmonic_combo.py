"""Bounded reference-conditioned harmonic amplitude interventions, not synthesis physics."""
from dataclasses import dataclass
import numpy as np
from scipy import signal,ndimage
from submediant.component_model import require
from submediant.luthier_harmonic_detail import HarmonicDetailConfig

@dataclass(frozen=True)
class HarmonicComboOptions:
    window:int=2048
    hop:int=256
    maximum_db:float=24.
    def __post_init__(self):
        require((self.window,self.hop,self.maximum_db)==(2048,256,24.),'Unsupported combo protocol')

class HarmonicCombo:
    def __init__(self,options:HarmonicComboOptions):self.options=options
    def stft(self,x):
        x=np.asarray(x,dtype=float)
        require(x.ndim==2 and x.shape[1]==24000 and 1<=len(x)<=4 and np.isfinite(x).all(),'Expected finite channel-first one-second audio')
        return signal.stft(x,fs=24000,window='hann',nperseg=2048,noverlap=1792,boundary='zeros',padded=True)
    def inverse(self,z):
        return signal.istft(z,fs=24000,window='hann',nperseg=2048,noverlap=1792,boundary=True)[1][:,:24000]
    def prepare(self,reference,baseline,pitch):
        hz,t,z=self.stft(baseline);_,_,rz=self.stft(reference.T)
        require(np.asarray(baseline).shape==(4,24000),'Four receivers required')
        f=np.interp(t,np.arange(24000)/24000,pitch)
        require(np.isfinite(f).all() and f.min()>=100 and f.max()<=2000,'Invalid frozen pitch')
        n=min(48,int(12000/f.max()-.5));rp=np.mean(abs(rz)**2,axis=0);mp=np.mean(abs(z)**2,axis=0)
        weights=np.ones(len(hz));weights[1:-1]=2;rp*=weights[:,None];mp*=weights[:,None]
        rc=np.zeros((n,len(t)));mc=rc.copy()
        for j in range(len(t)):
            for h in range(1,n+1):
                mask=(hz>=(h-.5)*f[j])&(hz<(h+.5)*f[j]);rc[h-1,j]=rp[mask,j].sum();mc[h-1,j]=mp[mask,j].sum()
        rt=rp.sum(axis=0);mt=mp.sum(axis=0);active=(rt>rt.max()*1e-6)&(mt>mt.max()*1e-6)&(t>=.15)&(t<=.9)
        require(active.sum()>=8,'Insufficient active frames')
        rmean=rc[:,active].sum(axis=1)/rt[active].sum();mmean=mc[:,active].sum(axis=1)/mt[active].sum()
        floor=1e-10;static=.5*np.log(np.maximum(rmean,floor)/np.maximum(mmean,floor))
        rshare=rc/np.maximum(rt,1e-30);mshare=mc/np.maximum(mt,1e-30)
        motion=.5*np.log(np.maximum(rshare,floor)/np.maximum(rmean[:,None],floor)*np.maximum(mmean[:,None],floor)/np.maximum(mshare,floor))
        reliable=active[None,:]&(rshare>=1e-8)&(mshare>=1e-10)
        motion=np.where(reliable,motion,0.);motion=ndimage.gaussian_filter1d(motion,1.,axis=1,mode='nearest')
        gate=np.minimum(np.clip((t-.1)/.05,0,1),np.clip((.95-t)/.05,0,1));gate*=(rt>rt.max()*1e-6)&(mt>mt.max()*1e-6)
        return dict(hz=hz,t=t,z=z,f=f,static=static,motion=motion,mc=mc,gate=gate,
            weak=np.flatnonzero(mmean<1e-8).tolist(),active=active,reliable=reliable)
    def gain_field(self,state,kind,strength):
        require(kind in ('static','motion','both','reversed') and strength in (0.,.5,1.),'Invalid factorial arm')
        s=state;limit=self.options.maximum_db*np.log(10)/20;g=s['gate'];raw=s['motion'].copy()
        if kind=='reversed':
            for h in range(len(raw)):
                indices=np.flatnonzero(s['reliable'][h]);raw[h,indices]=raw[h,indices[::-1]]
        motion_gate=g[None,:]*ndimage.gaussian_filter1d(s['reliable'].astype(float),1.,axis=1,mode='nearest')*s['reliable']
        motion=raw*strength*motion_gate
        # Solve normalization after clipping, including the unity boundary gate.
        for h in range(len(motion)):
            weight=s['mc'][h];lo,hi=-100.,100.
            for _ in range(60):
                mid=(lo+hi)/2;value=np.clip(motion[h]+mid*motion_gate[h],-limit,limit)
                if np.sum(weight*np.exp(2*value))>weight.sum():hi=mid
                else:lo=mid
            motion[h]=np.clip(motion[h]+((lo+hi)/2)*motion_gate[h],-limit,limit)
        static_raw=s['static'][:,None]*strength*g
        static=np.clip(static_raw,-limit,limit)
        loggain=static if kind=='static' else motion if kind in ('motion','reversed') else static+motion
        clipped=(abs(loggain)>=limit-1e-10) | ((abs(static_raw)>limit) if kind in ('static','both') else False);loggain=np.clip(loggain,-limit,limit)
        bank=np.zeros((len(s['hz']),len(s['t'])))
        for j in range(len(s['t'])):
            anchors=np.r_[0,(np.arange(len(loggain))+1)*s['f'][j],(len(loggain)+.5)*s['f'][j],12000]
            bank[:,j]=np.interp(s['hz'],anchors,np.r_[0,loggain[:,j],0,0])
        return bank,dict(clippedCellFraction=float(np.mean(clipped)),clippedCellEnergyFraction=float(np.sum(s['mc']*clipped)/np.sum(s['mc'])),weakBaselineHarmonics=[int(i+1) for i in s['weak']],
            harmonicLogGainMin=float(loggain.min()),harmonicLogGainMax=float(loggain.max()),estimatedMotionPowerRatio=(np.sum(s['mc']*np.exp(2*motion),axis=1)/np.maximum(s['mc'].sum(axis=1),1e-30)).tolist())
    def transform(self,state,baseline,kind,strength):
        require(kind in ('static','motion','both','reversed') and strength in (0.,.5,1.),'Invalid factorial arm')
        if strength==0:return np.array(baseline,copy=True),dict(neutral=True)
        bank,metadata=self.gain_field(state,kind,strength)
        y=self.inverse(state['z']*np.exp(bank)[None,:,:]);raw_energy=float(np.sum(y*y)/np.sum(baseline*baseline));gain=1/np.sqrt(raw_energy);y*=gain
        base_rms=np.array([np.sqrt(np.mean(baseline[:,i:i+960]**2)) for i in range(0,23041,240)])
        out_rms=np.array([np.sqrt(np.mean(y[:,i:i+960]**2)) for i in range(0,23041,240)])
        db=20*np.log10(np.maximum(out_rms,1e-20)/np.maximum(base_rms,1e-20))
        return y,dict(**metadata,energyCompensation=gain,rawEnergyRatio=raw_energy,peak=float(abs(y).max()),envelopeDriftDbRms=float(np.sqrt(np.mean(db*db))),envelopeDriftDbMax=float(abs(db).max()))

class HarmonicComboConfig(HarmonicDetailConfig):
    """Compose bounded reference-conditioned harmonic amplitude interventions, not synthesis physics.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_harmonic_combo_options()``: ``HarmonicComboOptions()``.
        * ``get_harmonic_combo_class()``: ``HarmonicCombo``.

    Examples:
        >>> config = HarmonicComboConfig()
        >>> type(config.get_harmonic_combo_options()).__name__
        'HarmonicComboOptions'"""
    def get_harmonic_combo_options(self):return HarmonicComboOptions()
    def get_harmonic_combo_class(self):return HarmonicCombo
    def configure(self):
        super().configure();self.register_instance(HarmonicComboOptions,self.get_harmonic_combo_options());self.register(HarmonicCombo,self.get_harmonic_combo_class(),singleton=True)
