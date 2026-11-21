"""Bounded-window implementations; whole-array DSP remains the frozen oracle."""
import numpy as np
from .audio_component import DeviceAudio
from .component_model import RATE
from .phase_accumulator import PhaseSum


def current(inputs): return inputs['in'].current()


def convolve(window,kernel,block,transform=None):
    """Fixed partitions bound scratch space even for a long impulse response."""
    out=np.zeros(block.frames)
    partition=min(1024,block.frames)
    for offset in range(0,len(kernel),partition):
        taps=np.asarray(kernel[offset:offset+partition])
        values=window.read(block.start-offset-len(taps)+1,block.end-offset)
        if transform is not None: values=transform(values)
        if len(taps)<=512: response=np.convolve(values,taps)
        else:
            count=len(values)+len(taps)-1;size=1<<(count-1).bit_length()
            response=np.fft.irfft(np.fft.rfft(values,size)*np.fft.rfft(taps,size),size)
        contribution=response[len(taps)-1:len(taps)-1+block.frames]
        # FFT roundoff must not manufacture a noncausal precursor or extend
        # a finite tail. Count support, never threshold legitimate quiet audio.
        support=np.concatenate(([0],np.cumsum(values!=0)))
        contribution=np.where(support[len(taps):]-support[:-len(taps)]>0,contribution,0.)
        out+=contribution
    return out


def amp_kernel(d):
    a=np.exp(-2*np.pi*d.low_cut_hz.as_dsp_float()/RATE);b=np.exp(-2*np.pi*d.high_cut_hz.as_dsp_float()/RATE)
    high=-(1-a)*a**np.arange(d.filter_frames);high[0]+=1;high[-1]-=high.sum()
    low=(1-b)*b**np.arange(d.filter_frames)
    return np.convolve(np.convolve(high,low),low)[:d.filter_frames]


def amplifier(self,notes,inputs,block,state):
    d=self.definition
    if 'kernel' not in state: state['kernel']=amp_kernel(d)
    drive=d.drive.as_dsp_float()
    transform=(lambda a:np.tanh(a*drive)/drive) if drive else None
    return DeviceAudio({'out':convolve(inputs['in'],state['kernel'],block,transform)*d.gain.as_dsp_float()},{})


def pickup(self,notes,inputs,block,state):
    if self.tone==10: out=current(inputs)
    else:
        alpha=(.05 if self.neck else .12)+.08*self.tone
        out=convolve(inputs['in'],alpha*(1-alpha)**np.arange(64),block)
    return DeviceAudio({'out':out*self.gain},{})


def mixer_channel(self,notes,inputs,block,state):
    d=self.definition;preamp=10**(d.input_db.as_dsp_float()/20)
    source=current(inputs)*preamp
    if any(getattr(d,n).as_dsp_float()!=0 for n in ('low','mid','high')):
        a=.04*.96**np.arange(128);a/=a.sum();b=.45*.55**np.arange(128);b/=b.sum()
        low=convolve(inputs['in'],a,block,lambda v:v*preamp)
        high=source-convolve(inputs['in'],b,block,lambda v:v*preamp);mid=source-low-high
        source=low*10**(d.low.as_dsp_float()/20)+mid*10**(d.mid.as_dsp_float()/20)+high*10**(d.high.as_dsp_float()/20)
    return DeviceAudio({'out':source*d.trim.as_dsp_float()*d.gain.as_dsp_float()},{})


def room(self,notes,inputs,block,state):
    out=np.zeros(block.frames)
    for reflection in self.definition.reflections:
        out+=inputs['in'].read(block.start-reflection.delay_frames,block.end-reflection.delay_frames)*reflection.gain.as_dsp_float()
    return DeviceAudio({'out':out},{})


def string_pitches(self,note,offsets,following):
    d=self.definition
    bends=np.interp(offsets,[0,*[p.offset_frames for p in note.bends]],[0,*[p.semitones for p in note.bends]]) if note.bends else np.zeros(len(offsets))
    return note.pitch+bends+self.pressure.curve(note,offsets,d.open_pitch(note.voice),following is not None and following.slide_from==note.id)


