"""Bounded offline ideal-string initial-value graphs; no acoustic-body claim."""
from dataclasses import dataclass,asdict
import math
import numpy as np
from pyiv import Config
from .component_model import (RATE,require,integer,number,identifier,typed_tuple,identity,
    ComponentDefinition,InternalConnection,InternalEndpoint,audio_in,audio_out)
from .instrument_description import parse_json,fields,canonical_json
from .equipment_dsp import CabinetToneFilter,CompositeAudioComponent,SumAudio


@dataclass(frozen=True)
class OpenString:
    """Declared open-string MIDI anchor with explicitly unknown dimensions.

    This probe accepts pitches 48–84 and requires length_m, tension_n and
    linear_density_kg_m to remain None. Equal-tempered tuning is an authored anchor,
    not evidence that material properties or tension were identified.

    Examples:
        >>> string = OpenString('string-1', 67)
        >>> string.pitch, string.length_m
        (67, None)"""
    id: str
    pitch: int
    length_m: None=None
    tension_n: None=None
    linear_density_kg_m: None=None
    def __post_init__(self):
        identifier(self.id);integer(self.pitch,48,84,'declared open pitch')
        require(self.length_m is None and self.tension_n is None and self.linear_density_kg_m is None,
            'This probe accepts unknown dimensions only; tuning is an authored frequency anchor')


@dataclass(frozen=True)
class UkuleleStringRequest:
    """Bounded ideal-string probe using normalized positions and effective decay.

    Four ordered strings are required. Pluck and displacement-observation positions
    are fractions of speaking length; they are distinct physical operations.
    Mode count is 1–31, fundamental T60 is seconds, damping_slope is an effective
    mode-index coefficient, and output_scale is fixed displacement scaling.
    This initial-value probe does not implement an acoustic body or identify tension."""
    id: str
    strings: tuple[OpenString,...]
    pluck_fraction: float
    observation_fraction: float
    mode_count: int
    fundamental_t60_seconds: float
    damping_slope: float
    output_scale: float
    qualification: str
    def __post_init__(self):
        identifier(self.id);typed_tuple(self,'strings',OpenString)
        require(tuple(s.id for s in self.strings)==tuple(f'string-{i}' for i in range(1,5)),'Expected four ordered strings')
        number(self.pluck_fraction,.05,.95,'normalized pluck position')
        number(self.observation_fraction,0,1,'normalized displacement observation')
        integer(self.mode_count,1,31,'modal count') # leaves one child for the graph sum
        number(self.fundamental_t60_seconds,.1,4,'effective fundamental T60')
        number(self.damping_slope,0,.2,'effective damping slope')
        number(self.output_scale,.001,.1,'fixed displacement output scale')
        require(isinstance(self.qualification,str) and 0<len(self.qualification)<=2000,'Missing evidence qualification')
    @classmethod
    def parse(cls,payload):
        data=parse_json(payload)
        fields(data,('format','version','id','strings','pluck_fraction','observation_fraction','mode_count',
            'fundamental_t60_seconds','damping_slope','output_scale','qualification'),'ukulele string request')
        require(data['format']=='submediant.ukulele-string-probe' and type(data['version']) is int and data['version']==1,'Unsupported request')
        require(isinstance(data['strings'],list) and len(data['strings'])==4,'Expected four strings')
        strings=[]
        for s in data['strings']:
            fields(s,('id','pitch','length_m','tension_n','linear_density_kg_m'),'open string');strings.append(OpenString(**s))
        return cls(**{k:v for k,v in data.items() if k not in ('format','version','strings')},strings=tuple(strings))


@dataclass(frozen=True)
class PluckedMode:
    harmonic: int
    frequency_hz: float
    amplitude: float
    t60_seconds: float
    def __post_init__(self):
        integer(self.harmonic,1,31,'harmonic');number(self.frequency_hz,20,.98*RATE/2,'damped frequency')
        require(self.frequency_hz<.98*RATE/2,'Mode reaches Nyquist cutoff')
        number(self.amplitude,-5,5,'signed displacement coefficient');number(self.t60_seconds,.0001,4,'modal T60')


@dataclass(frozen=True)
class PluckedStringResponse:
    id: str
    pitch: int
    modes: tuple[PluckedMode,...]
    pruned_harmonics: tuple[int,...]
    def __post_init__(self):
        identifier(self.id);integer(self.pitch,48,84,'open pitch');typed_tuple(self,'modes',PluckedMode)
        require(isinstance(self.pruned_harmonics,(list,tuple)),'Expected pruned harmonics')
        object.__setattr__(self,'pruned_harmonics',tuple(self.pruned_harmonics))
        for h in self.pruned_harmonics:integer(h,1,31,'pruned harmonic')
        harmonics=tuple(m.harmonic for m in self.modes)+self.pruned_harmonics
        require(1<=len(self.modes)<=31 and harmonics==tuple(range(1,len(harmonics)+1)),'Invalid modal inventory')
    @property
    def frames(self):return max(math.ceil(m.t60_seconds*RATE) for m in self.modes)


