import torch, json, math, numpy as np
from jaxdiffmodal.excitations import create_raised_cosine
from flamo.auxiliary.scattering import ScatteringMapping
torch.set_num_threads(1)
torch.manual_seed(13)
rows=[]
modes=[(1,1),(5,3),(8,6)]
for x,y in ((.117,.133),(.273,.087)):
 for d in (.045,.115):
  def project(delta):
   rc,X,Y,*_=create_raised_cosine(40,30,.01,(x+delta,y),1.,d)
   w=rc.T/rc.sum()
   return np.array([np.sum(w*np.sin(X*m*math.pi/.4)*np.sin(Y*n*math.pi/.3)) for m,n in modes])
  rows.append([x,y,d,project(0).tolist(),*(((project(h)-project(-h))/(2*h)).tolist() for h in (1.e-6,5.e-7))])
with open('modal_contacts.json','w') as f:json.dump(rows,f,indent=2,allow_nan=False)
rows=[]
for lengths in ((17,23),(31,43)):
 for theta in (0.,.61):
  c,s=math.cos(theta),math.sin(theta)
  rot=torch.tensor([[[1.,0.],[0.,1.]],[[c,-s],[s,c]]],dtype=torch.float64)
  def probe(g):
   r=ScatteringMapping(2,n_stages=1,gain_per_sample=g,dtype=torch.float64)
   r.shifts=torch.tensor([lengths],dtype=torch.float64)
   response=r(rot).numpy()
   assert response.shape==(max(lengths)+1,2,2)
   assert set(np.where(abs(response)>0)[0])==set(lengths)
   return response[list(lengths)].tolist()
  rows.append([lengths,theta,probe(1.),probe(10**(-3/24000))])
with open('delay_scattering.json','w') as f:json.dump(rows,f,indent=2,allow_nan=False)
