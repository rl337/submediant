"""Leaf-wise execution preserving batch DSP, with globally bounded captures.

Leaf workspaces still depend on the validated song duration. Only retained
observations and routing buffers are spooled; this is not block DSP.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from types import MappingProxyType
import shutil
import wave
import numpy as np
from .component_model import RATE,SignalRef,PortKind,Direction,require
from .equipment_dsp import EquipmentFactories,CompositeAudioComponent,CompositeExecutionPlan
from .signal_spool import SpoolOptions,SignalStoreBuilder,SignalStore


@dataclass(frozen=True)
class RouteBuffer:
    serial: int


class PCMReader:
    def __init__(self,store,path,frames): self.store,self.path,self.frames=store,path,frames
    def __len__(self): self.store._storage.check();return self.frames
    def tobytes(self):
        self.store._storage.check()
        with wave.open(str(self.path),'rb') as source: return source.readframes(self.frames)


@dataclass(frozen=True)
class SpooledPerformanceResult:
    signals: SignalStore
    wav_path: Path
    frames: int
    render_id: str
    wav_sha256: str
    plan: object

    @property
    def layout(self): return self.plan.layout
    @property
    def wav(self): self.signals._storage.check();return self.wav_path.read_bytes()
    @property
    def pcm(self): return PCMReader(self.signals,self.wav_path,self.frames)
    def copy_wav(self,destination):
        self.signals._storage.check();shutil.copyfile(self.wav_path,destination)
    def close(self): self.signals.close()
    def __enter__(self): self.signals._storage.check();return self
    def __exit__(self,*args): self.close()


class _Execution:
    def __init__(self,writer,options): self.writer,self.options,self.serial=writer,options,0

    def mix(self,sources,frames,key=None):
        if key is None: key=RouteBuffer(self.serial);self.serial+=1
        def windows():
            for start in range(0,frames,self.options.read_samples):
                stop=min(frames,start+self.options.read_samples);values=np.zeros(stop-start)
                for reader,gain in sources:
                    end=min(stop,len(reader))
                    if start>=end: continue
                    source=reader.read_slice(start,end)
                    # Internal links do not multiply; external links always do,
                    # including unity, exactly as in the batch renderer.
                    with np.errstate(over='ignore',invalid='ignore'):
                        values[:end-start]+=source if gain is None else source*gain
                yield values
        self.writer.add_windows(key,windows(),frames)
        return key

    def materialize(self,key,frames):
        require(frames<=self.options.max_leaf_frames,'Leaf workspace frame limit exceeded')
        reader=self.writer[key];require(len(reader)==frames,'Leaf input length mismatch')
        result=np.empty(frames,dtype=np.float64)
        for start in range(0,frames,self.options.read_samples):
            stop=min(frames,start+self.options.read_samples);result[start:stop]=reader.read_slice(start,stop)
        return result

    def run(self,device,definition,path,notes,inputs,frames):
        expected={p.id for p in definition.ports if p.kind is PortKind.AUDIO and p.direction is Direction.OUTPUT}
        if isinstance(device,CompositeAudioComponent):
            plan=device.spool_plan(notes)
            require(isinstance(plan,CompositeExecutionPlan) and plan.component.id==definition.id and plan.component.ports==definition.ports,'Invalid composite spool plan')
            require(plan.component.connections==definition.connections and tuple((path,c.ports,c.connections) for path,c in plan.component.walk())==tuple((path,c.ports,c.connections) for path,c in definition.walk()),'Runtime composite changed declared routing or observations')
            require(all(n in notes for n in plan.notes),'Composite spool plan introduced undeclared musical events')
            definition=plan.component
            children=dict(plan.children)
            require(set(children)=={c.id for c in definition.children} and len(children)==len(plan.children),'Composite spool child mismatch')
            require(plan.order==device.order,'Composite spool order mismatch')
            completed={}
            def source(endpoint): return inputs[endpoint.port] if endpoint.child is None else completed[endpoint.child][endpoint.port]
            for name in plan.order:
                child=next(c for c in definition.children if c.id==name)
                sources={};child_notes=()
                for connection in definition.connections:
                    if connection.target.child!=name: continue
                    port=child.port(connection.target.port)
                    if port.kind is PortKind.MUSICAL:
                        require(connection.source.child is None,'Unsupported internal musical source');child_notes=plan.notes
                    else: sources.setdefault(port.id,[]).append((self.writer[source(connection.source)],None))
                routed={port:self.mix(values,frames) for port,values in sources.items()}
                completed[name]=self.run(children[name],child,(*path,name),child_notes,routed,frames)
                for key in routed.values(): self.writer.discard(key)
            sources={}
            for connection in definition.connections:
                if connection.target.child is None:
                    sources.setdefault(connection.target.port,[]).append((self.writer[source(connection.source)],None))
            require(set(sources)==expected,'Composite output port contract mismatch')
            return {port:self.mix(values,frames,SignalRef(path,port)) for port,values in sources.items()}
        require(frames<=self.options.max_leaf_frames,'Leaf workspace frame limit exceeded')
        arrays={port:self.materialize(key,frames) for port,key in inputs.items()}
        result=device.process(notes,MappingProxyType(arrays),frames)
        require(set(result.outputs)==expected,'Equipment output port contract mismatch')
        outputs={}
        for port,values in result.outputs.items():
            require(isinstance(values,np.ndarray) and values.ndim==1 and len(values)==frames,'Invalid equipment waveform')
            ref=SignalRef(path,port);self.writer.add(ref,values);outputs[port]=ref
        for ref,values in result.internal.items():
            require(ref.path[0]==definition.id,'Unexpected internal signal root')
            require(isinstance(values,np.ndarray) and values.ndim==1 and len(values)==frames,'Invalid internal waveform')
            self.writer.add(SignalRef((*path[:-1],*ref.path),ref.port),values)
        return outputs


class SpoolingExecutor:
    def __init__(self,factories: EquipmentFactories,options: SpoolOptions): self.factories,self.options=factories,options

    def render(self,plan,render_id,expected=None):
        require(all(p.output_frames<=self.options.max_leaf_frames for p in plan.devices),'Leaf workspace frame limit exceeded')
        with SignalStoreBuilder(self.options) as writer:
            execution=_Execution(writer,self.options);completed=[]
            for planned in plan.devices:
                definition=planned.definition
                device=self.factories.factory_for(definition).create(definition)
                sources={}
                for link in planned.inputs:
                    source=writer[completed[link.source_index][link.source_port]]
                    sources.setdefault(link.target_port,[]).append((source,link.gain.as_dsp_float()))
                inputs={port:execution.mix(values,planned.output_frames) for port,values in sources.items()}
                completed.append(execution.run(device,definition.component,(definition.id,),planned.notes,inputs,planned.output_frames))
                for key in inputs.values(): writer.discard(key)
            require(set(writer._signals)==set(plan.signals),'Equipment did not observe every declared signal')
            master=writer[completed[plan.master_index][plan.master_port]];path=writer.directory/'master.wav'
            with wave.open(str(path),'wb') as output:
                output.setnchannels(1);output.setsampwidth(2);output.setframerate(RATE);output.setnframes(plan.output_frames)
                for values in master.iter_chunks():
                    require(np.max(np.abs(values),initial=0)<=1,'Equipment master exceeds signed 16-bit range')
                    output.writeframesraw(np.rint(values*32767).astype('<i2').tobytes())
            digest=sha256()
            with path.open('rb') as source:
                for chunk in iter(lambda:source.read(65536),b''): digest.update(chunk)
            digest=digest.hexdigest()
            if expected is not None: require(expected[1]==digest,'Rendered equipment WAV SHA-256 mismatch')
            return SpooledPerformanceResult(writer.finish(),path,plan.output_frames,render_id,digest,plan)
