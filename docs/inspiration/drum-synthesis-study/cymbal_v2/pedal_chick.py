"""Source-free procedural foot-close hi-hat chick, isolated from choke logic.

At runtime only NumPy/SciPy and the scalar coefficients are required.
"""
from __future__ import annotations
import numpy as np
from scipy import signal

RATE = 24000
LENGTH = .4
# Low body, rustle, and upper stick/contact tick are independently adjustable.
INITIAL = [.65,.12,.10,.007,.034,.021,.006,1.0,.024]
PARAMS = [0.4702089, 0.109897, 0.3949242, 0.0099082, 0.0615865, 0.0076614, 0.0220802, 1.1877233, 0.0499714]

def layers(seed):
    n=round(RATE*LENGTH)
    t=np.arange(n)/RATE
    rng=np.random.default_rng(seed)
    banks=[]
    for lo,hi in [(130,680),(640,2950),(3300,11200),(800,3650),(110,450)]:
        x=signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=RATE,output='sos'),
                         rng.uniform(-1,1,n))
        banks.append(x/max(np.std(x),1.e-12))
    return t,np.array(banks)

def _render(q,t,b):
    low,mid,high,attack,wash,tail_delay,knock,tilt,contact_width=q
    # Foot motion starts soft, then plates contact with one low rustle plus
    # a diffuse high tick. Fast damping makes this a separate "chick", not
    # a stick strike or a resonant wash. No stable low sinusoidal modes.
    env=(1-np.exp(-t/attack))**1.6
    close=np.maximum(0,t-tail_delay)
    pre=env*np.exp(-t/wash)
    contact=(1-np.exp(-close/knock))*np.exp(-close/contact_width)
    return .045*(b[0]*low*pre+b[1]*mid*pre+b[2]*high*contact+b[3]*mid*tilt*contact+b[4]*low*.7*(1-np.exp(-close/.003))*np.exp(-close/(wash*.65)))

def synthesize(seed=338,velocity=.8,params=None):
    """24 kHz, unnormalized mono. Place at a separately authored pedal event."""
    if not 0<=velocity<=1: raise ValueError("velocity must be within [0, 1]")
    return _render(PARAMS if params is None else params,*layers(seed))*(velocity/.8)**1.15
