from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
from dynamic_crash import synthesize, RATE
from scipy.ndimage import uniform_filter1d
def feat(x,f,low,high,win0=(0,.05),win1=(.3,.8)):
 x=x[:round(1.1*f)]
 z=signal.sosfilt(signal.butter(4,[low,high],fs=f,btype='bandpass',output='sos'),x)
 return 10*np.log10(np.mean(z[round(win1[0]*f):round(win1[1]*f)]**2)/np.mean(z[round(win0[0]*f):round(win0[1]*f)]**2))
band=[(1500,3000),(3000,6000),(6000,11000)]
for dyn in (False,True):
 vals=[]
 for v in (.23,.55,.87):
  xx=[synthesize(seed=k,velocity=v,dynamic=dyn) for k in (313,907,3125)]
  vals.append(np.median([[feat(x,RATE,*b) for b in band] for x in xx],axis=0))
 print(dyn,np.around(vals,2), 'delta',np.around(vals[-1]-vals[0],2))
root=Path(__file__).resolve().parent.parent/'cymbal_refs/raw_wav'
for rr in (1,2,3):
 vals=[]
 for v in (1,2,3):
  f,x=wavfile.read(root/f'crash_vl{v}_rr{rr}.wav'); x=x.mean(axis=1)/2**31
  p=uniform_filter1d(x*x,size=round(f*.001)); i=max(0,np.flatnonzero(p>.003*max(p[:round(f*.25)]))[0]-round(.001*f));x=x[i:]
  vals.append(np.array([feat(x,f,*b) for b in band]))
 print('ref',rr,np.around(vals,2),'delta',np.around(vals[-1]-vals[0],2))
