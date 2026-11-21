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
from .component_model import require


@dataclass(frozen=True)
class SpoolOptions:
    cache_samples: int=1_000_000
    chunk_samples: int=1_000_000
    read_samples: int=65_536
    max_chunks: int=100_000
    directory: Path|None=None

    def __post_init__(self):
        for name in ('cache_samples','chunk_samples','read_samples','max_chunks'):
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
            position=0
            while position<len(payload):
                count=stream.write(payload[position:])
                require(type(count) is int and 0<count<=len(payload)-position,'Short observation extent write')
                position+=count
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


class _PendingPage:
    """Private synchronous writer lease; views must not escape one operation."""
    def __init__(self,storage,offset,count):
        self.storage,self.offset,self.count=storage,offset,count;self.active=True
    def check(self):
        self.storage.check();require(self.active and self.storage.pending is self,'Pending page was released')
    def view(self,start=0,stop=None):
        self.check();stop=self.count if stop is None else stop
        require(0<=start<=stop<=self.count,'Invalid pending page interval')
        return self.storage.arena[self.offset+start:self.offset+stop]
    def write(self,start,values):
        target=self.view(start,start+len(values));target[:]=values


class _Storage:
    def __init__(self,options):
        self.options=options
        self.temporary=tempfile.TemporaryDirectory(prefix='submediant-signals-',dir=options.directory)
        self.directory=Path(self.temporary.name)
        self.arena=np.empty(options.cache_samples,dtype='<f8')
        self.free=[(0,options.cache_samples)];self.ranges={};self.pending=None
        self.cache=OrderedDict();self.lengths={};self.disk=set();self.serial=0
        self.resident_samples=0;self.staging_samples=0;self.closed=False

    def check(self): require(not self.closed,'Signal store is closed')

    def _free(self,offset,count):
        spans=sorted([*self.free,(offset,count)]);merged=[]
        for start,size in spans:
            if merged:
                last,length=merged[-1];require(last+length<=start,'Overlapping sample allocation')
                if last+length==start: merged[-1]=(last,length+size);continue
            merged.append((start,size))
        self.free=merged

    def _evict(self,key):
        values=self.cache[key]
        if key not in self.disk:
            _write_extent(self.directory/f'{key}.f64',values)
            self.disk.add(key)
        # Failed writes leave the original page and ownership intact.
        self.cache.pop(key);offset,count=self.ranges.pop(key)
        self.resident_samples-=count;self._free(offset,count)

    def _allocate(self,count):
        self.check();require(0<count<=self.options.cache_samples,'Page exceeds available cache capacity')
        while True:
            for index,(offset,size) in enumerate(self.free):
                if size>=count:
                    if size==count: self.free.pop(index)
                    else: self.free[index]=(offset+count,size-count)
                    return offset
            require(bool(self.cache),'Cache cannot fit simultaneous staging')
            self._evict(next(iter(self.cache)))

    def begin_page(self,count):
        self.check();require(self.pending is None,'A staging page is already active')
        # Reserve all simultaneous output staging together, avoiding fragmented
        # gaps separated by pinned pages. Consumers can read cold disk slices.
        while self.cache: self._evict(next(iter(self.cache)))
        page=_PendingPage(self,self._allocate(count),count)
        self.pending=page;self.staging_samples=count
        return page

    def release_page(self,page):
        page.check();self._free(page.offset,page.count)
        page.active=False;self.pending=None;self.staging_samples=0

    def _key(self):
        require(self.serial<self.options.max_chunks,'Observation extent limit exceeded')
        key=self.serial;self.serial+=1;return key

    def _publish(self,key,offset,count):
        values=self.arena[offset:offset+count];values.setflags(write=False)
        self.cache[key]=values;self.ranges[key]=(offset,count);self.resident_samples+=count

    def commit_page(self,page,count):
        page.check();require(0<count<=page.count,'Invalid completed page length')
        key=self._key()
        self.lengths[key]=count
        if count<page.count: self._free(page.offset+count,page.count-count)
        self.staging_samples=0;self.pending=None;page.active=False
        self._publish(key,page.offset,count)
        return key

    def append(self,values):
        self.check();key=self._key();count=len(values);offset=self._allocate(count)
        self.arena[offset:offset+count]=values
        self.lengths[key]=count;self._publish(key,offset,count)
        return key

    def read(self,key):
        self.check()
        if key in self.cache:
            self.cache.move_to_end(key);return self.cache[key]
        require(self.pending is None,'Use a bounded cold read while staging')
        count=self.lengths[key];offset=self._allocate(count)
        try:
            payload=memoryview(self.arena[offset:offset+count]).cast('B');position=0
            with (self.directory/f'{key}.f64').open('rb') as source:
                while position<len(payload):
                    size=source.readinto(payload[position:])
                    require(type(size) is int and 0<size<=len(payload)-position,'Truncated observation extent')
                    position+=size
        except BaseException:
            self._free(offset,count);raise
        self._publish(key,offset,count)
        return self.cache[key]

    def read_range(self,key,start,stop):
        self.check()
        if key in self.cache:
            self.cache.move_to_end(key);return self.cache[key][start:stop]
        if stop-start<=self.options.read_samples or self.pending is not None:
            with (self.directory/f'{key}.f64').open('rb') as source:
                source.seek(start*8);payload=source.read((stop-start)*8)
            require(len(payload)==(stop-start)*8,'Truncated observation extent')
            return np.frombuffer(payload,dtype='<f8')
        return self.read(key)[start:stop]

    def discard(self,key):
        if key in self.cache:
            self.cache.pop(key);offset,count=self.ranges.pop(key)
            self.resident_samples-=count;self._free(offset,count)
        self.lengths.pop(key);self.disk.discard(key)
        (self.directory/f'{key}.f64').unlink(missing_ok=True)

    def close(self):
        if self.closed: return
        self.closed=True
        if self.pending is not None: self.pending.active=False;self.pending=None
        self.cache.clear();self.ranges.clear();self.free.clear();self.lengths.clear();self.disk.clear()
        self.resident_samples=0;self.staging_samples=0;self.arena=None
        self.temporary.cleanup()

