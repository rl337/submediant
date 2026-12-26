import json
import numpy as np
from pyiv import get_injector
from acceptance.config import AcceptanceConfig
from acceptance.joint import JointActions
from acceptance.captures import capture
raw={(a,s,t):(complex(*v[:2]),complex(*p[:2]),p) for a,s,t,j,b,v,net,balance,back,p,*_ in capture("re29-re30")}
print(next(iter(raw.values())),flush=True)
for row in json.load(open('build/luthier2/incoming17/after.json')):
 args=row['args']
 obj=get_injector(AcceptanceConfig()).inject(JointActions)
 _,pred,groups,train,held,y,target=obj.baseline(**args)
 n=len(train)
 t=np.array([r.take.ramp_ms for r in train+held])
 z=[]
 for a in train+held:
  v,p,vals=raw[args['aim_um'],a.take.seed,a.take.ramp_ms]
  theta=np.angle(v/p)
  z.append([np.cos(theta),np.sin(theta)] if args['signed'] else [np.log(vals[3])])
 z=np.array(z)
 w=np.c_[z[:n],y]
 for d in set(t[:n]):
  sel=t[:n]==d
  w[sel]-=w[sel].mean(0)
 k=z.shape[1]
 weights=np.linalg.lstsq(np.vstack((w[:,:k],int(args['signed'])*np.eye(k))),np.vstack((w[:,k:],np.zeros((k,y.shape[1])))),rcond=None)[0]
 trend=np.c_[np.ones(len(t)),np.log(t)] if k==1 else np.ones((len(t),1))
 residual=(z[n:]-trend[n:]@np.linalg.pinv(trend[:n])@z[:n])@weights
 for group,ids in groups.items():
  primary=np.median(abs(pred['unchanged']+residual-target)[ids,1])
  assert round(primary*10000/48)==int(row['after'][group+'_primary'].split(',')[5])
  print(args['fresh'],args['aim_um'],group,primary/48,flush=True)
