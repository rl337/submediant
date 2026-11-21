"""Approximate spectral coloration of the reference, not a reconstruction of session settings."""
from scipy.io import wavfile
from scipy import signal,optimize
import numpy as np,json
from pathlib import Path

out=Path(__file__).resolve().parent
s=out.parent
r,x=wavfile.read(s/'cymbal_amen/Amen-Rock.wav')
r0,y=wavfile.read(s/'cymbal_refs/amen_internal/AmenBrotherBreakNorm_MIX.wav')
assert r==24000 and r0==44100
x=x.astype(float)/32768
y=signal.resample_poly(y.astype(float).mean(axis=-1) if y.ndim>1 else y.astype(float),80,147)
starts=json.loads((s/'cymbal_amen/amen-render-manifest.json').read_text())['bars_s']
cuts=[round(v*r) for v in starts[:5]]
xp=x[cuts[0]:cuts[4]]
yp=y[:len(xp)]
idx=cuts[2]-cuts[0]
bins=np.array([35,65,90,130,200,320,500,800,1250,2000,3150,5000,8000,10000,11800])
def profile(a):
 f,p=signal.welch(a,r,nperseg=4096)
 return np.array([10*np.log10(max(1e-20,p[(f>=lo)&(f<hi)].sum())) for lo,hi in zip(bins[:-1],bins[1:])])
def peak(hz,db,q):
 w=2*np.pi*hz/r; a=np.sin(w)/(2*q); A=10**(db/40)
 return [1+a*A,-2*np.cos(w),1-a*A],[1+a/A,-2*np.cos(w),1-a/A]
def chain(a,v):
 hp,mid,boost,lp=v
 a=signal.sosfilt(signal.butter(2,hp,fs=r,btype='high',output='sos'),a)
 b,c=peak(mid,boost,.55)
 a=signal.lfilter(b,c,a)
 return signal.sosfilt(signal.butter(1,lp,fs=r,output='sos'),a)
def delta(a,b):
 d=profile(a)-profile(b)
 return d-np.average(d,weights=weights)
weights=np.array([1.0,1.1,1.15,1.15,1.1,1,1,1,1,1,1,1,.65,.45])
def rms(d):
 return float(np.sqrt(np.average(d*d,weights=weights)))
def objective(v):
 a=delta(chain(xp,v)[:idx],yp[:idx]); return rms(a)+.06*abs(v[2])
result=optimize.differential_evolution(objective,[(65,230),(180,1500),(0,9),(6000,11800)],seed=71,popsize=6,maxiter=20)
validate={}
v=[float(z) for z in result.x]; full=chain(x,v); yy=full[cuts[0]:cuts[4]]
for k,q in [('fit',slice(0,idx)),('held',slice(idx,len(xp)))]: validate[k]=[rms(delta(xp[q],yp[q])),rms(delta(yy[q],yp[q]))]
# Preserve durations and match perceived mid-band RMS (not raw RMS dominated by the stock sub).
def sensed(a):
 sos=signal.butter(2,[150,6500],btype='bandpass',fs=r,output='sos')
 return np.sqrt(np.mean(signal.sosfilt(sos,a)**2))
full*=sensed(xp)/sensed(yy)
base=x[:cuts[4]+round(.35*r)]; eq=full[:len(base)]; 
for v0 in (base,eq): v0[-int(.16*r):]*=.5*(1+np.cos(np.linspace(0,np.pi,int(.16*r))))
split=(len(base)+round(.65*r))/r
wav=np.r_[base,np.zeros(round(.65*r)),eq]
wavfile.write(out/'Amen-dry-vs-chain.wav',r,np.round(wav*.86/abs(wav).max()*32767).astype(np.int16))
wavfile.write(out/'chain-filtered-full.wav',r,full.astype(np.float32))
print(v,validate,split)
(out/'chain-fit.json').write_text(json.dumps(dict(highpass_hz=v[0],presence_peak_hz=v[1],presence_gain_db=v[2],high_rolloff_hz=v[3],per_band_error_rms_db=validate,second_start=split,bases='both exact same Rock render, filtered vs dry, matching mid-band RMS'),indent=2))
