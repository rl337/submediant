"""Offline experimental response graphs built from existing audio components.

This is a finite audio-input response graph, not a registered equipment instrument.
No existing xylophone, guitar, kit or Wiggle algorithm is changed.
"""
from dataclasses import dataclass,asdict
import math
import numpy as np
from .component_model import (RATE,ComponentDefinition,InternalConnection,InternalEndpoint,
                              audio_in,audio_out,integer,number,require,identity)
from .equipment_dsp import CompositeAudioComponent,CabinetToneFilter,SumAudio
from .xylophone_compiler import BEAM_ROOTS
from .xylophone_runtime import shape_weight

MODEL_KINDS=('level-only','empirical-tilt','contact-pulse')
REFERENCE_TAU=1e-4
RATIOS=tuple((root/BEAM_ROOTS[0])**2 for root in BEAM_ROOTS)


@dataclass(frozen=True)
class ResponseParameters:
    kind: str
    gains: tuple[float,...]=(1.,.3,.16,.07)
    t60_seconds: tuple[float,...]=(.5,.25,.16,.1)
    level: float=.15
    relative_level_db: float=0.
    parameter: float=0.
    tuning_cents: float=0.
    def __post_init__(self):
        require(self.kind in MODEL_KINDS,'Unsupported mallet candidate')
        for name,lo,hi in (('gains',.001,1),('t60_seconds',.06,1.2)):
            values=getattr(self,name)
            require(isinstance(values,(tuple,list)) and len(values)==4,f'Expected four {name}')
            for value in values:number(value,lo,hi,name)
            object.__setattr__(self,name,tuple(values))
        require(self.gains[0]==1,'Reference modal gain must be one')
        number(self.level,.005,.25,'common response level')
        number(self.relative_level_db,-12,12,'relative mallet level')
        number(self.tuning_cents,-50,50,'training-derived tuning correction')
        limits=(-5,-3) if self.kind=='contact-pulse' else (-6,6) if self.kind=='empirical-tilt' else (0,0)
        number(self.parameter,*limits,'mallet-specific parameter')
    @property
    def identity(self):return identity((MalletResponseRenderer.implementation_id,self))
    def to_dict(self):return asdict(self)


def contact_pulse(tau):
    number(tau,1e-5,1e-3,'effective excitation time constant')
    size=max(2,math.ceil(12*tau*RATE));ages=np.arange(size)
    pulse=np.exp(-ages/(RATE*tau));fade=max(2,math.ceil(size*.1))
    pulse[-fade:]*=.5*(1+np.cos(np.linspace(0,np.pi,fade)))
    pulse/=pulse.sum()
    return pulse


@dataclass(frozen=True)
class ResponseRender:
    samples: np.ndarray
    contact: np.ndarray
    modes: tuple[np.ndarray,...]
    graph_identity: str


def _connection(source,source_port,target,target_port):
    return InternalConnection(InternalEndpoint(source,source_port),InternalEndpoint(target,target_port))


class MalletResponseRenderer:
    implementation_id='submediant.offline-contact-modal-response-v1'
    def mode_frequencies(self,parameters,pitch):
        integer(pitch,53,108,'response pitch')
        fundamental=440*2**((pitch-69)/12)*2**(parameters.tuning_cents/1200)
        return tuple(fundamental*r for r in RATIOS)

    def kernels(self,parameters,pitch,mallet):
        require(isinstance(parameters,ResponseParameters),'Expected typed response parameters')
        require(mallet in ('hardrubber','rosewood'),'Unknown recorded mallet condition')
        tau=10**parameters.parameter if mallet=='rosewood' and parameters.kind=='contact-pulse' else REFERENCE_TAU
        contact=contact_pulse(tau);modes=[]
        condition_gain=10**(parameters.relative_level_db/20) if mallet=='rosewood' else 1.
        for root,hz,gain,t60 in zip(BEAM_ROOTS,self.mode_frequencies(parameters,pitch),parameters.gains,parameters.t60_seconds):
            alias_gain=max(0,min(1,(.98*RATE/2-hz)/(.08*RATE/2)))
            if alias_gain==0: continue
            tilt=parameters.parameter*np.log2(hz/1000) if mallet=='rosewood' and parameters.kind=='empirical-tilt' else 0.
            count=math.ceil(t60*RATE);t=np.arange(count)/RATE
            mode=np.sin(2*np.pi*hz*t)*np.exp(-np.log(1000)*t/t60)
            fade=max(2,math.ceil(count*.05));mode[-fade:]*=np.linspace(1,0,fade)
            mode*=parameters.level*condition_gain*gain*shape_weight(root,.37)*alias_gain*10**(tilt/20)
            require(np.isfinite(mode).all(),'Nonfinite modal response')
            modes.append(mode)
        return contact,tuple(modes)

    def render(self,parameters,pitch,mallet):
        contact,modes=self.kernels(parameters,pitch,mallet)
        frames=len(contact)+max(map(len,modes))-1
        children=[ComponentDefinition('contact','Contact pulse',(audio_in(),audio_out()))]
        children.extend(ComponentDefinition(f'mode-{i}',f'Bending mode {i+1}',(audio_in(),audio_out())) for i in range(len(modes)))
        children.append(ComponentDefinition('sum','Modal sum',(audio_in(),audio_out())))
        connections=[_connection(None,'in','contact','in')]
        for i in range(len(modes)):
            connections.extend((_connection('contact','out',f'mode-{i}','in'),_connection(f'mode-{i}','out','sum','in')))
        connections.append(_connection('sum','out',None,'out'))
        definition=ComponentDefinition('response','Experimental mallet/bar response',(audio_in(),audio_out()),
            tuple(children),tuple(connections))
        implementations={'contact':CabinetToneFilter(contact),'sum':SumAudio()}
        implementations.update({f'mode-{i}':CabinetToneFilter(mode) for i,mode in enumerate(modes)})
        graph=CompositeAudioComponent(definition,implementations)
        impulse=np.zeros(frames);impulse[0]=1
        result=graph.process((),{'in':impulse},frames)
        samples=result.outputs['out']
        require(np.isfinite(samples).all(),'Nonfinite response graph output')
        require(np.max(np.abs(samples),initial=0)<=1,'Response graph exceeds headroom')
        observed={(ref.path[-1],ref.port):values for ref,values in result.internal.items()}
        return ResponseRender(samples,observed['contact','out'],
            tuple(observed[f'mode-{i}','out'] for i in range(len(modes))),
            identity((self.implementation_id,parameters,pitch,mallet,definition)))
