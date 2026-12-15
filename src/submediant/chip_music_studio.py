"""Provisional note-driven chip studio, separate from imported Wiggle playback.

Finite bandlimited voices, explicit bindings, and cyclic finite tails. This is
an authored electronic palette, not emulation of a specific console sound chip.
"""
from dataclasses import dataclass
from enum import Enum
import math
from types import MappingProxyType

import numpy as np
from pyiv import Config

from .component_model import RATE,MAX_FRAMES,require,identifier,integer,number
from .performance_model import Note,BendPoint


class ChipKind(str,Enum):
    PULSE='pulse'
    TRIANGLE='triangle'
    PAD='pad'
    MALLET='mallet'
    KICK='kick'
    SNARE='snare'
    HAT='hat'


@dataclass(frozen=True)
class ChipPatch:
    id: str
    kind: ChipKind
    gain: float
    pan: float=0
    attack: float=.012
    release: float=.08
    decay: float=0
    cutoff: float=2800
    duty: float=.25
    vibrato_cents: float=0
    vibrato_delay: float=.12

    def __post_init__(self):
        identifier(self.id);require(isinstance(self.kind,ChipKind),'Unknown chip voice')
        for value,lo,hi,label in ((self.gain,0,.5,'voice gain'),(self.pan,-1,1,'pan'),
                                  (self.attack,.001,1,'attack'),(self.release,.005,2,'release'),
                                  (self.decay,0,4,'decay'),(self.cutoff,100,7000,'cutoff'),
                                  (self.duty,.125,.5,'pulse duty'),(self.vibrato_cents,0,20,'vibrato'),
                                  (self.vibrato_delay,0,1,'vibrato delay')):number(value,lo,hi,label)


@dataclass(frozen=True)
class ChipPart:
    id: str
    layer: str
    notes: tuple[Note,...]

    def __post_init__(self):
        identifier(self.id);identifier(self.layer)
        notes=tuple(self.notes);require(len(notes)<=4096 and all(isinstance(n,Note) for n in notes),'Invalid chip notes')
        require(len({n.voice for n in notes})<=16,'Too many chip voice lanes')
        require(len({n.id for n in notes})==len(notes),'Duplicate note ID')
        prior={}
        for n in sorted(notes,key=lambda n:(n.start_frame,n.voice,n.id)):
            require(n.slide_from is None and not n.finger_lift,'Chip studio does not support string slides or finger lift')
            require(24<=n.pitch<=96,'Chip pitch outside bounded voice range')
            require(prior.get(n.voice,0)<=n.start_frame,'Same-voice chip notes overlap')
            prior[n.voice]=n.end_frame
        object.__setattr__(self,'notes',notes)


