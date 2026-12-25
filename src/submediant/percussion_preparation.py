"""Bounded, reference-faithful procedural excitation preparation.

Only one natural hit is prepared at a time, then its contributions live on disk.
This is not sampled playback: no recorded waveform or research directory is read.
"""
from dataclasses import dataclass
from pathlib import Path
import tempfile
import numpy as np
from scipy import signal
from .component_model import RATE,integer,require,number
from .percussion_profiles import *


@dataclass(frozen=True)
class PreparationOptions:
    max_frames: int=120000
    scratch_bytes: int=32*1024*1024
    mode_block_frames: int=2048
    directory: Path|None=None
    def __post_init__(self):
        integer(self.max_frames,1,120000,'prepared excitation size')
        integer(self.scratch_bytes,1024,64*1024*1024,'preparation scratch limit')
        integer(self.mode_block_frames,1,8192,'mode calculation block')
        require(self.directory is None or isinstance(self.directory,Path),'Invalid preparation directory')


@dataclass
class ExcitationParts:
    contact: np.ndarray
    resonance: np.ndarray
    wash: np.ndarray
    wires: np.ndarray
    @classmethod
    def zeros(cls,n): return cls(*(np.zeros(n) for _ in range(4)))
    def total(self): return self.contact+self.resonance+self.wash+self.wires
    def scale(self,value):
        for name in ('contact','resonance','wash','wires'): getattr(self,name)[:] *= value


def filtered(raw,lo,hi,order=2):
    return signal.sosfilt(signal.butter(order,[lo,hi],btype='bandpass',fs=RATE,output='sos'),raw)


def probe(profile,seed,velocity,brightness,chunk):
    n=profile.frames;t=np.arange(n)/RATE;rng=np.random.default_rng(seed);parts=ExcitationParts.zeros(n)
    fast_rt,slow_rt,fast_rise,slow_rise,slow_gain,tick,knock,ring=profile.coefficients[:8]
    amplitudes=10**(np.array(profile.coefficients[8:15])/20)
    tilt=profile.coefficients[15]
    bands=((120,450),(350,930),(750,1700),(1400,3100),(2500,5100),(4300,8100),(7000,11300))
    fast=(1-np.exp(-t/fast_rise))*np.exp(-np.log(1000)*t/fast_rt)
    for i,(lo,hi) in enumerate(bands):
        noise=filtered(rng.uniform(-1,1,n),lo,hi);noise/=np.std(noise)
        slow=(1-np.exp(-t/slow_rise))*np.exp(-np.log(1000)*t/(slow_rt*2**((-1+i/3)*tilt)))
        parts.wash+=noise*(fast+slow_gain*slow)*amplitudes[i]*10**(brightness*(-1+i/3)/20)
    high=signal.sosfilt(signal.butter(2,4200,btype='high',fs=RATE,output='sos'),rng.uniform(-1,1,n))
    low=filtered(rng.uniform(-1,1,n),240,1200)
    parts.contact=high*tick*np.exp(-t/.004)+low*knock*(1-np.exp(-t/.002))*np.exp(-t/.026)
    for i,ratio in enumerate((.66,1,1.31,1.53,1.87,2.13,2.42,2.73,3.05,3.44,3.81,4.21,4.67,5.14,5.63,6.17,6.8,7.51)):
        phase=rng.uniform(0,2*np.pi)
        parts.resonance+=np.sin(2*np.pi*profile.fundamental*ratio*t+phase)*np.exp(-t*ratio*1.2)/(i+3)**.9
    parts.resonance*=ring*(1-np.exp(-t/.0007))*np.exp(-np.log(1000)*t/(slow_rt*.7))
    parts.scale(.04*(velocity/.8));return parts


