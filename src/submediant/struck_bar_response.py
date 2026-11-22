"""Bounded effective struck-bar graphs; no material or geometry identification."""
from dataclasses import dataclass
import math
import numpy as np
from .component_model import (RATE,ComponentDefinition,InternalConnection,InternalEndpoint,
                              audio_in,audio_out,number,require,typed_tuple,identity)
from .equipment_dsp import CompositeAudioComponent,CabinetToneFilter,SumAudio


def contact_pulse(tau):
    """Finite normalized excitation, identical to the study's contact kernel."""
    number(tau,1e-5,1e-3,'effective excitation time constant')
    size=max(2,math.ceil(12*tau*RATE));ages=np.arange(size)
    pulse=np.exp(-ages/(RATE*tau));fade=max(2,math.ceil(size*.1))
    pulse[-fade:]*=.5*(1+np.cos(np.linspace(0,np.pi,fade)))
    pulse/=pulse.sum()
    return pulse


@dataclass(frozen=True)
class EffectiveMode:
    frequency_hz: float
    amplitude: float
    t60_seconds: float
    def __post_init__(self):
        number(self.frequency_hz,20,.98*RATE/2,'mode frequency')
        number(self.amplitude,-2,2,'signed effective mode amplitude')
        number(self.t60_seconds,.02,4,'finite mode decay')


@dataclass(frozen=True)
class StruckBarResponse:
    modes: tuple[EffectiveMode,...]
    contact_tau_seconds: float
    evidence: str
    level: float=1.
    version: str='effective-struck-bar-v1'
    def __post_init__(self):
        typed_tuple(self,'modes',EffectiveMode)
        require(1<=len(self.modes)<=8,'Expected 1–8 effective modes')
        require(any(m.amplitude for m in self.modes),'Silent response')
        number(self.contact_tau_seconds,1e-5,1e-3,'effective contact time')
        number(self.level,.001,1,'response level')
        require(self.version=='effective-struck-bar-v1','Unsupported response version')
        require(isinstance(self.evidence,str) and 0<len(self.evidence)<=2000,'Response requires evidence qualification')
    @property
    def identity(self):return identity(self)


@dataclass(frozen=True)
class StruckBarRender:
    samples: np.ndarray
    contact: np.ndarray
    modes: tuple[np.ndarray,...]
    graph_identity: str


class StruckBarRenderer:
    implementation_id='submediant.effective-struck-bar-graph-v1'
    def kernels(self,response):
        require(isinstance(response,StruckBarResponse),'Expected typed struck-bar response')
        contact=contact_pulse(response.contact_tau_seconds);modes=[]
        for m in response.modes:
            count=math.ceil(m.t60_seconds*RATE);t=np.arange(count)/RATE
            kernel=np.sin(2*np.pi*m.frequency_hz*t)*np.exp(-np.log(1000)*t/m.t60_seconds)
            fade=max(2,math.ceil(count*.05));kernel[-fade:]*=np.linspace(1,0,fade)
            kernel*=m.amplitude*response.level
            modes.append(kernel)
        return contact,tuple(modes)
    def render(self,response):
        contact,modes=self.kernels(response);frames=len(contact)+max(map(len,modes))-1
        children=[ComponentDefinition('contact','Effective contact',(audio_in(),audio_out()))]
        children.extend(ComponentDefinition(f'mode-{i}',f'Effective mode {i+1}',(audio_in(),audio_out())) for i in range(len(modes)))
        children.append(ComponentDefinition('sum','Modal sum',(audio_in(),audio_out())))
        def link(a,ap,b,bp):return InternalConnection(InternalEndpoint(a,ap),InternalEndpoint(b,bp))
        links=[link(None,'in','contact','in')]
        for i in range(len(modes)):
            links.extend((link('contact','out',f'mode-{i}','in'),link(f'mode-{i}','out','sum','in')))
        links.append(link('sum','out',None,'out'))
        definition=ComponentDefinition('response','Effective struck bar',(audio_in(),audio_out()),tuple(children),tuple(links))
        implementations={'contact':CabinetToneFilter(contact),'sum':SumAudio()}
        implementations.update({f'mode-{i}':CabinetToneFilter(mode) for i,mode in enumerate(modes)})
        impulse=np.zeros(frames);impulse[0]=1
        result=CompositeAudioComponent(definition,implementations).process((),{'in':impulse},frames)
        samples=result.outputs['out']
        require(np.isfinite(samples).all() and np.max(np.abs(samples))<=1,'Struck-bar response exceeds headroom')
        observed={(ref.path[-1],ref.port):values for ref,values in result.internal.items()}
        return StruckBarRender(samples,observed['contact','out'],tuple(observed[f'mode-{i}','out'] for i in range(len(modes))),
                               identity((self.implementation_id,response,definition)))


def legacy_xylophone_response(parameters,pitch,mallet):
    """Compatibility probe only; historical rendering continues unchanged."""
    from .mallet_response_graph import ResponseParameters,REFERENCE_TAU,RATIOS,MalletResponseRenderer
    from .xylophone_compiler import BEAM_ROOTS
    from .xylophone_runtime import shape_weight
    require(isinstance(parameters,ResponseParameters),'Expected legacy response parameters')
    require(mallet in ('hardrubber','rosewood'),'Unknown legacy mallet')
    frequencies=MalletResponseRenderer().mode_frequencies(parameters,pitch)
    tau=10**parameters.parameter if mallet=='rosewood' and parameters.kind=='contact-pulse' else REFERENCE_TAU
    condition=10**(parameters.relative_level_db/20) if mallet=='rosewood' else 1.
    modes=[]
    for root,hz,gain,t60 in zip(BEAM_ROOTS,frequencies,parameters.gains,parameters.t60_seconds):
        alias=max(0,min(1,(.98*RATE/2-hz)/(.08*RATE/2)))
        if alias==0:continue
        tilt=parameters.parameter*np.log2(hz/1000) if mallet=='rosewood' and parameters.kind=='empirical-tilt' else 0.
        amplitude=parameters.level*condition*gain*shape_weight(root,.37)*alias*10**(tilt/20)
        modes.append(EffectiveMode(hz,float(amplitude),t60))
    return StruckBarResponse(tuple(modes),tau,'Compatibility projection of existing effective xylophone response; no new physical inference.')
