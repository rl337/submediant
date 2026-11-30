"""Offline node-major block DSP with checked, individually scoped histories."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from types import MappingProxyType
import shutil
import wave
from contextlib import closing
import numpy as np
from .component_model import RATE,SignalRef,PortKind,Direction,require
from .audio_component import AudioComponent,BlockOptions
from .equipment_dsp import EquipmentFactories,CompositeAudioComponent,CompositeExecutionPlan
from .signal_spool import SpoolOptions,SignalStoreBuilder,SignalStore


@dataclass(frozen=True)
class RouteBuffer:
    serial: int


class PCMReader:
    """Open-result view of disk-backed interleaved signed 16-bit little-endian PCM.

    ``len(reader)`` returns frames; ``tobytes()`` reads all raw samples into memory
    without a WAV header. Access after the owning result closes is rejected."""
    def __init__(self,store,path,frames): self.store,self.path,self.frames=store,path,frames
    def __len__(self): self.store._storage.check();return self.frames
    def tobytes(self):
        self.store._storage.check()
        with wave.open(str(self.path),'rb') as source: return source.readframes(self.frames)


@dataclass(frozen=True)
class SpooledPerformanceResult:
    """Disk-backed result returned by EquipmentSession.export.

    Use as a context manager or call ``close()``. Signal readers and the temporary
    ``wav_path`` are valid only while the result is open. ``wav`` reads the whole
    WAV into memory; ``pcm`` is a PCMReader, not a NumPy array. Use
    ``pcm.tobytes()`` for signed 16-bit little-endian frames, or ``copy_wav`` to
    retain the WAV without materializing it. Copy retained data before closing.
    The export destination is independent of this temporary storage."""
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


class BlockGraphExecutor:
    def __init__(self,writer,options,blocks): self.writer,self.options,self.blocks,self.serial=writer,options,blocks,0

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

    def validate(self,device,definition,notes):
        if any(p.kind is PortKind.PERFORMANCE for p in definition.ports):
            from .performance_model import ResolvedPerformanceEvent
            require(all(isinstance(n,ResolvedPerformanceEvent) for n in notes),'Performance input requires resolved events')
        device.validate_events(notes)
        if isinstance(device,CompositeAudioComponent):
            plan=device.spool_plan(notes)
            require(isinstance(plan,CompositeExecutionPlan) and plan.component.id==definition.id and plan.component.ports==definition.ports,'Invalid composite spool plan')
            require(plan.component.connections==definition.connections and tuple((path,c.ports,c.connections) for path,c in plan.component.walk())==tuple((path,c.ports,c.connections) for path,c in definition.walk()),'Runtime composite changed declared routing or observations')
            require(plan.order==device.order and all(n in notes for n in plan.notes),'Invalid composite spool notes or order')
            for name,child in plan.children:
                self.validate(child,next(c for c in plan.component.children if c.id==name),plan.notes)
        else:
            require(isinstance(device,AudioComponent),'Component needs an explicit block implementation')
            device.validate_blocks()
            require(self.options.cache_samples>len([p for p in definition.ports if p.kind is PortKind.AUDIO and p.direction is Direction.OUTPUT]),'Cache too small for output staging')
            require({d.port for d in device.input_history()}<={p.id for p in definition.ports if p.kind is PortKind.AUDIO and p.direction is Direction.INPUT},'History declared for missing input')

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
                    if port.kind in (PortKind.MUSICAL,PortKind.PERFORMANCE):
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
        readers=MappingProxyType({port:self.writer[key] for port,key in inputs.items()})
        refs=tuple(SignalRef(path,port) for port in sorted(expected))
        def windows():
            with closing(device.audio_blocks(notes,readers,frames,self.blocks)) as stream:
                for result in stream:
                    require(set(result.outputs)==expected and not result.internal,'Equipment block output contract mismatch')
                    yield {SignalRef(path,port):values for port,values in result.outputs.items()}
        self.writer.add_blocks(refs,windows(),frames)
        return {port:SignalRef(path,port) for port in expected}



class SpoolingExecutor:
    def __init__(self,factories: EquipmentFactories,options: SpoolOptions,blocks: BlockOptions): self.factories,self.options,self.blocks=factories,options,blocks

    def render(self,plan,render_id,expected=None):
        with SignalStoreBuilder(self.options) as writer:
            execution=BlockGraphExecutor(writer,self.options,self.blocks);completed=[]
            devices=tuple(self.factories.factory_for(p.definition).create(p.definition) for p in plan.devices)
            for planned,device in zip(plan.devices,devices): execution.validate(device,planned.definition.component,planned.notes)
            for planned,device in zip(plan.devices,devices):
                definition=planned.definition
                sources={}
                for link in planned.inputs:
                    source=writer[completed[link.source_index][link.source_port]]
                    sources.setdefault(link.target_port,[]).append((source,link.gain.as_dsp_float()))
                inputs={port:execution.mix(values,planned.output_frames) for port,values in sources.items()}
                completed.append(execution.run(device,definition.component,(definition.id,),planned.notes,inputs,planned.output_frames))
                for key in inputs.values(): writer.discard(key)
            require(set(writer._signals)==set(plan.signals),'Equipment did not observe every declared signal')
            masters=tuple(writer[completed[plan.master_index][port]] for port in plan.master_ports);path=writer.directory/'master.wav'
            with wave.open(str(path),'wb') as output:
                output.setnchannels(len(masters));output.setsampwidth(2);output.setframerate(RATE);output.setnframes(plan.output_frames)
                for start in range(0,plan.output_frames,self.options.read_samples):
                    stop=min(plan.output_frames,start+self.options.read_samples)
                    chunks=tuple(master.read_slice(start,stop) for master in masters)
                    values=chunks[0] if len(chunks)==1 else np.column_stack(chunks)
                    require(np.max(np.abs(values),initial=0)<=1,'Equipment master exceeds signed 16-bit range')
                    output.writeframesraw(np.rint(values*32767).astype('<i2').tobytes())
            digest=sha256()
            with path.open('rb') as source:
                for chunk in iter(lambda:source.read(65536),b''): digest.update(chunk)
            digest=digest.hexdigest()
            if expected is not None: require(expected[1]==digest,'Rendered equipment WAV SHA-256 mismatch')
            return SpooledPerformanceResult(writer.finish(),path,plan.output_frames,render_id,digest,plan)
