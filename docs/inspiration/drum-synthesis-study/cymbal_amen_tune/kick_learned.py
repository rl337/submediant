"""Source-free kick with scalar modal calibration; no fitting data required for playback."""
from __future__ import annotations
import json
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy import signal

RATE=24000
SEC=.29
# Main mode frequencies, two modal gains, upper mode gain, common decay stretch,
# the 66 Hz mode's gain, and midrange contact noise.
APPROVED=(119,183,.54,.74,.31,1,.135,.052)
HAND_TUNED=(119,183,.61,.705,.31,1,.135,.052)
BOUNDS=((107,135),(170,198),(.40,.80),(.59,.84),(.24,.45),(.85,1.32),(.08,.19),(.028,.082))

@lru_cache(maxsize=128)
def preparation(seed,rate,frames):
    t=np.arange(frames)/rate
    rng=np.random.default_rng(seed)
    bend=np.array([.023,.15,.055,.03,.045,.06])
    settle=np.array([.009,.013,.011,.019,.007,.005])
    delta,phase=np.array([(rng.uniform(-.007,.007),rng.uniform(0,np.pi*.22)) for _ in range(6)]).T
    u=(t[None,:]+bend[:,None]*settle[:,None]*(1-np.exp(-t[None,:]/settle[:,None])))
    a=2*np.pi*(1+delta[:,None])*u
    n_need=round(SEC*rate)
    n=signal.sosfilt(signal.butter(2,[280,2700],btype='bandpass',fs=rate,output='sos'),rng.standard_normal(n_need))
    n/=max(float(np.std(n)),1.e-10)
    n=n[:frames]*(1-np.exp(-t/.00025))*np.exp(-t/.003)
    return t,a,phase,n

def render(p,seed,velocity,rate=RATE,frames=None):
    if not 0<=velocity<=1: raise ValueError('velocity out of range')
    frames=frames or round(SEC*rate)
    t,a,phase,n=preparation(seed,rate,frames)
    fr=np.array([p[0],p[1],219,66,296,387])
    gain=np.array([p[2],p[3],p[4],p[6],.20,.14])
    decay=np.array([.037,.038,.029,.032,.020,.011])*p[5]
    y=np.sum(gain[:,None]*np.sin(fr[:,None]*a+phase[:,None])*np.exp(-t[None,:]/decay[:,None]),axis=0)*(1-np.exp(-t/.0014))
    y+=p[7]*n
    y*=np.clip((.29-t)/.04,0,1)
    return .18*(velocity/.8)**1.04*y

@lru_cache
def fitted_parameters():
    return tuple(json.loads(Path(__file__).with_name('kick-learning.json').read_text())['candidate_parameters'].values())

def synthesize(seed=338,velocity=.8):
    return render(fitted_parameters(),seed,velocity)
