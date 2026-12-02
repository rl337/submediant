"""Qualified float64 observation analysis and disposable, hash-bound derived cache.

Correlation stores centered sufficient statistics (n,means,M2s,covariance sum).
Spectrum is periodic-Hann, one-sided mean-square power per FFT bin, not PSD/Hz.
"""
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
import json,math,os,re,shutil,tempfile
import numpy as np
from .component_model import require,integer,identity
from .production_audio import file_hash
from .production_storage import package_path,package_lock
from .observation_plan_model import SampleRequirement,MetricRequirement,MetricKind
from .observation_planning import ObservationPlanningOptions,ObservationDerivations,DerivationRule
from .observation_codec import requirement_dict,acquisition_dict,bounded_json


@dataclass(frozen=True)
class ObservationAnalysisOptions:
    cache_directory: Path|None=None
    memory_cache_bytes: int=16*1024**2
    def __post_init__(self):
        require(self.cache_directory is None or isinstance(self.cache_directory,Path),'Cache directory must be a Path')
        integer(self.memory_cache_bytes,1,1024**3,'analysis cache memory')


def metric_shape(d):
    channels=sum(len(s.window.channels) for s in d.inputs)
    if d.kind is MetricKind.SPECTRUM:return (d.resolution//2+1,channels)
    return ((d.window.frames+d.resolution-1)//d.resolution,6 if d.kind is MetricKind.CORRELATION else 1+channels*3)


def validate_metric(d,values,block_frames=4096):
    require(d.method_version==1 and d.kind in (MetricKind.LEVELS,MetricKind.SPECTRUM,MetricKind.CORRELATION) and values.shape==metric_shape(d),'Unsupported metric result profile')
    channels=sum(len(i.window.channels) for i in d.inputs)
    for start in range(0,len(values),block_frames):
        a=np.asarray(values[start:start+block_frames]);require(np.isfinite(a).all(),'Nonfinite metric sufficient statistics')
        if d.kind is MetricKind.SPECTRUM:require(np.min(a,initial=0)>=0,'Negative spectrum power');continue
        expected=np.minimum(d.resolution,d.window.frames-np.arange(start,start+len(a))*d.resolution)
        require(np.array_equal(a[:,0],expected),'Metric counts do not cover exact bins')
        if d.kind is MetricKind.CORRELATION:
            require(np.all(a[:,3:5]>=0),'Negative centered variance')
            require(np.all(a[a[:,0]==1,3:]==0),'Singleton correlation has nonzero centered statistics')
            require(np.all(np.abs(a[:,5])<=np.sqrt(a[:,3])*np.sqrt(a[:,4])*(1+1e-10)+1e-12),'Invalid paired covariance')
        else:
            minimum,maximum,power=a[:,1:1+channels],a[:,1+channels:1+channels*2],a[:,1+channels*2:]
            require(np.all(minimum<=maximum) and np.all(power>=0),'Invalid level sufficient statistics')
            require(np.all(power<=np.maximum(np.abs(minimum),np.abs(maximum))**2*(1+1e-10)+1e-20),'Level power exceeds sample peak')
            lower=np.where(minimum>0,minimum**2,np.where(maximum<0,maximum**2,0))
            require(np.all(power+1e-20>=lower*(1-1e-10)),'Level power contradicts sample range')
            singleton=a[:,0]==1
            require(np.all(minimum[singleton]==maximum[singleton]),'Singleton level extrema differ')


def _small_json(path):
    with path.open('rb') as stream:raw=stream.read(4097)
    require(len(raw)<=4096,'Derived metadata exceeds bound')
    return bounded_json(raw.decode('utf-8'),max_bytes=4096,max_nodes=100)


def _corr_merge(a,b):
    if not a[0]:return b.copy()
    if not b[0]:return a.copy()
    n=a[0]+b[0];delta=b[1:3]-a[1:3];weight=a[0]*b[0]/n
    return np.array((n,*(a[1:3]+delta*b[0]/n),a[3]+b[3]+delta[0]**2*weight,a[4]+b[4]+delta[1]**2*weight,a[5]+b[5]+delta[0]*delta[1]*weight),dtype=np.float64)


@dataclass(frozen=True)
class ObservationMetricResult:
    key: str
    requirement: MetricRequirement
    values: np.ndarray
    cache_hit: bool
    def correlations(self):
        require(self.requirement.kind is MetricKind.CORRELATION,'Not a correlation result')
        return tuple(float(np.clip(row[5]/math.sqrt(row[3])/math.sqrt(row[4]),-1,1)) if row[3]>0 and row[4]>0 else None for row in self.values)


class ObservationAnalysis:
    implementation_id='submediant.observation-numerics-v1'
    def __init__(self,options: ObservationAnalysisOptions,planning: ObservationPlanningOptions,derivations: ObservationDerivations):
        self.options,self.planning,self.derivations=options,planning,derivations
        self._memory=OrderedDict();self._memory_bytes=0
    def _cache_root(self,reader):
        root=self.options.cache_directory
        if root is None:return None
        a=root.resolve();b=reader.path.resolve()
        require(not a.is_relative_to(b) and not b.is_relative_to(a),'Derived cache overlaps durable observations')
        require(not root.is_symlink(),'Cache root must be a real directory');root.mkdir(parents=True,exist_ok=True)
        marker=package_path(root,'cache.json')
        if not marker.exists():
            require(not any(root.iterdir()),'Refusing a non-cache directory')
            marker.write_text(json.dumps(dict(format='submediant.observation-derived-cache',version=1,lifecycle='disposable')))
        meta=_small_json(marker)
        require(meta==dict(format='submediant.observation-derived-cache',version=1,lifecycle='disposable'),'Unsupported cache ownership/version')
        return root
    def clean_cache(self):
        root=self.options.cache_directory
        if root is None or not root.exists():return 0
        # Validate ownership without any durable-root locator or deletion authority.
        require(not root.is_symlink(),'Cache root symlink')
        marker=package_path(root,'cache.json');meta=_small_json(marker)
        require(meta==dict(format='submediant.observation-derived-cache',version=1,lifecycle='disposable'),'Not an owned derived cache')
        count=0
        with package_lock(root):
            for entry in root.iterdir():
                if not re.fullmatch('[a-f0-9]{64}',entry.name):continue
                require(entry.is_dir() and not entry.is_symlink(),'Invalid cache entry')
                require({p.name for p in entry.iterdir()}<= {'data.npy','result.json'},'Unknown file in cache entry')
                for name in ('data.npy','result.json'):
                    p=package_path(root,entry.name+'/'+name)
                    if p.exists():require(p.is_file(),'Invalid cache file');p.unlink()
                entry.rmdir();count+=1
        self._memory.clear();self._memory_bytes=0
        return count
    def _cached(self,reader,root,key,need,shape):
        if root is None or not (root/key).exists():return None
        from .observation_bundle import copy_verified,array_header
        with package_lock(root):
            path=package_path(root,key+'/result.json')
            require(path.is_file() and path.stat().st_size<=4096,'Corrupt derived cache; clean cache explicitly')
            meta=_small_json(path)
            require(set(meta)=={'format','version','key','sha256','bytes','shape','lifecycle'} and meta['format']=='submediant.observation-analysis' and meta['version']==1 and meta['key']==key and meta['lifecycle']=='disposable' and meta['shape']==list(shape),'Unsupported/corrupt derived result')
            limit=math.prod(shape)*8+4096;require(type(meta['bytes']) is int and 1<=meta['bytes']<=limit,'Cache payload exceeds output bound')
            with tempfile.TemporaryDirectory(prefix='analysis-read-',dir=reader._store.directory if hasattr(reader._store,'directory') else None) as tmp:
                private=Path(tmp)/'data.npy';copy_verified(package_path(root,key+'/data.npy'),private,meta['bytes'],meta['sha256']);array_header(private,shape,None)
                a=np.load(private,mmap_mode='r',allow_pickle=False)
                try:values=np.array(a,dtype=np.float64)
                finally:a._mmap.close()
        validate_metric(need,values);return values
    def _save(self,root,key,values):
        if root is None:return
        with package_lock(root):
            if (root/key).exists():return
            with tempfile.TemporaryDirectory(prefix='.analysis-',dir=root) as tmp:
                stage=Path(tmp);path=stage/'data.npy';np.save(path,values,allow_pickle=False)
                meta=dict(format='submediant.observation-analysis',version=1,key=key,sha256=file_hash(path),bytes=path.stat().st_size,shape=list(values.shape),lifecycle='disposable')
                (stage/'result.json').write_text(json.dumps(meta,allow_nan=False))
                # Copy each file into a reserved new entry; no existing data overwritten.
                target=root/key;target.mkdir()
                try:os.replace(path,target/'data.npy');os.replace(stage/'result.json',target/'result.json')
                except BaseException:shutil.rmtree(target);raise
    def analyse(self,reader,need):
        reader.check();require(isinstance(need,MetricRequirement) and need.method_version==1 and need.kind in (MetricKind.LEVELS,MetricKind.SPECTRUM,MetricKind.CORRELATION),'Unsupported qualified observation analysis')
        offers=tuple(d.acquisition for d in reader.descriptors);match=self.derivations.choose(need,offers)
        require(match is not None,'Insufficient retained evidence/precision for observation analysis')
        selected=tuple(next(a for a in offers if a.id==id) for id in match.acquisitions)
        shape=metric_shape(need);output=math.prod(shape)*8;visits=sum(i.window.frames*len(i.window.channels) for i in need.inputs)
        working=output*4+(visits*8*8 if need.kind is MetricKind.SPECTRUM else min(visits,need.resolution*sum(len(i.window.channels) for i in need.inputs))*8*6)
        require(working<=self.planning.max_working_bytes and visits<=self.planning.max_analysis_sample_visits,'Analysis working/work budget exceeded')
        hashes={d.acquisition.id:d.content_hash for d in reader.descriptors}
        key=identity((self.implementation_id,np.__version__,requirement_dict(need),tuple((acquisition_dict(a),hashes[a.id]) for a in selected)))
        if key in self._memory:
            value=self._memory.pop(key);self._memory[key]=value
            return ObservationMetricResult(key,need,value,True)
        root=self._cache_root(reader);values=self._cached(reader,root,key,need,shape)
        cached=values is not None
        if values is None:
            values=self._compute(reader,need,selected,match.rule)
            validate_metric(need,values);self._save(root,key,values)
        frozen=np.frombuffer(values.tobytes(),dtype='<f8').reshape(values.shape)
        if frozen.nbytes<=self.options.memory_cache_bytes:
            while self._memory and self._memory_bytes+frozen.nbytes>self.options.memory_cache_bytes:
                _,old=self._memory.popitem(last=False);self._memory_bytes-=old.nbytes
            self._memory[key]=frozen;self._memory_bytes+=frozen.nbytes
        return ObservationMetricResult(key,need,frozen,cached)
    def _compute(self,reader,need,selected,rule):
        shape=metric_shape(need)
        if rule is None:
            a=selected[0];return reader.read(a.id,0,metric_shape(a.data)[0])
        result=np.empty(shape,dtype=np.float64)
        if rule is DerivationRule.WHOLE_BINS:
            source=selected[0];data=source.data;first=(need.window.start-data.window.start)//data.resolution
            for row,start in enumerate(range(need.window.start,need.window.stop,need.resolution)):
                stop=min(need.window.stop,start+need.resolution)
                left=(start-data.window.start)//data.resolution;right=(stop-data.window.start+data.resolution-1)//data.resolution
                bins=reader.read(source.id,left,right)
                if need.kind is MetricKind.CORRELATION:
                    merged=np.zeros(6)
                    for b in bins:merged=_corr_merge(merged,b)
                    result[row]=merged
                else:
                    channels=sum(len(i.window.channels) for i in need.inputs);n=float(np.sum(bins[:,0]));minimum=np.min(bins[:,1:1+channels],axis=0);maximum=np.max(bins[:,1+channels:1+2*channels],axis=0)
                    power=np.sum(bins[:,1+2*channels:]*bins[:,0,None],axis=0)/n
                    result[row]=np.r_[n,minimum,maximum,power]
            return result
        def samples(start,stop):
            blocks=[]
            for sample in need.inputs:
                offer=next(a for a in selected if isinstance(a.data,SampleRequirement) and a.data.subject==sample.subject and a.data.window.contains(sample.window))
                values=reader.read(offer.id,start-offer.data.window.start,stop-offer.data.window.start)
                require(np.max(np.abs(values),initial=0)<=1e100,'Samples outside qualified observation-analysis range')
                blocks.append(values)
            return np.column_stack(blocks)
        if need.kind is MetricKind.SPECTRUM:
            x=samples(need.window.start,need.window.stop);n=len(x);w=.5-.5*np.cos(2*np.pi*np.arange(n)/n)
            power=np.abs(np.fft.rfft(x*w[:,None],axis=0))**2/(n*np.sum(w*w))
            power[1:-1]*=2
            return power
        for row,start in enumerate(range(need.window.start,need.window.stop,need.resolution)):
            stop=min(need.window.stop,start+need.resolution);x=samples(start,stop);n=len(x)
            if need.kind is MetricKind.CORRELATION:
                mean=np.mean(x,axis=0);centered=x-mean
                result[row]=np.r_[n,mean,np.sum(centered*centered,axis=0),np.sum(centered[:,0]*centered[:,1])]
            else:result[row]=np.r_[n,np.min(x,axis=0),np.max(x,axis=0),np.mean(x*x,axis=0)]
        return result
