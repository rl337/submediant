from acceptance.holes import *
from acceptance.config import AcceptanceConfig
from pyiv import get_injector
tube=Cylinder(.43,.008)
solver=get_injector(AcceptanceConfig()).inject(BoreSolver)
for fraction in (.25,.5,.75):
 c,s=grid_controls(solver,tube,Cylinder(.015,.004),fraction,np.linspace(.215,.225,17),np.arange(80,1200.25,.5))
 print('grid',fraction,abs(np.diff(c,axis=0)).max(),abs(np.diff(s,axis=0)).max())
 print(c.tolist(),s.tolist())
samples=observed('ports')
hz=np.arange(40.25,2451)
for r in (samples[:,:7]+1j*samples[:,7:]).T[3:]:
 print('host',hz[extrema(r)],metrics(hz,r,r))
for row in observed('climates'):
 a,b,c,d,e=row[7:].reshape(5,-1)
 f=np.linspace(140,260,len(a))
 print('climate',row[:2],width_phase(f,b+1j*c),width_phase(f,d+1j*e))