class SignalReader:
    """Read-only sample-clock signal; whole-array conversion is deliberately explicit."""
    ndim=1
    dtype=np.dtype('float64')

    def __init__(self,storage,chunks,size,chunk_size):
        self._storage,self._chunks,self._size,self._chunk_size=storage,tuple(chunks),size,chunk_size
        self._released=False

    def check(self):
        self._storage.check();require(not self._released,'Signal buffer was released')

    def __len__(self): self.check();return self._size

    def __array__(self,*args,**kwargs):
        raise TypeError('Read a bounded signal slice instead of materializing observations')

    def read_slice(self,start,stop):
        self.check()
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
    def resident_samples(self): return self._storage.resident_samples+self._storage.staging_samples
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
    def resident_samples(self): return self._storage.resident_samples+self._storage.staging_samples
    @property
    def directory(self): return self._storage.directory
    def __getitem__(self,key): return self._signals[key]

    def add_windows(self,key,windows,frames):
        """Coalesce input windows into bounded extents; only the final extent may be partial."""
        self._storage.check();require(not self._finished,'Signal store builder is finished')
        require(key not in self._signals,'Duplicate observation identity')
        chunk_size=min(self._storage.options.chunk_samples,self._storage.options.cache_samples)
        chunks=[];pending=None;used=0;total=0
        try:
            for window in windows:
                require(isinstance(window,np.ndarray) and window.ndim==1 and np.isfinite(window).all(),'Invalid observed waveform')
                offset=0
                while offset<len(window):
                    if pending is None: pending=self._storage.begin_page(chunk_size)
                    count=min(chunk_size-used,len(window)-offset)
                    pending.write(used,window[offset:offset+count]);used+=count;offset+=count;total+=count
                    require(total<=frames,'Observation length exceeded')
                    if used==chunk_size:
                        chunks.append(self._storage.commit_page(pending,used));pending=None;used=0
            require(total==frames,'Observation length mismatch')
            if used: chunks.append(self._storage.commit_page(pending,used));pending=None
            self._signals[key]=SignalReader(self._storage,chunks,frames,chunk_size)
            return self._signals[key]
        finally:
            if pending is not None and pending.active: self._storage.release_page(pending)
            close=getattr(windows,'close',None)
            if close is not None: close()

    def add_blocks(self,keys,blocks,frames):
        """Batch several outputs while charging all unfinished pages to the cache."""
        self._storage.check();require(not self._finished,'Signal store builder is finished')
        require(keys and len(set(keys))==len(keys) and not set(keys)&set(self._signals),'Duplicate observation identity')
        require(self._storage.options.cache_samples>len(keys),'Cache too small for output staging')
        size=min(self._storage.options.chunk_samples,self._storage.options.cache_samples//(len(keys)+1))
        reserved=size*len(keys);page=self._storage.begin_page(reserved)
        pending={k:i*size for i,k in enumerate(keys)};chunks={k:[] for k in keys};used=0;total=0
        try:
            for values in blocks:
                require(set(values)==set(keys),'Block output identity mismatch')
                count=len(values[keys[0]])
                require(count>0 and all(isinstance(v,np.ndarray) and v.ndim==1 and len(v)==count and np.isfinite(v).all() for v in values.values()),'Invalid block waveform')
                offset=0
                while offset<count:
                    take=min(size-used,count-offset)
                    for k in keys: page.write(pending[k]+used,values[k][offset:offset+take])
                    used+=take;offset+=take;total+=take
                    require(total<=frames,'Observation length exceeded')
                    if used==size:
                        for k in keys: chunks[k].append(self._storage.append(page.view(pending[k],pending[k]+size)))
                        used=0
            require(total==frames,'Observation length mismatch')
            if used:
                for k in keys: chunks[k].append(self._storage.append(page.view(pending[k],pending[k]+used)))
            for k in keys: self._signals[k]=SignalReader(self._storage,chunks[k],frames,size)
        finally:
            pending.clear();self._storage.release_page(page)
            close=getattr(blocks,'close',None)
            if close is not None: close()

    def add(self,key,values): return self.add_windows(key,(values,),len(values))

    def discard(self,key):
        require(not self._finished,'Signal store builder is finished')
        reader=self._signals.pop(key);reader._released=True
        for chunk in reader._chunks: self._storage.discard(chunk)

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