@dataclass(frozen=True)
class ChipScore:
    id: str
    title: str
    bpm: int
    bars: int
    parts: tuple[ChipPart,...]
    mode: str='A Dorian'
    drone_midi: int=45

    def __post_init__(self):
        identifier(self.id);require(isinstance(self.title,str) and self.title,'Missing title')
        integer(self.bpm,40,180,'tempo');integer(self.bars,4,64,'bars')
        require(self.frames<=MAX_FRAMES,'Chip loop exceeds four-minute budget')
        parts=tuple(self.parts);require(0<len(parts)<=12 and all(isinstance(p,ChipPart) for p in parts),'Invalid chip parts')
        require(len({p.id for p in parts})==len(parts),'Duplicate parts')
        require(sum(len(p.notes) for p in parts)<=8192,'Chip score note budget exceeded')
        require(all(n.end_frame<=self.frames for p in parts for n in p.notes),'Chip note outside loop')
        object.__setattr__(self,'parts',parts)

    def frame(self,beat):
        # Absolute rational beat placement: never repeatedly add rounded beats.
        from fractions import Fraction
        return round(Fraction(str(beat))*60*RATE/self.bpm)

    @property
    def frames(self):return self.frame(self.bars*4)

    def to_dict(self):
        return dict(format='submediant.chip-score',version=1,id=self.id,title=self.title,bpm=self.bpm,bars=self.bars,
                    mode=self.mode,droneMidi=self.drone_midi,
                    parts=[dict(id=p.id,layer=p.layer,notes=[dict(id=n.id,startFrame=n.start_frame,
                    durationFrames=n.duration_frames,pitch=n.pitch,velocity=n.velocity,voice=n.voice,
                    bends=[dict(offsetFrames=b.offset_frames,semitones=b.semitones) for b in n.bends]) for n in p.notes]) for p in self.parts])

    @classmethod
    def from_dict(cls,data):
        require(data['format']=='submediant.chip-score' and data['version']==1,'Unsupported chip score')
        for part in data['parts']:
            for note in part['notes']:
                require(set(note)<={'id','startFrame','durationFrames','pitch','velocity','voice','bends'},
                        'Unsupported chip note fields')
        parts=tuple(ChipPart(p['id'],p['layer'],tuple(Note(n['id'],n['startFrame'],n['durationFrames'],n['pitch'],
                    n['velocity'],n['voice'],bends=tuple(BendPoint(b['offsetFrames'],b['semitones']) for b in n.get('bends',())),
                    finger_lift=False) for n in p['notes'])) for p in data['parts'])
        return cls(data['id'],data['title'],data['bpm'],data['bars'],parts,data['mode'],data['droneMidi'])


@dataclass(frozen=True)
class ChipStudioDefinition:
    patches: tuple[ChipPatch,...]
    bindings: tuple[tuple[str,str],...]

    def __post_init__(self):
        patches=tuple(self.patches);bindings=tuple(tuple(b) for b in self.bindings)
        require(all(isinstance(p,ChipPatch) for p in patches),'Invalid chip patches')
        require(len({p.id for p in patches})==len(patches),'Duplicate chip patch')
        require(all(len(b)==2 for b in bindings),'Invalid chip binding')
        require(len({b[0] for b in bindings})==len(bindings),'Duplicate chip binding')
        require(all(b[1] in {p.id for p in patches} for b in bindings),'Binding references unknown patch')
        object.__setattr__(self,'patches',patches);object.__setattr__(self,'bindings',bindings)


def fold_into(target,start,values):
    """Retain every finite source/release/delay sample, including wrapped tails."""
    cursor=0
    while cursor<len(values):
        at=(start+cursor)%len(target);count=min(len(values)-cursor,len(target)-at)
        target[at:at+count]+=values[cursor:cursor+count];cursor+=count


