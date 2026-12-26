from scipy.optimize import brentq
from scipy.signal import lfilter
import numpy as np
def drive(w):
 d=4.4-w*w+.3j*w
 return (1.4-w*w-.16/d)/(1j*w)
w=brentq(lambda w:drive(w).imag,1,1.3)
print('critical',w,.4+drive(w).real,'bypass',.4)
for fc in [1500,3000]:
 a=np.exp(-2*np.pi*fc/48000)
 h=lfilter([1-a],[1,-a],np.eye(1,512)[0])
 for f in [200,450,900]:
  angle=np.angle(h@np.exp(-2j*np.pi*f*np.arange(len(h))/48000))
  print(fc,f,angle,angle+2*np.pi*f*35e-6)
