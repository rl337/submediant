import json
from acceptance.pressure import *
from acceptance.config import AcceptanceConfig
from pyiv import get_injector
from submediant.reference_outlet import ModalSeparation
from submediant.wind_feedback import WaveSeparator
from submediant.wind_excitation import WindMode
inj=get_injector(AcceptanceConfig())
old=inj.inject(WaveSeparator)
def controls():
 for spacing in (10,24):
  f,y,h,p,r=doublet(spacing)
  fit=inj.inject(ModalSeparation).fit(f[~h],y[~h],p)
  yield ['known',spacing,max(abs(m.residue-a) for m,a in zip(fit,r)), f[h][np.argmin(abs(y[h]))]]
 for extension in [0.,.015]:
  st=tube(extension)
  yield ['tube',extension,st.real.tolist(),st.imag.tolist()]
 for cup in (0,10):
  for theta in (0,-pi/6):
   yield ['hopf',cup,theta,*hopf(cup,theta)]
 threshold=hopf(0,0)[0]
 for delta in (-100,100,200):
  p=threshold+delta
  trace=inj.inject(WindMode).traces([p/3000],1e-5,24000,3840,200,40,100,lip_hz=160,damping=.12)
  yield ['growth',p,growth(p),trace[-1,0]]
 for w in [5,20,4,8,12]:
  for a,b in [(1,0),(1,.75),(1,-1),(0,1)]:
   yield ['pulse',w,a,b,*score_pulse(old,w,a,b)]
print(json.dumps(list(controls()),allow_nan=False))