def string_wave(d,ph,hz,age):
    out=np.zeros(len(ph))
    for ratio,level in ((1,1),(2,d.octave_up_level),(.5,d.sub_octave_level),(3,d.brightness*.12),(4,d.fourth_harmonic_level),(.25,d.quarter_frequency_level)):
        if level==0: continue
        taper=np.clip((.98*RATE/2-np.asarray(hz)*ratio)/(.08*RATE/2),0,1)
        damping=np.exp(-max(0,ratio-1)*age/(RATE*d.harmonic_decay_seconds)) if d.harmonic_decay_seconds else 1
        out+=level*np.sin(ph*ratio)*taper*damping
    return out


def strings(self,notes,inputs,block,state):
    from .equipment_dsp import frequency
    d=self.definition;out=np.zeros(block.frames);voices=state.setdefault('voices',{})
    pluck=lambda age:1-d.pluck_strength+d.pluck_strength*np.exp(-age/(RATE*d.pluck_decay_seconds))
    for note in notes:
        following=next((n for n in notes if n.voice==note.voice and n.start_frame>=note.end_frame),None)
        slides=following is not None and following.slide_from==note.id
        end=note.end_frame if slides else min(block.total,note.end_frame+d.release_frames,following.start_frame if following else block.total)
        if note.start_frame>=block.end or end<=block.start: continue
        key=('note',note.id)
        if key not in state:
            previous=voices.get(note.voice)
            phase=previous['phase'] if note.slide_from else 0.
            age=previous['age'] if note.slide_from else 0
            s={'phase_start':phase,'age_start':age,'cumulative':0.,'sum':PhaseSum(note.duration_frames),'previous':previous}
            if note.slide_from:
                glide=min(note.duration_frames,960)
                target=string_pitches(self,note,np.array([glide-1.]),following)[0]
                s['glide']=np.linspace(previous['pitch'],target,glide)
            state[key]=s
        s=state[key];left=max(block.start,note.start_frame);right=min(block.end,note.end_frame)
        if right>left:
            offsets=np.arange(left-note.start_frame,right-note.start_frame,dtype=float)
            pitches=string_pitches(self,note,offsets,following)
            if note.slide_from:
                count=max(0,min(right-note.start_frame,len(s['glide']))-(left-note.start_frame))
                if count: pitches[:count]=s['glide'][left-note.start_frame:left-note.start_frame+count]
            hz=frequency(pitches)
            accumulated=np.cumsum(np.concatenate(([s['cumulative']],hz)))
            phases=s['phase_start']+2*np.pi*accumulated[:-1]/RATE
            s['cumulative']=float(accumulated[-1]);s['sum'].add(hz)
            age=s['age_start']+offsets
            attack=np.ones(len(offsets)) if note.slide_from else np.minimum(1,(offsets+1)/100)
            envelope=d.level*note.velocity*attack*np.exp(-offsets/(RATE*d.decay_seconds))*pluck(age)
            if note.slide_from: envelope=s['previous']['level']*np.exp(-offsets/(RATE*d.decay_seconds))*pluck(age)/pluck(s['age_start'])
            out[left-block.start:right-block.start]+=string_wave(d,phases,hz,age)*envelope
            if right==note.end_frame:
                s.update(phase=s['phase_start']+2*np.pi*s['sum'].value/RATE,pitch=float(pitches[-1]),level=float(envelope[-1]),age=s['age_start']+note.duration_frames)
                voices[note.voice]={k:s[k] for k in ('phase','pitch','level','age')}
        left=max(block.start,note.end_frame);right=min(block.end,end)
        if right>left:
            tail=np.arange(left-note.end_frame,right-note.end_frame)
            phase=s['phase']+2*np.pi*frequency(s['pitch'])*tail/RATE
            release=np.exp(-6*tail/d.release_frames)*(1-tail/d.release_frames)
            out[left-block.start:right-block.start]+=string_wave(d,phase,frequency(s['pitch']),s['age']+tail)*s['level']*release
        if block.end>=end: state.pop(key,None)
    return DeviceAudio({'out':out},{})


