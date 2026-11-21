import json, pathlib, numpy as np
from scipy.signal import butter,sosfilt
SR=24000
EDGES=[55,130,300,700,1600,3600,8000]
WINDOWS=np.array([0,12,35,90,180,340,600])
FILTERS=[butter(3,[a,b],btype='bandpass',output='sos',fs=SR) for a,b in zip(EDGES,EDGES[1:])]
def powers(a):
 z=np.array([sosfilt(q,a) for q in FILTERS])
 return np.array([np.sum(z[:,l*24:r*24]**2,axis=1) for l,r in zip(WINDOWS,WINDOWS[1:])]).T

def carrier(fund,seed):
 rng=np.random.default_rng(seed)
 t=np.arange(14400)/SR
 # random stick-band residual, membrane body with inharmonic modal ratios.
 modes=np.array([1,1.49,1.95,2.30,2.65,3.16,3.58,4.13,4.71,5.35,6.07,6.87,7.75])*fund
 s=[]
 for lo,hi,sos in zip(EDGES,EDGES[1:],FILTERS):
  q=modes[(modes>=lo)&(modes<hi)]
  white=sosfilt(sos,rng.standard_normal(len(t)))
  white/=np.std(white)
  if len(q):
   phases=rng.uniform(-np.pi,np.pi,len(q))
   modal=np.sin(2*np.pi*q[:,None]*t[None,:]+phases[:,None]).sum(0)
   modal/=np.std(modal)
   s.append(modal*.96+white*(.12 if hi<=700 else .6))
  else: s.append(white)
 return np.array(s)

def levels(cfg,v,stage='both'):
 assert stage in ('gain','attack','decay','both')
 v=np.clip(v,0,1)
 p=np.array(cfg['intercept'])
 sl=np.array(cfg['slope'])
 # Attack option alters 0–35 ms relative band energies, decay option >35 ms.
 active={'gain':[0]*6,'attack':[1,1,0,0,0,0],'decay':[0,0,1,1,1,1],'both':[1]*6}[stage]
 p=10**((p+sl*(v-.5)*active)/10)
 db=cfg['gain'][0]+cfg['gain'][1]*(v-.5)
 return p/p.sum(),10**(db/10)

def synth(cfg,v,stage='both',seed=0,scale=1):
 p,energy=levels(cfg,v,stage); c=carrier(cfg['fund'],seed)
 t=np.arange(c.shape[1])
 centers=np.r_[0,(WINDOWS[:-1]+WINDOWS[1:])/2,600]*24
 # fit smooth band amplitude envelopes against target segment RMS, iterating
 # against each unscaled synthetic carrier only.
 a=np.sqrt(p/(np.diff(WINDOWS)*24))
 for i in range(5):
  tmp=np.array([np.interp(t,centers,np.r_[0,x,x[-1]*.12]) for x in a])*c
  got=np.array([np.sum(tmp[:,l*24:r*24]**2,axis=1) for l,r in zip(WINDOWS,WINDOWS[1:])]).T
  a*=np.clip(np.sqrt(p/np.maximum(got,1e-20)),.3,3)
 tmp=np.array([np.interp(t,centers,np.r_[0,x,x[-1]*.12]) for x in a])*c
 y=tmp.sum(0)
 return y*(np.sqrt(energy/np.dot(y,y))*scale)
if __name__=='__main__':
 import argparse
 from scipy.io.wavfile import write
 ap=argparse.ArgumentParser()
 ap.add_argument('piece',choices=['htom_center','ltom_center']); ap.add_argument('velocity',type=float); ap.add_argument('out')
 ap.add_argument('--stage',default='both',choices=['gain','attack','decay','both']); a=ap.parse_args()
 c=json.loads(pathlib.Path(__file__).with_name('fit.json').read_text())[a.piece]
 y=synth(c,a.velocity,a.stage,scale=.45)
 write(a.out,SR,np.asarray(y,np.float32))
