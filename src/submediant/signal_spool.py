"""One bounded observation cache, with private temporary float64 disk extents.

Readers copy slices; they never expose mmap views or implicitly materialize a
complete signal. The completed store owns its files until explicitly closed.
A store is single-threaded; concurrent reads/close are not supported.
"""
from collections import OrderedDict
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
import tempfile
import numpy as np
from .component_model import RATE,MAX_FRAMES,require


@dataclass(frozen=True)
class SpoolOptions:
    cache_samples: int=30_000_000
    chunk_samples: int=1_000_000
    read_samples: int=65_536
    max_leaf_frames: int=MAX_FRAMES+RATE*4
    max_chunks: int=100_000
    directory: Path|None=None

    def __post_init__(self):
        for name in ('cache_samples','chunk_samples','read_samples','max_leaf_frames','max_chunks'):
            require(type(getattr(self,name)) is int and getattr(self,name)>0,'Invalid spool '+name)
        require(self.cache_samples<=30_000_000,'Spool cache exceeds 30 million samples')
        require(self.chunk_samples<=1_000_000,'Spool extent exceeds one million samples')
        require(self.max_chunks<=100_000,'Spool metadata exceeds extent limit')
        require(self.directory is None or isinstance(self.directory,Path),'Spool directory must be a Path')


def _write_extent(path,values):
    temporary=path.with_suffix('.partial')
    try:
        with temporary.open('wb') as stream:
            payload=memoryview(values).cast('B')
            require(stream.write(payload)==len(payload),'Short observation extent write')
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


class _Storage:
    def __init__(self,options):
        self.options=options
        self.temporary=tempfile.TemporaryDirectory(prefix='submediant-signals-',dir=options.directory)
        self.directory=Path(self.temporary.name)
        self.cache=OrderedDict();self.lengths={};self.disk=set();self.serial=0
        self.resident_samples=0;self.closed=False

    def check(self): require(not self.closed,'Signal store is closed')

    def make_room(self,count):
        self.check()
        while self.resident_samples+count>self.options.cache_samples:
            key,values=next(iter(self.cache.items()))
            if key not in self.disk:
                _write_extent(self.directory/f'{key}.f64',values)
                self.disk.add(key)
            self.cache.pop(key);self.resident_samples-=len(values)

    def append(self,values):
        self.check()
        require(self.serial<self.options.max_chunks,'Observation extent limit exceeded')
        count=len(values);self.make_room(count)
        key=self.serial;self.serial+=1
        self.cache[key]=np.frombuffer(np.asarray(values,dtype='<f8').tobytes(),dtype='<f8')
        self.lengths[key]=count;self.resident_samples+=count
        return key

    def read(self,key):
        self.check()
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        count=self.lengths[key];self.make_room(count)
        payload=(self.directory/f'{key}.f64').read_bytes()
        require(len(payload)==count*8,'Truncated observation extent')
        values=np.frombuffer(payload,dtype='<f8')
        self.cache[key]=values;self.resident_samples+=count
        return values

    def read_range(self,key,start,stop):
        self.check()
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key][start:stop]
        if stop-start<=self.options.read_samples:
            with (self.directory/f'{key}.f64').open('rb') as source:
                source.seek(start*8);payload=source.read((stop-start)*8)
            require(len(payload)==(stop-start)*8,'Truncated observation extent')
            return np.frombuffer(payload,dtype='<f8')
        return self.read(key)[start:stop]

    def close(self):
        if self.closed: return
        self.closed=True;self.cache.clear();self.lengths.clear();self.disk.clear();self.resident_samples=0
        self.temporary.cleanup()