def dense_plate(profile,seed,velocity,brightness,chunk):
    n=profile.frames;t=np.arange(n)/RATE;rng=np.random.default_rng(seed);parts=ExcitationParts.zeros(n)
    edges=(300,750,1500,3000,6000,10500);windows=np.array((0,8,20,50,90,150,240,360,520,720,960,1250,1580));centers=(windows[:-1]+windows[1:])/2000
    u=np.clip((velocity-.56)/.32,-1,1)
    targets=np.asarray(profile.base)+u*np.asarray(profile.attack)[:,None]+u*np.asarray(profile.decay)
    fgrid=np.fft.rfftfreq(n,1/RATE)
    for i,(lo,hi,count) in enumerate(zip(edges[:-1],edges[1:],(16,27,44,66,92))):
        frequencies=lo*(hi/lo)**((np.arange(count)+rng.uniform(.12,.88,count))/count)
        phases=rng.uniform(0,2*np.pi,count);amplitudes=rng.uniform(.72,1.24,count)/np.sqrt(count/2)
        depths=rng.uniform(.1,.7,count);rates=rng.uniform(1.6,9.4,count)
        modal=np.zeros(n)
        # Never construct a modes-by-full-hit phase matrix.
        for start in range(0,n,chunk):
            tp=t[start:start+chunk];out=np.zeros(len(tp))
            for hz,phase,amp,depth,rate in zip(frequencies,phases,amplitudes,depths,rates):
                out+=amp*np.sin(2*np.pi*hz*tp+phase+depth*np.sin(2*np.pi*rate*tp+phase/2))
            modal[start:start+len(tp)]=out
        white=np.fft.rfft(rng.normal(size=n));white*=((fgrid>=lo)&(fgrid<hi))
        noise=np.fft.irfft(white,n=n);noise/=np.sqrt(np.mean(noise*noise)+1e-20)
        db=np.interp(t,centers,targets[i]);db-=np.maximum(0,t-centers[-1])*np.clip(-(targets[i,-1]-targets[i,-3])/(centers[-1]-centers[-3]),13,52)
        envelope=10**((db+brightness*(-1+i/2))/20)
        parts.resonance+=profile.mode_share[i]**.5*modal*envelope
        parts.wash+=(1-profile.mode_share[i])**.5*noise*envelope
    impact=1-np.exp(-t/.00065);parts.scale(impact)
    attack=parts.total()[:1200];normalization=np.sqrt(np.mean(attack**2)+1e-20)
    gain=.055*min(velocity/.24,1)*10**(((velocity-.56)/.32)*profile.attack_gain/20)
    parts.scale(gain/normalization*np.clip((n/RATE-t)/.042,0,1));return parts


def membrane(profile,seed,velocity,pitch,chunk):
    n=profile.frames;rng=np.random.default_rng(seed);t=np.arange(n)/RATE
    edges=(55,130,300,700,1600,3600,8000);windows=np.array((0,12,35,90,180,340,600))
    frequencies=np.array((1,1.49,1.95,2.30,2.65,3.16,3.58,4.13,4.71,5.35,6.07,6.87,7.75))*profile.fundamental*2**(pitch/12)
    modes=[];noises=[]
    for lo,hi in zip(edges[:-1],edges[1:]):
        chosen=frequencies[(frequencies>=lo)&(frequencies<hi)]
        noise=signal.sosfilt(signal.butter(3,[lo,hi],btype='bandpass',output='sos',fs=RATE),rng.standard_normal(n));noise/=np.std(noise)
        modal=np.zeros(n)
        if len(chosen):
            phases=rng.uniform(-np.pi,np.pi,len(chosen))
            for hz,phase in zip(chosen,phases): modal+=np.sin(2*np.pi*hz*t+phase)
            modal/=np.std(modal);modal*=.96;noise*=.12 if hi<=700 else .6
        modes.append(modal);noises.append(noise)
    modes=np.array(modes);noises=np.array(noises);carrier=modes+noises
    p=10**((np.asarray(profile.intercept)+np.asarray(profile.slope)*(velocity-.5))/10);p/=p.sum()
    energy=10**((profile.gain[0]+profile.gain[1]*(velocity-.5))/10)
    amplitudes=np.sqrt(p/(np.diff(windows)*24));centers=np.r_[0,(windows[:-1]+windows[1:])/2,600]*24;indices=np.arange(n)
    for _ in range(5):
        envelopes=np.array([np.interp(indices,centers,np.r_[0,row,row[-1]*.12]) for row in amplitudes])
        temporary=envelopes*carrier
        got=np.array([np.sum(temporary[:,a*24:b*24]**2,axis=1) for a,b in zip(windows[:-1],windows[1:])]).T
        amplitudes*=np.clip(np.sqrt(p/np.maximum(got,1e-20)),.3,3)
    envelopes=np.array([np.interp(indices,centers,np.r_[0,row,row[-1]*.12]) for row in amplitudes])
    total=(envelopes*carrier).sum(0);calibration=np.sqrt(energy/np.dot(total,total))
    parts=ExcitationParts.zeros(n);parts.resonance=(envelopes*modes).sum(0)*calibration;parts.wash=(envelopes*noises).sum(0)*calibration
    return parts


def kick(profile,seed,velocity,pitch,chunk):
    n=profile.frames;t=np.arange(n)/RATE;rng=np.random.default_rng(seed);p=profile.parameters;parts=ExcitationParts.zeros(n)
    bend=(.023,.15,.055,.03,.045,.06);settle=(.009,.013,.011,.019,.007,.005)
    random=np.array([(rng.uniform(-.007,.007),rng.uniform(0,np.pi*.22)) for _ in range(6)])
    hz=np.array((p[0],p[1],219,66,296,387))*2**(pitch/12)
    for f,gain,decay,b,s,(delta,phase) in zip(hz,(p[2],p[3],p[4],p[6],.20,.14),(.037,.038,.029,.032,.020,.011),bend,settle,random):
        parts.resonance+=gain*np.sin(2*np.pi*f*(1+delta)*(t+b*s*(1-np.exp(-t/s)))+phase)*np.exp(-t/(decay*p[5]))
    parts.resonance*=1-np.exp(-t/.0014)
    noise=filtered(rng.standard_normal(n),280,2700);noise/=max(float(np.std(noise)),1e-10)
    parts.contact=p[7]*noise*(1-np.exp(-t/.00025))*np.exp(-t/.003)
    parts.scale(.18*(velocity/.8)**1.04*np.clip((.29-t)/.04,0,1));return parts


