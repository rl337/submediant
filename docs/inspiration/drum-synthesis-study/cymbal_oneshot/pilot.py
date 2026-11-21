import sys, subprocess as sp
import numpy as np
from scipy import optimize, signal
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parent.parent/'cymbal_amen_tune'))
from snare_optimized import synthesize, FIT
N=2400; FS=24000
freq=np.fft.rfftfreq(4096,1/FS); bins=np.searchsorted(freq,[80,160,300,600,1000,1800,3000,5000,8500])
win=signal.windows.tukey(N,.12); ti=np.array([0,6,13,25,45,70,100])*24
def feature(x):
 x=x[:N]
 e=np.abs(np.fft.rfft(x*win,4096))**2
 b=np.array([sum(e[a:b]) for a,b in zip(bins,bins[1:])]); p=np.diff(np.cumsum(np.r_[0,x*x])[ti])
 return np.r_[10*np.log10(np.maximum(b/b.sum(),1e-5)),10*np.log10(np.maximum(p/p.sum(),1e-5))]
def ref(k):
 f=f'snaremic_snare_center_vl{k}.flac'
 x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','24000','-f','f32le','-']),dtype='<f4')
 p=np.convolve(x*x,np.ones(24)/24,'same')
 j=max(0,np.flatnonzero(p>.01*np.max(p[:6000]))[0]-12)
 return feature(x[j:])
def stats(ks,seeds,policy):
 err=np.array([np.abs(refs[k]-feature(synthesize(seed=s,velocity=.17+.26*k/14,ghost=True,preset='tape',values=policy))) for k in ks for s in seeds])
 return np.mean(err[:,:8]),np.mean(err[:,8:])
refs={k:ref(k) for k in [1,4,8,14]}
bounds=[(.28,3.6)]*6+[(.45,1.7)]
def objective(p):
 a,b=stats([1,8],[31,49],p)
 return .7*a+.3*b+.18*np.mean(np.log(p/np.array(FIT[True]))**2)
fit=optimize.differential_evolution(objective,bounds,maxiter=21,popsize=4,polish=False,seed=109,x0=FIT[True]).x
for ii in [True,False]:
 for name,p in [('amen',FIT[True]),('layer_fit',fit)]:
  print('train' if ii else 'held',name,stats([1,8] if ii else [4,14],[31,49] if ii else [82,95,101,644],p),flush=True)
print(fit.tolist())
