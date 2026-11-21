"""Damped membrane thud with evolving strike/skin modes, no samples."""
from __future__ import annotations
import numpy as np
from scipy import signal
RATE=24000
SEC=.29

def synthesize(seed=338,velocity=.8):
    if not 0<=velocity<=1: raise ValueError('velocity out of range')
    t=np.arange(round(SEC*RATE))/RATE
    rng=np.random.default_rng(seed)
    # Decreasing early pitch mimics an initially stretched head as the strike
    # transfers energy to the main two mid-bass bands.
    modes=[(119,.54,.037,.023,.009),(183,.74,.038,.15,.013),
           (219,.31,.029,.055,.011),(66,.135,.032,.03,.019),
           (296,.20,.020,.045,.007),(387,.14,.011,.06,.005)]
    x=np.zeros_like(t)
    for freq,amp,decay,bend,settle in modes:
        f=freq*(1+rng.uniform(-.007,.007))
        inst_phase=2*np.pi*f*(t+bend*settle*(1-np.exp(-t/settle)))
        x += amp*np.sin(inst_phase+rng.uniform(0,np.pi*.22))*(1-np.exp(-t/.0014))*np.exp(-t/decay)
    # Short beater contact broadens the front without copying any waveform.
    noise=signal.sosfilt(signal.butter(2,[280,2700],btype='bandpass',fs=RATE,output='sos'),rng.standard_normal(len(t)))
    noise/=max(float(np.std(noise)),1.e-10)
    x+=.052*noise*(1-np.exp(-t/.00025))*np.exp(-t/.003)
    x*=np.clip((.29-t)/.04,0,1)
    return .18*(velocity/.8)**1.04*x
