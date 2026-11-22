"""Offline yarn-mallet scale gate; no recording access from runtime models."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks
from .component_model import RATE,integer,number,require
from .reference_audio import read_reference_audio
from .mallet_transfer_study import estimate_reference_f0


@dataclass(frozen=True)
class MarimbaHit:
    pitch: int
    samples: np.ndarray
    measured_f0: float
    onset: int
    def __post_init__(self):
        integer(self.pitch,48,71,'marimba study pitch')
        require(isinstance(self.samples,np.ndarray) and self.samples.shape==(48000,) and
                np.isfinite(self.samples).all() and 0<np.max(np.abs(self.samples))<1,'Invalid marimba hit')
        number(self.measured_f0,100,600,'marimba study fundamental')
        integer(self.onset,0,2880000,'reference onset')
        object.__setattr__(self,'samples',np.frombuffer(self.samples.astype('<f8').tobytes(),dtype='<f8'))


def read_marimba_scale(path,first_pitch):
    require(first_pitch in (48,60),'Study supports C3 and C4 octaves only')
    samples,conversion=read_reference_audio(path)
    usable=len(samples)//240*240
    rms=np.sqrt(np.mean(samples[:usable].reshape(-1,240)**2,axis=1))
    require(len(rms)>0 and max(rms)>0,'Silent scale')
    peaks,_=find_peaks(rms,height=max(rms)*.1,prominence=max(rms)*.08,distance=50)
    require(len(peaks)==12,f'{Path(path).name}: found {len(peaks)} attacks, expected 12')
    hits=[];quality=[]
    for pitch,peak in zip(range(first_pitch,first_pitch+12),peaks):
        first=max(0,int(peak-10)*240);last=int(peak+1)*240
        energy=np.sqrt(np.mean(samples[first:last].reshape(-1,24)**2,axis=1))
        starts=np.flatnonzero(np.convolve((energy>max(energy)*.03).astype(int),np.ones(3,dtype=int),'valid')==3)
        require(len(starts)>0,'No stable onset')
        onset=first+int(starts[0])*24;hit=samples[onset:onset+48000]
        require(len(hit)==48000,'Incomplete two-second reference window')
        f0=estimate_reference_f0(hit[:12000]);cents=float(1200*np.log2(f0/(440*2**((pitch-69)/12))))
        require(abs(cents)<=50,f'{pitch}: independent pitch gate failed ({cents:.2f} cents)')
        hits.append(MarimbaHit(pitch,hit,f0,onset))
        quality.append(dict(pitch=pitch,onset_frame=onset,f0_hz=f0,cents=cents,
                            rms=float(np.sqrt(np.mean(hit**2))),peak=float(np.max(np.abs(hit)))))
    require(all(a.onset+48000<=b.onset for a,b in zip(hits,hits[1:])),'Reference windows overlap the next attack')
    return tuple(hits),dict(file=Path(path).name,sha256=sha256(Path(path).read_bytes()).hexdigest(),
                           conversion=conversion,quality=quality)