def snare(profile,seed,velocity,pitch,ghost,chunk):
    n=profile.frames;t=np.arange(n)/RATE;rng=np.random.default_rng(seed);parts=ExcitationParts.zeros(n)
    fundamental,lower,stack,low,middle,high,stretch=profile.ghost if ghost else profile.accent
    shape=np.clip((velocity-.2)/.7,0,1);depth=.002+(0 if ghost else .007)*shape
    f0=(180 if ghost else 191)*rng.uniform(.93,1.07)*2**(pitch/12)
    phase=2*np.pi*f0*(t+depth*.013*(1-np.exp(-t/.013)))
    gains=(.78,.11,.19,.30,.55,.30,.17) if ghost else (.50,.11,.24,.38,.63,.54,.28)
    decays=(.035,.017,.022,.021,.027,.018,.014) if ghost else (.031,.019,.023,.029,.035,.025,.018)
    for ratio,gain,decay in zip((1,1.63,2.39,3.44,4.18,5.11,6.35),gains,decays):
        gain*=fundamental if ratio==1 else lower if ratio<3.5 else stack
        parts.resonance+=gain*np.sin(ratio*phase+rng.uniform(0,.18 if ratio==1 else np.pi))*np.exp(-t/(decay*stretch))
    parts.resonance*=.085*(1-np.exp(-t/.0007))*1.10
    for lo,hi,gain,spread in ((580,1250,.060 if ghost else .083,.027 if ghost else .035),(1150,2750,.027 if ghost else .073,.020 if ghost else .031),(2450,5300,.016 if ghost else .047,.014 if ghost else .022),(5100,9700,.006 if ghost else .019,.009 if ghost else .012)):
        noise=filtered(rng.standard_normal(n),lo,hi);noise/=np.sqrt(np.mean(noise**2))
        age=np.maximum(0,t-rng.uniform(.0005,.002))
        fuel=(1-np.exp(-age/.0015))*np.exp(-age/(spread*stretch))*(1+.19*np.sin(2*np.pi*57*t+rng.uniform(0,2*np.pi)))
        if lo in (1150,2450):
            floor=(.82 if ghost else .62) if lo==1150 else (.94 if ghost else .83)
            fuel*=floor+(1-floor)*np.exp(-age/(.006 if lo==1150 else .007))
        gain*=low if lo<1000 else middle if lo<2400 else high
        parts.wires+=gain*noise*fuel
    parts.wires=signal.sosfilt(signal.butter(2,2800 if ghost else 3200,btype='low',fs=RATE,output='sos'),parts.wires)
    tick=filtered(rng.standard_normal(n),1450,6800)
    parts.contact=(.015 if ghost else .049)*tick*(1-np.exp(-t/.0002))*np.exp(-t/(.002 if ghost else .003))*.78
    parts.scale((velocity/.9)**(1.18 if ghost else .95)*np.clip((.26-t)/.016,0,1));return parts


class AcousticPreparation:
    implementation_id='dot-acoustic-preparation-v1'
    """Injected compiler for coherent acoustic algorithm/profile pairs."""
    render_dense_plate = staticmethod(dense_plate)
    def __init__(self,options: PreparationOptions): self.options=options
    def validate(self,profile):
        require(isinstance(profile,AcousticProfile),'Expected acoustic profile')
        if isinstance(profile,HatPairProfile):
            self.validate(profile.closed);self.validate(profile.opened);return
        # Membrane calibration retains six carriers, envelopes and overlapping
        # energy-estimation temporaries. Plate/probe algorithms retain fewer.
        arrays=64 if isinstance(profile,MembraneBandProfile) else 32
        require(profile.frames<=self.options.max_frames and arrays*profile.frames*8<=self.options.scratch_bytes,'Acoustic preparation workspace limit exceeded')
    def render(self,profile,seed,velocity,*,pitch=0,brightness=0,ghost=False):
        self.validate(profile)
        number(velocity,0,1,'strike strength')
        if velocity==0: return ExcitationParts.zeros(profile.frames)
        chunk=self.options.mode_block_frames
        if isinstance(profile,BandProbeProfile): return probe(profile,seed,velocity,brightness,chunk)
        if isinstance(profile,DensePlateProfile): return self.render_dense_plate(profile,seed,velocity,brightness,chunk)
        if isinstance(profile,MembraneBandProfile): return membrane(profile,seed,velocity,pitch,chunk)
        if isinstance(profile,KickProfile): return kick(profile,seed,velocity,pitch,chunk)
        if isinstance(profile,SnareProfile): return snare(profile,seed,velocity,pitch,ghost,chunk)
        raise ValueError('Unsupported acoustic profile/algorithm pair')
