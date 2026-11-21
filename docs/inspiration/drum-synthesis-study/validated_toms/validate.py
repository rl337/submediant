import json,re,subprocess
from pathlib import Path
import numpy as np
from scipy.signal import welch,find_peaks
from tom import synth,powers
ROOT=Path(__file__).resolve().parent.parent/'velocity_tom'
def file(p):
 a=np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-ac','1','-ar','24000','-f','f32le','-']),dtype='<f4')
 e=np.convolve(a*a,np.ones(24)/24,mode='same')
 n=np.flatnonzero(e>.0025*e.max())[0]
 a=a[max(0,n-12):]
 return np.pad(a,(0,max(0,14400-len(a))))[:14400]
def feats(x):
 p=powers(x); power=p.sum(); return p/power,power
db=lambda b:10*np.log10(np.maximum(b,10**(-4.5)))
cfg={};report={}
for piece in ('htom_center','ltom_center'):
 ps=sorted((int(re.search(r'vl(\d+)',p.stem)[1]),p) for p in ROOT.glob(f'mid_{piece}_vl*.flac'))
 y=np.array([file(p) for _,p in ps]); fs=[feats(x) for x in y]
 p=np.array([z for z,e in fs]); E=np.array([e for z,e in fs])
 v=(np.array([i for i,p in ps])-1)/15
 train=np.arange(len(v))%2==0; train[-1]=True
 z,pp=welch(y[train],24000,nperseg=4096)
 q=pp.mean(0)
 peaks=np.flatnonzero((z>=65)&(z<=250)); fund=z[peaks[np.argmax(q[peaks])]]
 D=np.c_[np.ones(train.sum()),v[train]-.5]
 f=np.linalg.lstsq(D,db(p[train]).reshape(train.sum(),-1),rcond=None)[0].reshape(2,*p.shape[1:])
 fit={'fund':float(fund),'intercept':f[0].tolist(),'slope':f[1].tolist(),'gain':np.linalg.lstsq(D,10*np.log10(E[train]),rcond=None)[0].tolist()}
 cfg[piece]=fit
 active=np.median(p[train],axis=0)>10**(-3.8)
 curves={}
 for stage in ('gain','attack','decay','both'):
  # average independent synth seed features before comparison
  zz=np.array([np.mean([feats(synth(fit,a,stage,seed))[0] for seed in (20,21,22)],axis=0) for a in v[~train]])
  err=np.abs(db(zz)-db(p[~train]))
  curves[stage]=[float(err[:,m].mean()) for m in (active,active & (np.arange(6)<2),active & (np.arange(6)>=2))]
 report[piece]={'MAE_all_attack_decay':curves,'fundHz':fund,'held':[ps[i][0] for i in np.flatnonzero(~train)]}
Path('fit.json').write_text(json.dumps(cfg,indent=2));Path('validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
