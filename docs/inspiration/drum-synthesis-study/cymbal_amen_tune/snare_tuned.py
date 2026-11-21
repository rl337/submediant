"""Amen-informed short wired snare, reduced 1–3 kHz wire body; no acoustic waveform at runtime."""
from __future__ import annotations
import numpy as np
from scipy import signal

RATE=24000
DURATION=.26

def synthesize(seed=338,velocity=.9,ghost=False,preset="tape"):
    # Ghost notes have less rim, softer/shorter wire contact, and a more
    # center-dominant body. This is not volume-scaled accent playback.
    if preset not in {"tape","bright"}:
        raise ValueError("preset must be tape or bright")
    t=np.arange(round(RATE*DURATION))/RATE
    rng=np.random.default_rng(seed)
    n=len(t)
    shape=np.clip((velocity-.2)/.7,0,1)
    depth=.002+(0 if ghost else .007)*shape
    g=rng.uniform(.93,1.07)
    f0=(180 if ghost else 191)*g
    phase=2*np.pi*f0*(t+depth*.013*(1-np.exp(-t/.013)))
    head=np.zeros(n)
    for ratio,gain,decay in zip((1.,1.63,2.39,3.44,4.18,5.11,6.35),
        ((.78,.11,.19,.30,.55,.30,.17) if ghost else (.50,.11,.24,.38,.63,.54,.28)),
        ((.035,.017,.022,.021,.027,.018,.014) if ghost else (.031,.019,.023,.029,.035,.025,.018))):
        head+=gain*np.sin(ratio*phase+rng.uniform(0,.18 if ratio==1 else np.pi))*np.exp(-t/decay)
    head*=.085*(1-np.exp(-t/.0007))
    w=np.zeros(n)
    for lo,hi,gain,spread in (
        (580,1250, .060 if ghost else .083, .027 if ghost else .035),
        (1150,2750,.027 if ghost else .073, .020 if ghost else .031),
        (2450,5300,.016 if ghost else .047, .014 if ghost else .022),
        (5100,9700,.006 if ghost else .019, .009 if ghost else .012)):
        noise=rng.standard_normal(n)
        noise=signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=RATE,output='sos'),noise)
        noise/=np.sqrt(np.mean(noise**2))
        delay=rng.uniform(.0005,.0020)
        a=np.maximum(0,t-delay)
        # Fast noisy contact followed by irregular spring reactions, not
        # constant white noise modulated by total previously active heads.
        fuel=(1-np.exp(-a/.0015))*np.exp(-a/spread)*(1+.19*np.sin(2*np.pi*57*t+rng.uniform(0,2*np.pi)))
        if lo==1150:
            # Keep the first contact snap; damp the body of the glare band.
            floor=.82 if ghost else .62
            fuel*=floor+(1-floor)*np.exp(-a/.006)
        if lo==2450:
            floor=.94 if ghost else .83
            fuel*=floor+(1-floor)*np.exp(-a/.007)
        w+=gain*noise*fuel
    r=signal.sosfilt(signal.butter(2,[1450,6800],btype='bandpass',fs=RATE,output='sos'),rng.standard_normal(n))
    tick=(.015 if ghost else .049)*r*(1-np.exp(-t/.0002))*np.exp(-t/(.002 if ghost else .003))
    if preset=="tape":
        w=signal.sosfilt(signal.butter(2,2800 if ghost else 3200,btype="low",fs=RATE,output="sos"),w)
        tick*=.78
        head*=1.10
    full=(head+w+tick)*((velocity/.9)**1.18 if ghost else (velocity/.9)**.95)
    full*=np.clip((DURATION-t)/.016,0,1)
    return full