class SignalReader:
    """Read-only sample-clock signal; whole-array conversion is deliberately explicit."""
    ndim=1
    dtype=np.dtype('float64')

    def __init__(self,storage,chunks,size,chunk_size):
        self._storage,self._chunks,self._size,self._chunk_size=storage,tuple(chunks),size,chunk_size

    def __len__(self): self._storage.check();return self._size

    def __array__(self,*args,**kwargs):
        raise TypeError('Read a bounded signal slice instead of materializing observations')

    def read_slice(self,start,stop):
        self._storage.check()
        require(type(start) is int and type(stop) is int and 0<=start<=stop<=self._size,'Invalid signal slice')
        result=np.empty(stop-start,dtype=np.float64)
        position=start
        while position<stop:
            index,offset=divmod(position,self._chunk_size)
            key=self._chunks[index];count=min(stop-position,self._storage.lengths[key]-offset)
            result[position-start:position-start+count]=self._storage.read_range(key,offset,offset+count);position+=count
        return np.frombuffer(result.tobytes(),dtype=np.float64)

    def __getitem__(self,key):
        require(isinstance(key,slice) and key.step in (None,1),'Signal readers accept contiguous slices only')
        start,stop,step=key.indices(len(self));return self.read_slice(start,max(start,stop))

    def iter_chunks(self,size=None):
        size=self._storage.options.read_samples if size is None else size
        require(type(size) is int and size>0,'Invalid read window')
        for start in range(0,len(self),size): yield self.read_slice(start,min(len(self),start+size))


class SignalStore(Mapping):
    def __init__(self,storage,signals): self._storage,self._signals=storage,dict(signals)
    def __getitem__(self,key): self._storage.check();return self._signals[key]
    def __iter__(self): self._storage.check();return iter(self._signals)
    def __len__(self): self._storage.check();return len(self._signals)
    @property
    def resident_samples(self): return self._storage.resident_samples
    @property
    def directory(self): return self._storage.directory
    def close(self): self._storage.close()
    def __enter__(self): self._storage.check();return self
    def __exit__(self,*args): self.close()


class SignalStoreBuilder:
    def __init__(self,options):
        require(isinstance(options,SpoolOptions),'Expected typed spool options')
        self._storage=_Storage(options);self._signals={};self._finished=False
    @property
    def resident_samples(self): return self._storage.resident_samples
    @property
    def directory(self): return self._storage.directory
    def __getitem__(self,key): return self._signals[key]

    def add_windows(self,key,windows,frames):
        self._storage.check();require(not self._finished,'Signal store builder is finished')
        require(key not in self._signals,'Duplicate observation identity')
        chunk_size=min(self._storage.options.chunk_samples,self._storage.options.cache_samples)
        chunks=[];pending=np.empty(chunk_size,dtype=np.float64);used=0;total=0
        for window in windows:
            require(isinstance(window,np.ndarray) and window.ndim==1 and np.isfinite(window).all(),'Invalid observed waveform')
            offset=0
            while offset<len(window):
                count=min(chunk_size-used,len(window)-offset)
                pending[used:used+count]=window[offset:offset+count];used+=count;offset+=count;total+=count
                require(total<=frames,'Observation length exceeded')
                if used==chunk_size: chunks.append(self._storage.append(pending));used=0
        if used: chunks.append(self._storage.append(pending[:used]))
        require(total==frames,'Observation length mismatch')
        self._signals[key]=SignalReader(self._storage,chunks,frames,chunk_size)
        return self._signals[key]

    def add(self,key,values): return self.add_windows(key,(values,),len(values))

    def discard(self,key):
        require(not self._finished,'Signal store builder is finished')
        reader=self._signals.pop(key)
        for chunk in reader._chunks:
            cached=self._storage.cache.pop(chunk,None)
            if cached is not None: self._storage.resident_samples-=len(cached)
            self._storage.lengths.pop(chunk)
            self._storage.disk.discard(chunk)
            (self.directory/f'{chunk}.f64').unlink(missing_ok=True)

    def finish(self):
        require(not self._finished,'Signal store builder is finished')
        self._storage.check();self._finished=True
        return SignalStore(self._storage,self._signals)

    def __enter__(self): return self
    def __exit__(self,*args):
        if not self._finished: self._storage.close()


def validate_signal(values):
    require(isinstance(values,(np.ndarray,SignalReader)) and values.ndim==1 and len(values)>0,'Invalid actual skin signal')
    windows=values.iter_chunks() if isinstance(values,SignalReader) else (values,)
    require(all(np.isfinite(window).all() for window in windows),'Invalid actual skin signal')
