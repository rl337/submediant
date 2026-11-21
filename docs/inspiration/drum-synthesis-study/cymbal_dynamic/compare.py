import numpy as np, scipy.signal as s
from pathlib import Path
from scipy.io import wavfile
from collections import defaultdict
root=Path(__file__).resolve().parent.parent/'cymbal_refs/raw_wav'
freqs=[250,750,1500,3000,6000,12000]
pieces=('ride','crash','hhc','hho','ridebell')
def compute(p):
 fs,x=wavfile.read(p);x=x.astype(float)/2**31;x=x.mean(axis=1); 
 y=s.sosfilt(s.butter(2,1800,fs=fs,btype='high',output='sos'),x)
 ml=np.convolve(y*y,np.ones(round(fs*.001))/round(fs*.001),mode='same')
 onset=max(0,np.flatnonzero(ml>.002*max(ml[:int(.4*fs)]))[0]-round(fs*.0005))
 x=x[onset:]; t=np.cumsum(x*x); q=np.searchsorted(t,t[-1]*.9)/fs
 d=.900 if p.name.startswith(('ride','crash')) else .200
 edges=np.arange(0,d+.001,.025)
 v=[]; tail=[]; slopes=[]; ratios=[]
 for low,high in zip(freqs,freqs[1:]):
  z=s.sosfilt(s.butter(4,[low,high],fs=fs,btype='bandpass',output='sos'),x)
  ze=z*z; c=np.cumsum(np.r_[0,ze]); en=np.diff(c[np.minimum((edges*fs).astype(int),len(z))]); a=np.mean(en[:2]); 
  f=10*np.log10(np.maximum(en/a,1e-5))
  fb=10*np.log10(np.maximum(en/(t[min(len(t)-1,round(.05*fs))]/2),1e-8))
  v+=list(fb[2:])
  a0,b0=(.15,.65) if d>.3 else (.05,.15)
  a1,b1=round(a0/.025),round(b0/.025)
  slopes.append(np.polyfit((edges[:-1]+.0125)[a1:b1],f[a1:b1],1)[0])
  a0,b0=(.300,.800) if d>.3 else (.075,.175)
  ratios.append(10*np.log10(np.average(en[round(a0/.025):round(b0/.025)])/a))
 return np.array(v),q,np.array(slopes),np.array(ratios),10*np.log10(t[min(len(t)-1,round(.05*fs))]),len(z)/fs
for p in pieces:
 data={(int(f.stem.split('_')[1][2:]),int(f.stem.split('_')[2][2:])):compute(f) for f in sorted(root.glob(p+'_*.wav'))}
 L=sorted({i for i,j in data}); R=sorted({j for i,j in data}); X=np.array([[data[l,r][0] for r in R] for l in L]); 
 print(p,'layers',L,'rr',R)
 for l in L:
  vals=[data[l,r] for r in R]
  print(l,'E90',round(1000*np.median([v[1] for v in vals])), 'slope',np.median([v[2] for v in vals],axis=0).round(1),'ratio',np.median([v[3] for v in vals],axis=0).round(1),'attack',round(np.median([v[4] for v in vals]),1),'min_dur',round(min(v[5] for v in vals),2))
 # same holdout samples for both models; slope regularization a 15% shrink toward fixed shape
 a=[];b=[]
 z=np.linspace(-1,1,len(L))
 for j in range(len(R)):
  tr=np.delete(X,j,axis=1).mean(axis=1); k=np.polyfit(z,tr,1)
  a.append(np.mean(np.abs(X[:,j,:]-np.mean(tr,axis=0))))
  b.append(np.mean(np.abs(X[:,j,:]-(k[1][None,:]+.85*z[:,None]*k[0][None,:]))))
 print('loo MAE sample by rr pooled vs linear',np.round(a,2),np.round(b,2),np.mean(a).round(2),np.mean(b).round(2))
 # leave the target velocity and target take index completely out; n=3 target clips
 a=[]; b=[]
 for i,l in enumerate(L[1:-1],1):
  for j in range(len(R)):
   tr=np.delete(np.delete(X,i,axis=0),j,axis=1).mean(axis=1); zt=np.delete(z,i)
   k=np.polyfit(zt,tr,1)
   a.append(np.mean(np.abs(X[i,j,:]-tr.mean(0))))
   b.append(np.mean(np.abs(X[i,j,:]-(k[1]+.85*z[i]*k[0]))))
 print('held interior layer + RR fixed vs linear',round(float(np.mean(a)),2),round(float(np.mean(b)),2))