@dataclass(frozen=True)
class PluckedStringModel:
    id: str
    strings: tuple[PluckedStringResponse,...]
    output_scale: float
    request_identity: str
    compiler_identity: str
    qualification: str
    def __post_init__(self):
        identifier(self.id);typed_tuple(self,'strings',PluckedStringResponse)
        require(tuple(s.id for s in self.strings)==tuple(f'string-{i}' for i in range(1,5)),'Expected four ordered strings')
        number(self.output_scale,.001,.1,'fixed output scale')
        require(isinstance(self.request_identity,str) and len(self.request_identity)==64
            and all(c in '0123456789abcdef' for c in self.request_identity),'Invalid request identity')
        require(isinstance(self.compiler_identity,str) and 0<len(self.compiler_identity)<=160,'Invalid compiler identity')
        require(isinstance(self.qualification,str) and 0<len(self.qualification)<=2000,'Missing qualification')
        require(all(sum(abs(m.amplitude)*math.hypot(1,math.log(1000)/(m.t60_seconds*2*math.pi*m.frequency_hz))
            for m in s.modes)*self.output_scale<.95 for s in self.strings),'Insufficient conservative headroom')
    def payload(self):return dict(format='submediant.plucked-string-model',version=1,sample_rate=RATE,
        renderer='submediant.plucked-displacement-graph-v1',**asdict(self))
    @property
    def identity(self):return identity(self.payload())
    def to_json(self):return canonical_json(dict(self.payload(),identity=self.identity))
    @classmethod
    def parse(cls,payload):
        data=parse_json(payload)
        fields(data,('format','version','sample_rate','renderer','id','strings','output_scale','request_identity',
            'compiler_identity','qualification','identity'),'plucked model')
        require(data['format']=='submediant.plucked-string-model' and type(data['version']) is int and data['version']==1
            and type(data['sample_rate']) is int and data['sample_rate']==RATE
            and data['renderer']=='submediant.plucked-displacement-graph-v1','Unsupported plucked model')
        require(isinstance(data['strings'],list) and len(data['strings'])==4,'Expected four responses')
        strings=[]
        for s in data['strings']:
            fields(s,('id','pitch','modes','pruned_harmonics'),'string response')
            require(isinstance(s['modes'],list) and 1<=len(s['modes'])<=31,'Invalid mode count')
            modes=[]
            for m in s['modes']:
                fields(m,('harmonic','frequency_hz','amplitude','t60_seconds'),'plucked mode');modes.append(PluckedMode(**m))
            strings.append(PluckedStringResponse(s['id'],s['pitch'],tuple(modes),s['pruned_harmonics']))
        result=cls(data['id'],tuple(strings),data['output_scale'],data['request_identity'],data['compiler_identity'],data['qualification'])
        require(result.identity==data['identity'],'Plucked model identity mismatch');return result


@dataclass(frozen=True)
class PluckedStringOptions:
    """Whole-inventory preparation budgets, not physical string parameters.

    ``max_kernel_frames`` bounds summed retained modal decay lengths;
    ``max_graph_work`` bounds an FFT/filter work proxy. Neither is an RSS limit.
    Validation occurs after compiling the inventory, before expensive rendering.
    Raising a limit does not change the string coefficients or qualify a model.

    >>> PluckedStringOptions().max_kernel_frames
    4000000"""
    max_kernel_frames: int=4000000
    max_graph_work: int=300000000
    def __post_init__(self):
        integer(self.max_kernel_frames,1,4000000,'kernel budget');integer(self.max_graph_work,1,300000000,'graph work budget')
    def validate(self,model):
        # Whole-inventory preflight. Work is an FFT/filter proxy, not an RSS cap.
        retained=sum(math.ceil(m.t60_seconds*RATE) for s in model.strings for m in s.modes)
        work=sum(s.frames*len(s.modes)*math.ceil(math.log2(2*s.frames)) for s in model.strings)
        require(retained<=self.max_kernel_frames and work<=self.max_graph_work,'Plucked-string preparation budget exceeded')


