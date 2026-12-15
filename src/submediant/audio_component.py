"""Shared block lifecycle and checked, disk-backed input history contracts."""
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping
import sys
from abc import ABC,abstractmethod
import numpy as np
from .component_model import require,integer,MAX_RENDER_FRAMES


@dataclass(frozen=True)
class DeviceAudio:
    outputs: Mapping[str,np.ndarray]
    internal: Mapping


@dataclass(frozen=True)
class BlockOptions:
    """Execution block capacity in samples, 1–65536 (default 2048).

    Scheduling size is not an instrument coefficient. DSP must preserve its
    absolute clock and history across block boundaries.

    >>> BlockOptions(512).frames
    512"""
    frames: int=2048
    def __post_init__(self): integer(self.frames,1,65536,'audio block size')


@dataclass(frozen=True)
class InputHistory:
    port: str
    frames: int=0
    def __post_init__(self):
        from .component_model import identifier
        identifier(self.port);integer(self.frames,0,MAX_RENDER_FRAMES,'input lookback')


@dataclass(frozen=True)
class AudioBlock:
    """Half-open absolute sample interval within a complete render.

    ``start`` is nonnegative; positive ``frames`` cannot extend past ``total``.
    Components use absolute time to keep envelopes independent of block size.

    >>> AudioBlock(512, 256, 1024).end
    768"""
    start: int
    frames: int
    total: int
    def __post_init__(self):
        integer(self.total,1,MAX_RENDER_FRAMES,'audio duration')
        integer(self.start,0,self.total-1,'block start')
        integer(self.frames,1,self.total-self.start,'block frames')
    @property
    def end(self): return self.start+self.frames


class SampleHistory:
    """An individually owned lease on shared spool pages, not another recording.

    Absolute clock checks precede storage lookup. Disk pages can be evicted
    independently without widening a component's declared access interval.
    """
    def __init__(self,source,lookback,max_read_frames=65536):
        integer(lookback,0,MAX_RENDER_FRAMES,'input lookback')
        integer(max_read_frames,1,131072,'history read size')
        self.max_read_frames=max_read_frames
        self.source,self.lookback=source,lookback;self.closed=False;self.generation=0;self.end=0
    def open_block(self,block):
        require(not self.closed,'Sample history is closed')
        require(block.start==self.end and block.frames>0,'Nonsequential audio block')
        self.end=block.end;self.generation+=1
        return HistoryWindow(self,block,self.generation)
    def close(self): self.closed=True;self.generation+=1;self.source=None


class HistoryWindow:
    def __init__(self,lease,block,generation): self.lease,self.block,self.generation=lease,block,generation
    def _check(self,start,stop):
        lease=self.lease
        require(not lease.closed and lease.generation==self.generation,'Expired sample history window')
        require(type(start) is int and type(stop) is int and self.block.start-lease.lookback<=start<=stop<=self.block.end,
                'Sample access exceeds declared lookback or current block')
    def read(self,start,stop):
        self._check(start,stop);lease=self.lease
        require(stop-start<=lease.max_read_frames,'Sample read exceeds bounded window')
        result=np.zeros(stop-start)
        first=max(0,start);last=min(stop,len(lease.source))
        if last>first: result[first-start:last-start]=lease.source[first:last]
        # A consumer must never mutate pages shared with another branch.
        return np.frombuffer(result.tobytes(),dtype=np.float64)
    def iter_chunks(self,start,stop):
        self._check(start,stop)
        for first in range(start,stop,self.lease.max_read_frames):
            yield self.read(first,min(stop,first+self.lease.max_read_frames))
    def current(self): return self.read(self.block.start,self.block.end)


class ComponentState(ABC):
    """One execution owns disposal; initialization must clean up its own failures."""
    @abstractmethod
    def close(self): ...


class AudioComponent:
    """Common contract inherited by every built-in waveform component.

    A custom whole-array override must opt into a matching block implementation;
    inheriting a built-in implementation must not silently bypass custom DSP.
    """
    _compatible_process=None
    def __init_subclass__(cls,**kwargs):
        super().__init_subclass__(**kwargs)
        if 'process_block' in cls.__dict__ and callable(getattr(cls,'process',None)):
            cls._compatible_process=cls.process
    def process(self,notes,inputs,frames): raise NotImplementedError
    def validate_events(self,notes): pass
    def input_history(self): return ()
    def block_state(self,notes,frames): return {}
    def release_block_state(self,state):
        if isinstance(state,ComponentState):state.close()
        else:
            require(isinstance(state,dict),'Expected typed component state or legacy dictionary')
            state.clear()
    def process_block(self,notes,inputs,block,state):
        raise ValueError('Component needs an explicit block implementation')
    def validate_blocks(self):
        require(getattr(self.process,'__func__',None) is type(self)._compatible_process,
                'Custom processing needs an explicit block implementation')
        declarations=self.input_history()
        require(isinstance(declarations,tuple) and all(isinstance(d,InputHistory) for d in declarations)
                and len({d.port for d in declarations})==len(declarations),'Invalid input history declarations')
    def audio_blocks(self,notes,inputs,frames,options):
        self.validate_blocks();self.validate_events(notes);state=self.block_state(notes,frames)
        leases={}
        try:
            declarations={d.port:d.frames for d in self.input_history()}
            require(set(declarations)<=set(inputs),'History declared for missing input')
            for p,source in inputs.items():
                leases[p]=SampleHistory(source,declarations.get(p,0),options.frames*2)
            for start in range(0,frames,options.frames):
                block=AudioBlock(start,min(options.frames,frames-start),frames)
                windows=MappingProxyType({p:l.open_block(block) for p,l in leases.items()})
                result=self.process_block(notes,windows,block,state)
                require(isinstance(result,DeviceAudio) and all(isinstance(v,np.ndarray) and v.ndim==1 and len(v)==block.frames for v in result.outputs.values()),'Invalid block waveform length')
                yield result
        finally:
            for lease in leases.values(): lease.close()
            active_error=sys.exc_info()[1]
            try:self.release_block_state(state)
            except BaseException as cleanup:
                if active_error is None:raise
                if hasattr(active_error,'add_note'):active_error.add_note('Component state cleanup also failed: '+str(cleanup))
