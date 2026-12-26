import json
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.special import roots_legendre

def transfer(width,memory,tol):
 n=np.arange(1,33)
 frequencies=(220*np.pi*n)**2
 nodes,w=roots_legendre(32)
 shape=np.sin(np.pi*n[:,None]*(.13+width*nodes/2)) @ (w*.5)
 def impact(speed):
  def derivative(t,s):
   u=s[0]-s[4:36]@shape
   v=s[1]-s[36:]@shape
   x=max(0,u)**2.3
   f=max(0.,2e9*(x+memory*(x-s[2])))
   return np.r_[s[1],-f/.008,(x-s[2])/.00025,f*v,s[36:],f/.004*shape-frequencies*s[4:36]]
  def lift(t,s): return s[0]-s[4:36]@shape
  lift.terminal=True
  lift.direction=-1
  start=np.zeros(68)
  start[1]=speed
  r=solve_ivp(derivative,[0,.008],start,events=lift,method='DOP853',rtol=tol,atol=tol*1e-9,max_step=1/40000)
  assert r.status==1
  s=r.y[:,-1]
  energies=.002*(s[36:]**2+frequencies*s[4:36]**2)
  return dict(speed=speed,velocity=s[1],loop=s[3],work=energies.sum(),
              upper=energies[16:].sum()/energies.sum(),release=r.t[-1])
 speed=brentq(lambda v:impact(v)['work']-.005,.1,5.,xtol=1e-10)
 return impact(speed)
rows=[dict(width=w,memory=m,results=[transfer(w,m,tol) for tol in (1e-8,1e-10)]) for w,m in [(0.,0.),(.04,0.),(.04,.5)]]
print(json.dumps(rows,indent=2,allow_nan=False))