def slide(self,notes,inputs,block,state):
    from .equipment_dsp import random_for
    d=self.definition;out=np.zeros(block.frames);by_id={n.id:n for n in notes}
    for note in notes:
        if note.slide_from is None: continue
        size=min(2400,block.total-note.start_frame);left=max(block.start,note.start_frame);right=min(block.end,note.start_frame+size)
        if right<=left: continue
        s=state.setdefault(note.id,{'rng':random_for(d.seed,note.id),'last':0.})
        offsets=np.arange(left-note.start_frame,right-note.start_frame);t=offsets/RATE
        raw=s['rng'].uniform(-1,1,len(t));noise=np.diff(np.concatenate(([s['last']],raw)));s['last']=raw[-1]
        # The original differentiator deliberately suppresses its first sample.
        if left==note.start_frame: noise[0]=0
        angle=offsets*(np.pi/(size-1)) if size>1 else np.zeros(1)
        if offsets[-1]==size-1 and size>1: angle[-1]=np.pi
        envelope=np.sin(angle)**2*np.exp(-18*t);delta=abs(note.pitch-by_id[note.slide_from].pitch)
        out[left-block.start:right-block.start]+=d.level*d.slide_level*note.velocity*min(delta/4,1)*envelope*(.6*np.sin(2*np.pi*(1500*t+2400*t*t))+.4*noise)
        if block.end>=note.start_frame+size: state.pop(note.id,None)
    return DeviceAudio({'out':current(inputs)+out,'squeak':out},{})


def lift(self,notes,inputs,block,state):
    from .equipment_dsp import frequency
    d=self.definition;out=np.zeros(block.frames)
    for note in notes:
        following=next((n for n in notes if n.voice==note.voice and n.start_frame>=note.end_frame),None)
        if not note.finger_lift or note.pitch==d.open_pitch(note.voice) or following is not None and following.slide_from==note.id: continue
        end=min(block.total,note.end_frame+d.lift_frames,following.start_frame if following else block.total)
        left=max(block.start,note.end_frame);right=min(block.end,end)
        if right<=left: continue
        t=np.arange(left-note.end_frame,right-note.end_frame)/RATE
        envelope=(1-np.exp(-t*1500))*np.exp(-t*RATE*7/d.lift_frames)
        out[left-block.start:right-block.start]+=d.level*d.lift_level*note.velocity*np.sin(2*np.pi*frequency(d.open_pitch(note.voice))*t)*envelope
    return DeviceAudio({'out':current(inputs)+out,'residual':out},{})


def pocket(self,notes,inputs,block,state):
    from .equipment_dsp import random_for
    d,v=self.definition,self.voice;out=np.zeros(block.frames)
    for note in notes:
        if note.pitch!=v.note.as_int(): continue
        end=min(block.total,note.end_frame+v.decay_frames);left=max(block.start,note.start_frame);right=min(block.end,end)
        if right<=left: continue
        rng=state.setdefault(note.id,random_for(d.seed,note.id));offsets=np.arange(left-note.start_frame,right-note.start_frame);t=offsets/RATE
        noise=rng.uniform(-1,1,len(t));tone=np.sin(2*np.pi*(v.frequency.as_dsp_float()*t+v.frequency.as_dsp_float()*.006*(1-np.exp(-t*100))))
        envelope=np.exp(-7*offsets/(note.duration_frames+v.decay_frames))
        out[left-block.start:right-block.start]+=d.level.as_dsp_float()*note.velocity*((1-v.noise.as_dsp_float())*tone+v.noise.as_dsp_float()*noise)*envelope
        if block.end>=end: state.pop(note.id,None)
    return DeviceAudio({'out':out},{})
