"""Authored pickup-domain contact observations; not a solved friction model."""
from dataclasses import dataclass,asdict
from hashlib import sha256
import math
import numpy as np
from .component_model import RATE,require,number,integer
from .instrument_description import fields,canonical_json


@dataclass(frozen=True)
class StringSurface:
    outer_surface: str
    diameter_mm: float
    roughness: float
    def __post_init__(self):
        require(self.outer_surface in ('roundwound','flatwound','plain-metal','plain-polymer'),'Unsupported outer string surface')
        number(self.diameter_mm,.1,4,'string diameter mm')
        number(self.roughness,0,1,'authored contact roughness')
    @classmethod
    def parse(cls,data):
        fields(data,tuple(cls.__dataclass_fields__),'string surface');return cls(**data)


@dataclass(frozen=True)
class StringHandlingProfile:
    strings: tuple[StringSurface,...]
    seed: int=337
    contact_level: float=.05
    movement_level: float=.32
    open_rattle_level: float=.12
    recent_gap_frames: int=18000
    policy: str='recent-fretted-change-at-onset-v1'
    qualification: str='Authored surface/gauge and pickup-domain contact priors, not measured friction, airborne sound, sympathetic coupling or fitted recording noise.'
    def __post_init__(self):
        require(isinstance(self.strings,(tuple,list)) and 1<=len(self.strings)<=12 and all(isinstance(s,StringSurface) for s in self.strings),'Expected explicit physical string surfaces')
        object.__setattr__(self,'strings',tuple(self.strings))
        integer(self.seed,0,2**32-1,'handling seed');integer(self.recent_gap_frames,0,RATE,'recent movement gap')
        for name in ('contact_level','movement_level','open_rattle_level'):number(getattr(self,name),0,.5,name)
        require(self.policy=='recent-fretted-change-at-onset-v1','Unsupported handling policy')
        require(isinstance(self.qualification,str) and 0<len(self.qualification)<=2000,'Missing handling qualification')
    @classmethod
    def electric_prior(cls):
        # Explicit authored 10–46-style surface assumptions, not source measurements.
        return cls(tuple(StringSurface(surface,diameter,roughness) for surface,diameter,roughness in (
            ('roundwound',1.1684,1.),('roundwound',.9144,.9),('roundwound',.6604,.8),
            ('plain-metal',.4318,.12),('plain-metal',.3302,.1),('plain-metal',.254,.08))))
    def payload(self):return asdict(self)
    @classmethod
    def parse(cls,data):
        fields(data,tuple(cls.__dataclass_fields__),'handling profile')
        require(isinstance(data['strings'],(tuple,list)) and 1<=len(data['strings'])<=12,'Surface count limit')
        return cls(**dict(data,strings=tuple(StringSurface.parse(s) for s in data['strings'])))


@dataclass(frozen=True)
class HandlingEvent:
    kind: str
    start: int
    frames: int
    voice: str
    pitch: int
    amplitude: float
    seed: int
    frequency: float


class StringHandlingRenderer:
    implementation_id='submediant.pickup-domain-string-handling-v1'
    work_per_frame=32
    def plan(self,profile,notes,tuning,scale):
        require(len(profile.strings)==len(tuning),'Handling surfaces must match physical strings')
        prior={};events=[]
        for note in sorted(notes,key=lambda n:(n.start_frame,n.voice,n.id)):
            index=int(note.voice[7:])-1;surface=profile.strings[index];opening=tuning[index]
            previous=prior.get(note.voice);prior[note.voice]=note
            if not note.velocity:continue
            # Diameter has a deliberately weak authored effect; roughness dominates movement.
            gauge=min(1.25,max(.75,(surface.diameter_mm/.6604)**.2))
            def event(kind,frames,amplitude,frequency,from_pitch=None):
                if amplitude==0:return
                require(frequency+(12000*(frames-1)/RATE if kind=='movement' else frequency if kind=='open-rattle' else 0)<RATE/2,'Handling carrier exceeds Nyquist')
                # No note IDs, ordering indices, Python hash or mutable RNG state.
                key=canonical_json([self.implementation_id,profile.seed,note.voice,note.start_frame,
                    kind,note.pitch,from_pitch])
                seed=int.from_bytes(sha256(key.encode()).digest()[:8],'little')
                events.append(HandlingEvent(kind,note.start_frame,frames,note.voice,note.pitch,amplitude,seed,frequency))
            event('contact',288,scale*profile.contact_level*note.velocity*(.65+.35*surface.roughness),1800)
            if note.pitch==opening:
                event('open-rattle',1680,scale*profile.open_rattle_level*note.velocity*gauge,
                    440*2**((opening-69)/12)*8)
            if (previous is not None and previous.velocity>0 and previous.pitch>opening and note.pitch>opening
                and previous.pitch!=note.pitch and 0<=note.start_frame-previous.end_frame<=profile.recent_gap_frames):
                distance=abs(note.pitch-previous.pitch)
                amplitude=scale*profile.movement_level*surface.roughness*gauge*math.sqrt(previous.velocity*note.velocity)*min(1,math.sqrt(distance/7))
                event('movement',1440,amplitude,1100+90*min(distance,12),previous.pitch)
        return tuple(sorted(events,key=lambda e:(e.start,e.voice,e.kind)))
    @staticmethod
    def white(seed,ages):
        # SplitMix64 counter mapping is explicitly fixed. Pre-event FIR history is zero.
        valid=ages>=0
        with np.errstate(over='ignore'):
            x=np.maximum(ages,0).astype(np.uint64)+np.uint64(seed)+np.uint64(0x9E3779B97F4A7C15)
            x=(x^(x>>np.uint64(30)))*np.uint64(0xBF58476D1CE4E5B9)
            x=(x^(x>>np.uint64(27)))*np.uint64(0x94D049BB133111EB)
            x=x^(x>>np.uint64(31))
        return (((x>>np.uint64(11)).astype(float)/2**53)*2-1)*valid
    def event_window(self,event,ages):
        t=ages/RATE;x=ages/(event.frames-1)
        # Fixed finite differences have L1 <=1; envelope follows coloring and
        # sets exact finite support, so there is no hidden color-filter tail.
        a=self.white(event.seed,ages);b=self.white(event.seed,ages-1);c=self.white(event.seed,ages-5)
        if event.kind=='contact':
            color=(a-b)*.5;envelope=np.sin(np.pi*x)**2*np.exp(-6*x)
            carrier=color
        elif event.kind=='movement':
            color=(a+b-c-self.white(event.seed,ages-6))*.25
            phase=2*np.pi*(event.frequency*t+6000*t*t)
            carrier=.7*np.sin(phase)*(.75+.25*color)+.3*color
            envelope=np.sin(np.pi*x)**2
        else:
            color=(a-c)*.5
            carrier=color*(.4+.6*np.sin(2*np.pi*event.frequency*t)**2)
            envelope=np.sin(np.pi*x)**2*np.exp(-4*x)
        return event.amplitude*envelope*carrier
    def window(self,events,first,last):
        output=np.zeros(last-first)
        for event in events:
            a=max(first,event.start);b=min(last,event.start+event.frames)
            if b>a:output[a-first:b-first]+=self.event_window(event,np.arange(a-event.start,b-event.start,dtype=np.int64))
        return output