class PluckedStringCompiler:
    implementation_id='submediant.triangular-string-compiler-v1'
    def __init__(self,options: PluckedStringOptions):self.options=options
    def compile(self,request):
        require(isinstance(request,UkuleleStringRequest),'Expected typed string hypothesis')
        strings=[];p=request.pluck_fraction;q=request.observation_fraction
        for string in request.strings:
            modes=[];pruned=[];fundamental=440*2**((string.pitch-69)/12)
            for n in range(1,request.mode_count+1):
                hz=n*fundamental
                if hz>=.98*RATE/2:pruned.append(n);continue
                amplitude=0. if q in (0,1) else 2*math.sin(n*math.pi*p)*math.sin(n*math.pi*q)/(math.pi**2*n*n*p*(1-p))
                t60=request.fundamental_t60_seconds/(1+request.damping_slope*(n*n-1))
                modes.append(PluckedMode(n,hz,amplitude,t60))
            strings.append(PluckedStringResponse(string.id,string.pitch,tuple(modes),tuple(pruned)))
        result=PluckedStringModel(request.id,tuple(strings),request.output_scale,identity(request),self.implementation_id,request.qualification)
        self.options.validate(result);return result


def modal_motion(mode,t):
    """Release from rest; frequency is the damped audible modal frequency."""
    gamma=math.log(1000)/mode.t60_seconds;omega=2*math.pi*mode.frequency_hz
    return mode.amplitude*np.exp(-gamma*t)*(np.cos(omega*t)+(gamma/omega)*np.sin(omega*t))


@dataclass(frozen=True)
class PluckedStringRender:
    samples: np.ndarray
    identity: str


class PluckedStringRenderer:
    implementation_id='submediant.plucked-displacement-graph-v1'
    def __init__(self,options: PluckedStringOptions):self.options=options
    def scale(self,model):return model.output_scale
    def render(self,model,string_id):
        require(isinstance(model,PluckedStringModel),'Expected concrete plucked model');self.options.validate(model)
        response=next((s for s in model.strings if s.id==string_id),None)
        require(response is not None,'Unavailable string; this probe supports declared open strings only')
        children=[];connections=[];implementations={};scale=self.scale(model)
        number(scale,0,model.output_scale,'render output scale')
        def link(a,b):return InternalConnection(InternalEndpoint(a,'in' if a is None else 'out'),InternalEndpoint(b,'out' if b is None else 'in'))
        for mode in response.modes:
            name=f'mode-{mode.harmonic}';count=math.ceil(mode.t60_seconds*RATE)
            values=modal_motion(mode,np.arange(count)/RATE)*scale
            fade=max(2,math.ceil(count*.05));values[-fade:]*=np.linspace(1,0,fade)
            children.append(ComponentDefinition(name,name,(audio_in(),audio_out())))
            implementations[name]=CabinetToneFilter(values)
            connections.extend((link(None,name),link(name,'sum')))
        children.append(ComponentDefinition('sum','Signed modal sum',(audio_in(),audio_out())))
        implementations['sum']=SumAudio();connections.append(link('sum',None))
        graph=ComponentDefinition('plucked','Initial displacement response',(audio_in(),audio_out()),tuple(children),tuple(connections))
        impulse=np.zeros(response.frames);impulse[0]=1
        samples=CompositeAudioComponent(graph,implementations).process((),{'in':impulse},response.frames).outputs['out']
        require(np.isfinite(samples).all() and np.max(abs(samples),initial=0)<1,'Displacement response exceeds headroom')
        samples=np.frombuffer(samples.tobytes(),dtype=np.float64)
        return PluckedStringRender(samples,identity((self.implementation_id,model.identity,string_id,scale,graph)))


class PluckedStringConfig(Config):
    """Compose bounded offline ideal-string initial-value graphs; no acoustic-body claim.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_plucked_string_options()``: ``PluckedStringOptions()``.
        * ``get_plucked_string_compiler_class()``: ``PluckedStringCompiler``.
        * ``get_plucked_string_renderer_class()``: ``PluckedStringRenderer``.

    Examples:
        >>> config = PluckedStringConfig()
        >>> type(config.get_plucked_string_options()).__name__
        'PluckedStringOptions'"""
    def get_plucked_string_options(self):return PluckedStringOptions()
    def get_plucked_string_compiler_class(self):return PluckedStringCompiler
    def get_plucked_string_renderer_class(self):return PluckedStringRenderer
    def configure(self):
        self.register_instance(PluckedStringOptions,self.get_plucked_string_options())
        self.register(PluckedStringCompiler,self.get_plucked_string_compiler_class(),singleton=True)
        self.register(PluckedStringRenderer,self.get_plucked_string_renderer_class(),singleton=True)