class ChipMusicRenderer:
    implementation_id='submediant.experimental-bandlimited-chip-studio-v1'

    def voice(self,note,patch):
        if patch.kind in (ChipKind.KICK,ChipKind.SNARE,ChipKind.HAT):
            require(not note.bends and patch.vibrato_cents==0,'Percussion does not accept pitched expression')
        gate=note.duration_frames;release=round(patch.release*RATE)
        length=gate+release;time=np.arange(length)/RATE
        bend=np.zeros(length)
        if note.bends:
            xs=[b.offset_frames for b in note.bends];ys=[b.semitones for b in note.bends]
            if xs[0]!=0:xs.insert(0,0);ys.insert(0,0)
            bend=np.interp(np.minimum(np.arange(length),gate-1),xs,ys)
        vibrato=patch.vibrato_cents/100*np.sin(2*np.pi*5.4*time)*np.clip((time-patch.vibrato_delay)/.12,0,1)
        hz=440*2**((note.pitch-69+bend+vibrato)/12)
        require(np.max(hz)<7000,'Chip fundamental exceeds guard band')
        phase=2*np.pi*np.cumsum(hz)/RATE
        env=np.ones(length);attack=min(gate,round(patch.attack*RATE))
        env[:attack]=np.sin(np.linspace(0,np.pi/2,attack))**2
        if patch.decay:env[:gate]*=np.exp(-time[:gate]/patch.decay)
        else:env[:gate]*=.72+.28*np.exp(-time[:gate]/.09)
        env[gate:]=env[gate-1]*np.cos(np.linspace(0,np.pi/2,release))**2
        kind=patch.kind
        if kind in (ChipKind.PULSE,ChipKind.TRIANGLE):
            signal=np.zeros(length);maximum=float(np.max(hz));partials=min(32,int(8000/maximum))
            for k in range(1,partials+1):
                taper=max(0,min(1,(8000-k*maximum)/1000))
                if kind is ChipKind.TRIANGLE:
                    coefficient=0 if k%2==0 else 8/np.pi**2*(-1)**((k-1)//2)/k**2
                else:coefficient=2*np.sin(np.pi*k*patch.duty)/(np.pi*k)
                coefficient*=taper/math.sqrt(1+(k*maximum/(patch.cutoff*(.85+.3*note.velocity)))**6)
                signal+=coefficient*np.sin(k*phase)
        elif kind is ChipKind.PAD:
            signal=sum(level*max(0,min(1,(8000-ratio*float(np.max(hz)))/1000))*np.sin(phase*ratio)
                       for ratio,level in ((1,1),(2,.17),(3,.045)))
        elif kind is ChipKind.MALLET:
            signal=np.sin(phase)+sum(level*max(0,min(1,(8000-ratio*float(np.max(hz)))/1000))*np.sin(phase*ratio)*np.exp(-time/decay)
                                     for ratio,level,decay in ((2.76,.22,.07),(5.4,.08,.025)))
        elif kind is ChipKind.KICK:
            sweep=58+105*np.exp(-time/.018);signal=np.sin(2*np.pi*np.cumsum(sweep)/RATE)
        else:
            from hashlib import sha256
            seed=int.from_bytes(sha256((patch.id+note.id).encode()).digest()[:8],'little')
            white=np.random.Generator(np.random.PCG64(seed)).normal(0,1,length)
            frequencies=np.fft.rfftfreq(length,1/RATE)
            # Finite event spectral shaping, not a stateful loop-boundary filter.
            spectrum=np.fft.rfft(white)
            shape=frequencies/np.sqrt(frequencies**2+(2500 if kind is ChipKind.HAT else 700)**2)
            shape/=np.sqrt(1+(frequencies/patch.cutoff)**6)
            signal=np.fft.irfft(spectrum*shape,n=length)
            if kind is ChipKind.SNARE:signal+=.25*np.sin(2*np.pi*185*time)
        return signal*env*note.velocity*patch.gain

    def render(self,score,studio):
        require(isinstance(score,ChipScore) and isinstance(studio,ChipStudioDefinition),'Expected typed chip definitions')
        bindings=dict(studio.bindings);patches={p.id:p for p in studio.patches}
        require(all(p.id in bindings for p in score.parts),'Unbound chip score part')
        stems={layer:np.zeros((score.frames,2)) for layer in sorted({p.layer for p in score.parts})}
        for part in score.parts:
            patch=patches[bindings[part.id]];angle=(patch.pan+1)*np.pi/4
            pan=np.array([np.cos(angle),np.sin(angle)])
            for note in part.notes:
                signal=self.voice(note,patch);stereo=signal[:,None]*pan
                fold_into(stems[part.layer],note.start_frame,stereo)
                if patch.kind in (ChipKind.PULSE,ChipKind.MALLET):
                    fold_into(stems[part.layer],note.start_frame+round(.1875*RATE),stereo[:,::-1]*.13)
                    fold_into(stems[part.layer],note.start_frame+round(.34375*RATE),stereo*.04)
        return stems


class ChipStudioConfig(Config):
    def get_renderer_class(self):return ChipMusicRenderer
    def configure(self):
        super().configure();self.register(ChipMusicRenderer,self.get_renderer_class(),singleton=True)
