"""Note-local RNG and excitation state across bounded percussion blocks."""
import numpy as np
from .audio_component import DeviceAudio
from .component_model import RATE
from .equipment_blocks import current,convolve


def decay(offsets,seconds):
    t=offsets/RATE;natural=max(2,int(seconds*RATE+.5));fade=max(2,int(natural*.05))
    return t,np.exp(-np.log(1000)*t/seconds)*np.clip((natural-1-offsets)/max(1,fade-1),0,1)


def active(events,piece,block,lifetime):
    from .percussion_dsp import strikes
    for event in strikes(events,piece):
        end=min(block.total,event.frame+lifetime(event));left=max(block.start,event.frame);right=min(block.end,end)
        if right>left: yield event,left,right,end,np.arange(left-event.frame,right-event.frame,dtype=float)


def membrane(self,events,inputs,block,state):
    from .equipment_dsp import random_for
    p=self.piece;d=p.body;out=np.zeros(block.frames)
    for e,left,right,end,offsets in active(events,p.id,block,lambda e:p.tail_frames):
        t,envelope=decay(offsets,d.decay.as_dsp_float())
        phase=2*np.pi*d.tuning.as_dsp_float()*(t+d.pitch_drop.as_dsp_float()*.025*(1-np.exp(-t/.025)))
        body=sum(gain*np.sin(phase*ratio)*np.exp(-t*(ratio-1)*7) for ratio,gain in ((1,.75),(1.59,.14),(2.14,.07),(2.65,.03)))
        rng=state.setdefault(e.id,random_for(self.seed,p.id+':'+e.id+':head'))
        transient=rng.uniform(-1,1,len(t))*d.attack.as_dsp_float()*np.exp(-t/.004)
        out[left-block.start:right-block.start]+=p.level.as_dsp_float()*e.velocity*(body*(1-np.exp(-t/.0005))+transient)*envelope
        if block.end>=end: state.pop(e.id,None)
    return DeviceAudio({'out':out},{})


def wires(self,events,inputs,block,state):
    from .equipment_dsp import random_for
    p=self.piece;out=np.zeros(block.frames);head=current(inputs)
    excitation=np.sqrt(np.maximum(0,convolve(inputs['in'],np.ones(24)/24,block,lambda v:np.abs(v))))
    for e,left,right,end,offsets in active(events,p.id,block,lambda e:int(p.wires.decay.as_dsp_float()*RATE+.5)):
        s=state.setdefault(e.id,{'rng':random_for(self.seed,p.id+':'+e.id+':wires'),'history':np.zeros(4)})
        t,envelope=decay(offsets,p.wires.decay.as_dsp_float());raw=s['rng'].uniform(-1,1,len(t))
        combined=np.concatenate((s['history'],raw));noise=raw-np.convolve(combined,np.ones(5)/5)[4:4+len(raw)];s['history']=combined[-4:]
        out[left-block.start:right-block.start]+=noise*envelope*(1-np.exp(-t/.0007))*p.wires.gain.as_dsp_float()*e.velocity*excitation[left-block.start:right-block.start]
        if block.end>=end: state.pop(e.id,None)
    return DeviceAudio({'out':head+out,'noise':out},{})


def cymbal(self,events,inputs,block,state):
    from .equipment_dsp import random_for
    from .percussion_models import cymbal_voice_span
    p=self.piece;out=np.zeros(block.frames);local=tuple(e for e in events if e.piece==p.id)
    ratios=(.68,1,1.31,1.53,1.87,2.13,2.42,2.73,3.05,3.44,3.81,4.21,4.67,5.14,5.63,6.17,6.8,7.51)
    if 'spans' not in state:
        state['spans']={e.id:cymbal_voice_span(p,e,local) for e in local if hasattr(e,'zone')}
    spans=state['spans']
    for e,left,right,end,offsets in active(local,p.id,block,lambda e:spans[e.id].frames):
        profile=next(v for v in p.excitations if v.zone is e.zone);span=spans[e.id]
        if e.id not in state:
            rng=random_for(self.seed,p.id+':'+e.id+':'+str(self.ratio))
            phases={i:rng.uniform(0,2*np.pi) for i,ratio in enumerate(ratios) if p.tuning.as_dsp_float()*self.ratio*ratio<RATE*.49}
            state[e.id]={'rng':rng,'phases':phases,'history':np.zeros(2)}
        s=state[e.id];t,envelope=decay(offsets,span.seconds)
        natural_end=e.frame+min(span.frames,block.total-e.frame)
        if span.choke_frame is not None and span.choke_frame<natural_end:
            release=min(p.choke_frames,natural_end-span.choke_frame);age=offsets-(span.choke_frame-e.frame)
            mask=age>=0;envelope[mask]*=.5*(1+np.cos(np.clip(age[mask],0,max(0,release-1))*np.pi/max(1,release-1)))
            envelope[age>=release]=0
        signal=np.zeros(len(t))
        for i,ratio in enumerate(ratios):
            if i not in s['phases']: continue
            hz=p.tuning.as_dsp_float()*self.ratio*ratio
            balance=profile.bell.as_dsp_float() if i<5 else 1-profile.bell.as_dsp_float()*.7
            signal+=.2/(i+3)**.9*balance*np.sin(2*np.pi*hz*t+s['phases'][i])*np.exp(-t*ratio*1.2)
        raw=s['rng'].uniform(-1,1,len(t));combined=np.concatenate((s['history'],raw))
        noise=raw-np.convolve(combined,np.ones(3)/3)[2:2+len(raw)];s['history']=combined[-2:]
        signal+=noise*profile.wash.as_dsp_float()*.18
        signal*=envelope*(1-np.exp(-t/.0007))*e.velocity*p.level.as_dsp_float()*self.gain
        out[left-block.start:right-block.start]+=signal
        if block.end>=end: state.pop(e.id,None)
    return DeviceAudio({'out':out},{})
