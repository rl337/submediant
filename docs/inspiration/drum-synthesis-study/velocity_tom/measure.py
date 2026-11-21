import numpy as np, subprocess
from scipy.signal import resample_poly, butter,sosfilt
from pathlib import Path
from collections import defaultdict
import re,json
sr=24000
BP=np.array([55,130,300,700,1600,3600,8000])
W=np.array([0,12,35,90,180,340,600])
filters=[butter(3,[a,b],btype='bandpass',output='sos',fs=sr) for a,b in zip(BP,BP[1:])]
d=defaultdict(list)
for p in sorted(Path('.').glob('mid_*tom*.flac')):
 try:
  a=np.frombuffer(subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(p),"-ac","1","-ar","24000","-f","f32le","-"]),dtype="<f4"); f=24000
  if a.ndim==2:a=a.mean(axis=1)
  if f==48000:a=resample_poly(a,1,2)
  assert f in (48000,24000)
 except Exception as e:
  print(p,e);continue
 # broadband envelope with a 1ms smoothing kernel and a relative onset threshold
 y=np.convolve(a*a,np.ones(24)/24,mode='same')
 n=int(np.flatnonzero(y>.0025*y.max())[0])
 a=a[max(0,n-12):]
 a=np.pad(a,(0,max(0,14400-len(a))))[:14400]
 # Filter whole attack+decay to prevent block-edge mixing
 z=np.array([sosfilt(q,a) for q in filters])
 e=np.array([np.sum(z[:,l*24:r*24]**2,axis=1) for l,r in zip(W,W[1:])]).T
 v=np.arange(len(a))
 e90=np.searchsorted(np.cumsum(a*a),.9*np.dot(a,a))/24
 meta=re.match(r'mid_(.*)_vl(\d+)',p.stem)
 if not meta:
  print('bad name',p);continue
 d[meta[1]].append((int(meta[2]),e,float(e90)))
r={}
for k,items in d.items():
 if len(items)<6:continue
 items=sorted(items,key=lambda x:x[0]); V=np.array([i[0] for i in items]); A=np.array([i[1] for i in items]); T=A.sum((1,2)); E90=np.array([i[2] for i in items]);
 S=A/T[:,None,None]
 # cap weak bins to 45 dB off the whole-hit energy and omit bands/windows that never exceed -38dB
 L=10*np.log10(np.maximum(S,10**(-4.5)))
 active=np.median(S,axis=0)>10**(-3.8)
 L=L[:,active]
 v=(V-V.min())/max(1,np.ptp(V))
 # alternate interior layers held; retain min/max for interpolation only
 keep=np.arange(len(V))%2==0;keep[-1]=1
 # comparator: fixed shape at every intensity (fit mean per cell), and per-cell linear abundance intensity slopes
 f0=L[keep].mean(0)
 lin=np.linalg.lstsq(np.c_[np.ones(keep.sum()),v[keep]],L[keep],rcond=None)[0]
 err0=np.mean(abs(L[~keep]-f0));err1=np.mean(abs(L[~keep]-(np.c_[np.ones((~keep).sum()),v[~keep]]@lin)))
 E=10*np.log10(T)
 low=V <=np.quantile(V,.25); high=V >=np.quantile(V,.75)
 gate=lambda s:[float(np.median(s[low])),float(np.median(s[high]))]
 pct_attack=S[:,:,:2].sum((1,2))*100
 pct_high=S[:,3:,:].sum((1,2))*100
 pct_low=S[:,:2,:].sum((1,2))*100
 r[k]={'n':len(V),'levels':V.tolist(),'held':V[~keep].tolist(),'gain_low_hi':gate(E),'e90_low_hi': gate(E90),'attack_0_35_pct_low_hi':gate(pct_attack),'high_over700_pct_low_hi':gate(pct_high),'low_55_300_pct_low_hi':gate(pct_low),'held_db_mae_fixed_and_linear':[err0,err1],'active_cells':int(active.sum())}
print(json.dumps(r,indent=2))
