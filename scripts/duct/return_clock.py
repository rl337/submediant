from acceptance.returnflow import harmonic
from acceptance.captures import capture
import numpy as np
def growing(rate,phi):
 def field(t,x):
  u=t-x
  v=t+x
  return (np.exp(rate*(u-287)/48000)*np.cos(2*np.pi*1310*u/48000),
          .3*np.exp(rate*(v-287)/48000)*np.cos(2*np.pi*1310*v/48000+phi))
 t=np.arange(288)
 a,b=field(t,0)
 m=np.column_stack([sum(field(np.arange(289)-.5,x)) for x in (-.5/.975,.5/.975)])
 return m,a-b,harmonic(b,1310,0)
if __name__=='__main__':
 for r in [0,200,600,350,900]:
  for phi in [0.4,1.8,-1.2]:
   p,q,b=growing(r,phi)
   print(r,phi,abs(np.angle((harmonic(p.mean(axis=1),1310,-.5)-harmonic(q,1310,0))/b)))
