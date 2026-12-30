import sys
import json
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.special import roots_legendre

def transfer(hz,count,width,memory,tol):
 k=4+count; n=np.arange(1,count+1)
 frequencies=((2*hz)*np.pi*n)**2
 nodes,w=roots_legendre(128)
 shape=np.sin(np.pi*n[:,None]*(.13+width*nodes/2)) @ (w*.5)
 def impact(speed):
  def derivative(t,s):
   u=s[0]-s[4:k]@shape
   v=s[1]-s[k:]@shape
   x=max(0,u)**2.3
   f=max(0.,2e9*(x+memory*(x-s[2])))
   return np.r_[s[1],-f/.008,(x-s[2])/.00025,f*v,s[k:],f/.004*shape-frequencies*s[4:k]]
  def lift(t,s): return s[0]-s[4:k]@shape
  lift.terminal=True
  lift.direction=-1
  start=np.zeros(4+2*count)
  start[1]=speed
  r=solve_ivp(derivative,[0,.008],start,events=lift,method='DOP853',rtol=tol,atol=tol*1e-9,max_step=1/80000)
  assert r.status==1
  s=r.y[:,-1]
  energies=.002*(s[k:]**2+frequencies*s[4:k]**2)
  return dict(speed=speed,velocity=s[1],loop=s[3],work=energies.sum(),
              upper=energies[16:32].sum()/energies.sum(),release=r.t[-1])
 speed=brentq(lambda v:impact(v)['work']-.005,.1,5.,xtol=1e-10)
 return impact(speed)

def controls():
 for hz,count in [(h,n) for h in (int(sys.argv[1]),) for n in (256,384,512)]:
  for width,memory in [(0.,0.),(.04,0.),(.04,.5)]:
   print(json.dumps([hz,count,width,memory,transfer(hz,count,width,memory,1e-10)]),flush=True)

if __name__=='__main__':
 controls()
