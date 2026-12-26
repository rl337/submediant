import json
import sys
from scipy.signal import lfilter
import numpy as np

levels = np.array(json.load(open(sys.argv[1]))['levels'])
for k,(gap,offset) in enumerate([(1,.2),(1.4,.4)]):
    a = np.array([.6,.25,1])[:,None]
    phi = 1/(1+((a*np.cos(np.arange(1024)*2*np.pi/1024)+offset)/gap)**2)
    untrimmed = 20*np.log10(abs(np.fft.rfft(phi)[:,1])/512)
    diff = levels[k,3:,0]-untrimmed
    print('linear strike residual',diff-diff[0])
    print('linear pickup missing harmonic dB vs -120',levels[k,2,1:]+120)
for sr in [24000,44100]:
    for f in [0,.25,.5,.75]:
        w=2*np.pi/(10+f)
        x=np.exp(1j*w*np.arange(sr//100))
        a=(1-f)*x[1:]+f*x[:-1]
        b=lfilter([.45],[1,-.55],a)
        q=np.mean((a/x[1:])[-100:])
        p=np.mean((b/a)[-100:])
        print(sr,f, -np.angle(q)/w-f,-np.angle(p)/w,20*np.log10(abs(q)),20*np.log10(abs(p)),1200*np.log2((10-np.angle(q*p)/w)/(10+f)))
