import numpy as np
from itertools import product
for width,(a,b) in product([5,20],[(1,0),(1,.75),(1,-1),(0,1)]):
 t=np.arange(288)
 def reference(t,x):
  return np.array([a*np.exp(-.5*((t-x-70)/width)**2),b*np.exp(-.5*((t+x-110)/width)**2)])
 targets=reference(t,0)
 pressure=[reference(t+dt,dx).sum(0) for dt,dx in product([-.5,.5],[-.5/.975,.5/.975])]
 print(width,a,b,abs(targets).max(1), np.argmax(abs(targets),axis=1),np.max(abs(pressure[0]-targets.sum(0))))
