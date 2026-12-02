"""Bounded durable observation fragments with independent, read-only verification."""
from dataclasses import dataclass,replace
from pathlib import Path
import json,os,shutil,math,tempfile
from hashlib import sha256
from types import MappingProxyType
from pyiv import Config,get_injector
import numpy as np
from .component_model import require,integer,identity
from .production_audio import file_hash
from .production_storage import package_path,package_lock,Publication,recover,write_json
from .signal_spool import SpoolOptions,SignalStoreBuilder
from .observation_plan_model import (ObservationPlanInputs,SnapshotRequirement,SampleRequirement,SampleFidelity,MetricRequirement,MetricKind,EvidenceDescriptor,SnapshotKind)
from .observation_planning import ObservationPlanningConfig,ObservationCompiler,ObservationCapabilityChecker,ObservationPlanningOptions
from .observation_codec import bounded_json,inputs_dict,inputs_from
from .observation_analysis import ObservationAnalysis,ObservationAnalysisOptions
from .observation_bundle_model import ObservationArtifact,ObservationFragment,FragmentReference,ObservationBundleIndex,ObservationProvenance


@dataclass(frozen=True)
class ObservationStoreOptions:
    block_frames: int=4096
    max_metadata_bytes: int=4*1024**2
    max_metadata_nodes: int=100000
    max_metadata_depth: int=64
    def __post_init__(self):
        for name in self.__dataclass_fields__:integer(getattr(self,name),1,2**32,name)


def _json_text(d):return json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False)
def _metadata(path,options,expected_hash=None):
    require(path.is_file(),'Observation metadata missing')
    with path.open('rb') as stream:raw=stream.read(options.max_metadata_bytes+1)
    require(len(raw)<=options.max_metadata_bytes,'Observation metadata exceeds byte bound')
    if expected_hash is not None:require(sha256(raw).hexdigest()==expected_hash,'Observation metadata changed/corrupt')
    return bounded_json(raw.decode('utf-8'),max_bytes=options.max_metadata_bytes,max_nodes=options.max_metadata_nodes,max_depth=options.max_metadata_depth)
def _snapshot(text,kind,options):
    data=bounded_json(text,max_bytes=options.max_metadata_bytes,max_nodes=options.max_metadata_nodes,max_depth=options.max_metadata_depth)
    require(isinstance(data,dict) and data.get('format')=='submediant.observation-snapshot' and type(data.get('version')) is int and data['version']==1 and data.get('kind')==kind.value and set(data)=={'format','version','kind','body'},'Unsupported observation snapshot schema')
    body=data['body'];require(isinstance(body,dict),'Snapshot body must be a data record')
    required={SnapshotKind.GRAPH:('graph',),SnapshotKind.PARAMETERS:('parameters',),SnapshotKind.EVENTS:('events','rate'),SnapshotKind.CONTROL_STATE:('initial','events','rate'),SnapshotKind.GEOMETRY:('scene',),SnapshotKind.ROUTING:('graph',),SnapshotKind.RECIPE:('graph','settings'),SnapshotKind.EDITORIAL:('title','credits','notes'),SnapshotKind.SUMMARY:('measurements',)}
    require(set(required.get(kind,()))<=set(body),'Snapshot lacks required semantic fields')
    if 'graph' in body:

        from .observation_snapshots import graph_from
        graph_from(body['graph'])
    stack=[body];records=0
    while stack:
        v=stack.pop();records+=1
        if isinstance(v,dict):stack.extend(v.values())
        elif isinstance(v,list):stack.extend(v)
    return data,max(1,records)
def snapshot_text(kind,body):return _json_text(dict(format='submediant.observation-snapshot',version=1,kind=kind.value,body=body))


def array_header(path,shape,options):
    require(path.is_file(),'Missing observation array')
    with path.open('rb') as stream:
        version=np.lib.format.read_magic(stream)
        require(version in ((1,0),(2,0)),'Unsupported observation array format')
        header=(np.lib.format.read_array_header_1_0 if version==(1,0) else np.lib.format.read_array_header_2_0)(stream,max_header_size=4096)
        actual,fortran,dtype=header;offset=stream.tell()
    require(actual==tuple(shape) and not fortran and dtype==np.dtype('<f8'),'Observation array shape/dtype mismatch')
    require(path.stat().st_size==offset+math.prod(shape)*8,'Observation array payload length mismatch')
    return offset


def copy_verified(source,destination,size,expected_hash):
    h=sha256()
    with source.open('rb') as src,destination.open('wb') as dst:
        remaining=size
        while remaining:
            block=src.read(min(65536,remaining));require(block,'Short observation copy')
            dst.write(block);h.update(block);remaining-=len(block)
        require(not src.read(1),'Observation grew during verified copy')
    require(h.hexdigest()==expected_hash,'Observation changed/corrupt during verified copy')


class BorrowedObservationSamples:
    """Synchronous read-only source; callers retain ownership until write returns."""
    def __init__(self,window,timeline,read):self.window,self.timeline,self._read=window,timeline,read
    def read(self,start,stop):
        require(self.window.start<=start<=stop<=self.window.stop,'Borrowed sample interval exceeds producer')
        a=np.asarray(self._read(start,stop))
        require(a.dtype==np.dtype('float64') and a.shape==(stop-start,len(self.window.channels)) and np.isfinite(a).all(),'Invalid borrowed observation samples')
        return a


class ObservationBundleService:
    implementation_id='submediant.observation-store-v1'
    def __init__(self,options: ObservationStoreOptions,planning: ObservationPlanningOptions,compiler: ObservationCompiler,checker: ObservationCapabilityChecker,spools: SpoolOptions,analysis: ObservationAnalysis):
        self.options,self.planning,self.compiler,self.checker,self.spools,self.analysis=options,planning,compiler,checker,spools,analysis
    def compile(self,inputs):
        require(isinstance(inputs,ObservationPlanInputs),'Expected authoritative plan inputs')
        return self.compiler.compile(inputs.brief,inputs.catalogue,inputs.baseline,inputs.views,render_mode=inputs.render_mode,acquisition_intent=inputs.acquisition_intent)
    def create(self,root,inputs,*,protected=()):
        root=Path(root);require(not root.exists() and not root.is_symlink(),'Observation bundle destination already exists')
        for source in protected:
            s=Path(source).resolve();r=root.resolve()
            require(not r.is_relative_to(s) and not s.is_relative_to(r),'Observation destination overlaps a protected input/parent')
        plan=self.compile(inputs)
        self._qualified(plan)
        existing=root.parent
        while not existing.exists():existing=existing.parent
        require(shutil.disk_usage(existing).free>=plan.costs.known_retained_bytes+plan.costs.known_temporary_bytes,'Insufficient disk for observation acquisition')
        data=_json_text(inputs_dict(inputs));bounded_json(data,max_bytes=self.options.max_metadata_bytes,max_nodes=self.options.max_metadata_nodes,max_depth=self.options.max_metadata_depth)
        require(len(data.encode())*16<=self.planning.max_working_bytes,'Plan decoding exceeds observational working bound')
        root.parent.mkdir(parents=True,exist_ok=True);root.mkdir()
        try:
            (root/'observation.json').write_text(data)
            index=ObservationBundleIndex(plan.acquisition_id,file_hash(root/'observation.json'))
            write_json(root/'manifest.json',index.to_dict())
        except BaseException:shutil.rmtree(root);raise
        return plan
    def _qualified(self,plan):
        require(self.planning.max_offers<=8192,'Observation store output profile exceeds qualified bound')
        for offer in plan.acquisitions:
            data=offer.data
            require(not isinstance(data,SnapshotRequirement) or data.schema_version==1,'Unsupported observation snapshot schema')
            require(not isinstance(data,SampleRequirement) or data.fidelity is SampleFidelity.FLOAT64,'Observation persistence currently qualifies float64 only')
            require(not isinstance(data,MetricRequirement) or data.method_version==1 and data.kind in (MetricKind.LEVELS,MetricKind.SPECTRUM,MetricKind.CORRELATION),'Unsupported acquired metric profile')

    def _open(self,root):
        index=ObservationBundleIndex.from_dict(_metadata(package_path(root,'manifest.json'),self.options))
        path=package_path(root,'observation.json');require(path.is_file(),'Observation plan missing')
        require(path.stat().st_size*16<=self.planning.max_working_bytes,'Plan decoding exceeds observational working bound')
        inputs=inputs_from(_metadata(path,self.options,index.plan_hash));plan=self.compile(inputs)
        self._qualified(plan)
        require(plan.acquisition_id==index.plan_id,'Unsupported/changed observation compiler or acquisition identity')
        require(len(index.fragments)<=self.planning.max_stages and len(index.observations)<=self.planning.max_offers,'Observation index exceeds inventory bound')
        return inputs,plan,index
    def _fragments(self,root,plan,index,*,payloads=True):
        stages={s.stage.id:s for s in plan.catalogue.stages};lineages=dict(plan.catalogue.lineage_ids);offers={a.id:a for a in plan.acquisitions};fragments={};artifacts={}
        for ref in index.fragments:
            path=package_path(root,ref.path)
            require(path.stat().st_size*16<=self.planning.max_working_bytes,'Fragment metadata exceeds working bound')
            fragment=ObservationFragment.from_dict(_metadata(path,self.options,ref.sha256))
            require(fragment.identity==ref.fragment_id and fragment.producer.stage.id==ref.stage_id,'Observation fragment identity mismatch')
            expected=stages.get(ref.stage_id)
            require(expected is not None and expected.lineage==fragment.producer.lineage and lineages[ref.stage_id]==fragment.lineage_id,'Stale observation producer/branch/parent lineage')
            for artifact in fragment.artifacts:
                offer=offers.get(artifact.acquisition_id)
                require(offer is not None and identity(offer)==artifact.spec_id and offer.subject.stage==fragment.producer.stage,'Stale observation acquisition/subject')
                require(artifact.acquisition_id not in artifacts,'Conflicting observation acquisitions')
                require(artifact.bytes<=offer.payload_bytes+self.planning.artifact_overhead_bytes and artifact.records<=offer.records,'Observation artifact exceeds acquisition bound')
                if payloads:self._verify_artifact(root,artifact,offer)
                artifacts[artifact.acquisition_id]=artifact
            fragments[ref.stage_id]=fragment
        for fragment in fragments.values():
            require(all(id in fragments and fragments[id].identity==hash for id,hash in fragment.parents),'Missing/stale observation parent fragment')
        require(tuple(sorted(artifacts.values(),key=lambda a:a.acquisition_id))==tuple(sorted(index.observations,key=lambda a:a.acquisition_id)),'Root and fragment inventories disagree')
        return fragments,artifacts
    def _verify_artifact(self,root,a,offer):
        path=package_path(root,a.path)
        require(path.is_file() and path.stat().st_size==a.bytes,'Observation payload missing/size mismatch')
        require(a.bytes<=self.planning.max_temporary_bytes,'Observation verification exceeds temporary bound')
        with tempfile.TemporaryDirectory(prefix='observation-verify-',dir=self.spools.directory) as temporary:
            private=Path(temporary)/'verified'
            copy_verified(path,private,a.bytes,a.sha256)
            self._validate_private(private,a,offer)
    def _validate_private(self,path,a,offer):
        if isinstance(offer.data,SnapshotRequirement):
            require(a.encoding=='json-v1' and a.bytes<=self.options.max_metadata_bytes and a.bytes*16<=self.planning.max_working_bytes,'Snapshot decoding exceeds bound')
            with path.open('rb') as f:raw=f.read(a.bytes+1)
            require(len(raw)==a.bytes,'Snapshot private size mismatch')
            _,count=_snapshot(raw.decode('utf-8'),offer.data.kind,self.options);require(count==a.records,'Snapshot record count mismatch')
        else:
            require(a.encoding=='float64-npy-v1','Unsupported sample observation encoding')
            shape=(offer.data.window.frames,len(offer.data.window.channels)) if isinstance(offer.data,SampleRequirement) else metric_shape(offer.data)
            require(a.shape==shape and a.records==offer.records,'Observation shape/record mismatch');array_header(path,shape,self.options)
            values=np.load(path,mmap_mode='r',allow_pickle=False)
            try:
                for start in range(0,len(values),self.options.block_frames):require(np.isfinite(values[start:start+self.options.block_frames]).all(),'Nonfinite observation payload')
                if isinstance(offer.data,MetricRequirement):
                    from .observation_analysis import validate_metric
                    validate_metric(offer.data,values,self.options.block_frames)
            finally:values._mmap.close()
    def append(self,root,stage_id,*,snapshots=(),signals=(),metrics=(),execution_id,audio_hash,provenance=ObservationProvenance.DECLARED):
        """Publish one completed fragment. Failure preserves prior commits/audio."""
        root=Path(root)
        with package_lock(root):
            _,plan,index=self._open(root);recover(root,index,max_outputs=self.planning.max_offers+1)
            fragments,_=self._fragments(root,plan,index)
            require(stage_id not in fragments,'Observation stage already sealed')
            stage=next((s for s in plan.catalogue.stages if s.stage.id==stage_id),None)
            require(stage is not None and plan.stage_acquisition_planned(stage_id),'Pending/unselected observation stage cannot publish')
            require(all(p.id in fragments for p in stage.parents),'Stage parents have not published observations')
            wanted=tuple(a for a in plan.acquisitions if a.subject.stage.id==stage_id)
            require(wanted,'Stage has no selected observations')
            payloads={**dict(snapshots),**dict(signals),**dict(metrics)}
            require(len(payloads)==len(snapshots)+len(signals)+len(metrics) and set(payloads)=={a.id for a in wanted},'Stage observation inventory missing/duplicated/unexpected')
            publication=Publication(root,ObservationBundleIndex.from_dict,max_outputs=self.planning.max_offers+1);committed=index
            try:
                records=[]
                for offer in wanted:
                    path=publication.stage/(offer.id+('.json' if isinstance(offer.data,SnapshotRequirement) else '.npy'))
                    if isinstance(offer.data,SnapshotRequirement):
                        text=payloads[offer.id];_,count=_snapshot(text,offer.data.kind,self.options)
                        require(len(text.encode())<=offer.snapshot_bytes and count<=offer.snapshot_records,'Snapshot producer exceeded declared limit')
                        path.write_text(text);shape=();encoding='json-v1'
                    elif isinstance(offer.data,SampleRequirement):
                        require(offer.data.fidelity is SampleFidelity.FLOAT64,'V2 observation writer currently qualifies float64 only')
                        source=payloads[offer.id];require(isinstance(source,BorrowedObservationSamples) and source.window.contains(offer.data.window) and source.timeline==offer.timeline,'Sample producer clock/layout/timeline mismatch')
                        w=offer.data.window;shape=(w.frames,len(w.channels));count=w.frames;encoding='float64-npy-v1'
                        target=np.lib.format.open_memmap(path,mode='w+',dtype='<f8',shape=shape)
                        try:
                            for start in range(0,w.frames,self.options.block_frames):
                                stop=min(w.frames,start+self.options.block_frames);target[start:stop]=source.read(w.start+start,w.start+stop)
                            target.flush()
                        finally:target._mmap.close()
                    else:
                        values=payloads[offer.id];shape=metric_shape(offer.data);count=offer.records;encoding='float64-npy-v1'
                        require(isinstance(values,np.ndarray) and values.dtype==np.dtype('float64') and values.shape==shape and np.isfinite(values).all(),'Invalid acquired metric array')
                        from .observation_analysis import validate_metric
                        validate_metric(offer.data,values,self.options.block_frames)
                        np.save(path,values,allow_pickle=False)
                    sha=file_hash(path);relative='artifacts/data/'+sha+path.suffix
                    a=ObservationArtifact(offer.id,identity(offer),relative,sha,path.stat().st_size,count,shape,encoding)
                    require(a.bytes<=offer.payload_bytes+self.planning.artifact_overhead_bytes,'Observation encoding exceeds planned bound')
                    existing=package_path(root,relative)
                    if existing.exists():require(file_hash(existing)==sha,'Existing immutable observation is corrupt')
                    else:publication.publish_file(path,relative)
                    records.append(a)
                fragment=ObservationFragment(replace(stage,pending=False),dict(plan.catalogue.lineage_ids)[stage_id],tuple((p.id,fragments[p.id].identity) for p in stage.parents),execution_id,audio_hash,tuple(records),provenance)
                path=publication.stage/'fragment.json';write_json(path,fragment.to_dict());sha=file_hash(path);relative='artifacts/fragments/'+fragment.identity+'.json'
                publication.publish_file(path,relative)
                ref=FragmentReference(stage_id,fragment.identity,relative,sha)
                new=ObservationBundleIndex(index.plan_id,index.plan_hash,(*index.fragments,ref),(*index.observations,*records))
                publication.commit(new);committed=new;return fragment
            finally:publication.finish(committed)
    def import_stage(self,root,source,stage_id):
        """Copy verified durable evidence; never mutate or delete its parent bundle."""
        root,source=Path(root),Path(source)
        require(not root.resolve().is_relative_to(source.resolve()) and not source.resolve().is_relative_to(root.resolve()),'Observation bundles must not overlap')
        with self.open(source) as reader,package_lock(root):
            _,plan,index=self._open(root);recover(root,index,max_outputs=self.planning.max_offers+1)
            existing,_=self._fragments(root,plan,index)
            require(stage_id in reader.fragments and stage_id not in existing,'Missing/already selected imported stage')
            fragment=reader.fragments[stage_id];expected=next((s for s in plan.catalogue.stages if s.stage.id==stage_id),None)
            require(expected is not None and expected.lineage==fragment.producer.lineage and dict(plan.catalogue.lineage_ids)[stage_id]==fragment.lineage_id,'Imported stage has incompatible lineage')
            require(all(p in existing and existing[p].identity==id for p,id in fragment.parents),'Imported parent fragment mismatch')
            selected={a.id:a for a in plan.acquisitions}
            require({a.acquisition_id for a in fragment.artifacts}=={a.id for a in plan.acquisitions if a.subject.stage.id==stage_id},'Imported fragment has incomplete/different stage acquisition coverage')
            require(all(a.acquisition_id in selected and identity(selected[a.acquisition_id])==a.spec_id for a in fragment.artifacts),'Imported fragment exceeds selected acquisition scope')
            publication=Publication(root,ObservationBundleIndex.from_dict,max_outputs=self.planning.max_offers+1)
            try:
                old_ref=next(r for r in reader.index.fragments if r.stage_id==stage_id)
                seen=set()
                for ordinal,item in enumerate((*fragment.artifacts,old_ref)):
                    if item.path in seen:continue
                    seen.add(item.path)
                    destination=package_path(root,item.path)
                    if destination.exists():
                        require(file_hash(destination)==item.sha256,'Conflicting imported content');continue
                    original=package_path(source,item.path);target=publication.stage/('import-'+str(ordinal))
                    size=item.bytes if isinstance(item,ObservationArtifact) else original.stat().st_size
                    require(size<=self.options.max_metadata_bytes or isinstance(item,ObservationArtifact),'Imported metadata exceeds bound')
                    copy_verified(original,target,size,item.sha256)
                    destination=package_path(root,item.path)
                    if destination.exists():require(file_hash(destination)==item.sha256,'Conflicting imported content')
                    else:publication.publish_file(target,item.path)
                new=ObservationBundleIndex(index.plan_id,index.plan_hash,(*index.fragments,old_ref),(*index.observations,*fragment.artifacts))
                publication.commit(new);return fragment
            finally:publication.finish(index)

    def open(self,root):
        inputs,plan,index=self._open(root)
        known=sum(a.bytes for a in index.observations)
        require(known*2<=self.planning.max_temporary_bytes,'Observation reopen exceeds temporary budget')
        require(known<=self.planning.max_retained_bytes,'Observation inventory exceeds retained byte budget')
        fragments,artifacts=self._fragments(root,plan,index,payloads=False)
        require(known*2<=self.planning.max_temporary_bytes,'Observation reopen exceeds temporary budget')
        snapshots={};descriptors=[]
        with SignalStoreBuilder(self.spools) as writer:
            for fragment in fragments.values():
                for a in fragment.artifacts:
                    offer=next(o for o in plan.catalogue.offers if o.id==a.acquisition_id)
                    descriptors.append(EvidenceDescriptor(offer,fragment.producer,a.sha256,a.bytes,a.records,fragment.lineage_id))
                    path=package_path(root,a.path)
                    if isinstance(offer.data,SnapshotRequirement):
                        # Verified immutable bytes are copied before caller access.
                        dest=writer.directory/(a.sha256+'.json');copy_verified(path,dest,a.bytes,a.sha256);self._validate_private(dest,a,offer);snapshots[a.acquisition_id]=dest
                    else:
                        private=writer.directory/('verified-'+a.sha256+'.npy')
                        copy_verified(path,private,a.bytes,a.sha256)
                        self._validate_private(private,a,offer)
                        values=np.load(private,mmap_mode='r',allow_pickle=False)
                        try:
                            # Rehash after copying before accepting the private snapshot.
                            for channel in range(a.shape[1]):
                                writer.add_windows((a.acquisition_id,channel),(np.array(values[s:min(s+self.options.block_frames,len(values)),channel],dtype=np.float64) for s in range(0,len(values),self.options.block_frames)),a.shape[0])
                        finally:values._mmap.close();private.unlink()
            store=writer.finish()
        try:report=self.checker.check(plan,tuple(descriptors))
        except BaseException:store.close();raise
        return ObservationBundleReader(self,Path(root),inputs,plan,index,fragments,tuple(descriptors),store,snapshots,report)


def metric_shape(d):
    channels=sum(len(i.window.channels) for i in d.inputs)
    if d.kind is MetricKind.SPECTRUM:return (d.resolution//2+1,channels)
    bins=(d.window.frames+d.resolution-1)//d.resolution
    return (bins,6 if d.kind is MetricKind.CORRELATION else 1+3*channels)


class ObservationBundleReader:
    def __init__(self,service,path,inputs,plan,index,fragments,descriptors,store,snapshots,report):
        self.service,self.path,self.inputs,self.plan,self.index=service,path,inputs,plan,index
        self.fragments=MappingProxyType(fragments);self.descriptors=descriptors;self._store,self._snapshots=store,snapshots
        self.logical_report=report
    def check(self):len(self._store)
    @property
    def bytes_verified(self):self.check();return True
    @property
    def qualified_producers(self):
        self.check();return all(f.provenance is not ObservationProvenance.DECLARED for f in self.fragments.values())
    def snapshot(self,id):
        self.check();path=self._snapshots[id];offer=next(o for o in self.plan.catalogue.offers if o.id==id)
        return _snapshot(path.read_text(),offer.data.kind,self.service.options)[0]['body']
    def read(self,id,start,stop):
        self.check();a=next(a for a in self.index.observations if a.acquisition_id==id)
        require(len(a.shape)==2,'Snapshot is not an array observation')
        require(type(start) is int and type(stop) is int and 0<=start<=stop<=a.shape[0],'Invalid observation read interval')
        require((stop-start)*a.shape[1]*8<=self.service.planning.max_working_bytes,'Observation read exceeds working bound')
        values=np.column_stack(tuple(self._store[(id,c)].read_slice(start,stop) for c in range(a.shape[1])))
        return np.frombuffer(values.tobytes(),dtype='<f8').reshape(values.shape)
    def analyse(self,need):return self.service.analysis.analyse(self,need)
    @property
    def observation_data_ready(self):
        self.check();return self.bytes_verified and self.qualified_producers and self.logical_report.described_production_covered
    def close(self):self._store.close()
    def __enter__(self):self.check();return self
    def __exit__(self,*args):self.close()


class ObservationBundleConfig(ObservationPlanningConfig):
    def get_store_options(self):return ObservationStoreOptions()
    def get_spool_options(self):return SpoolOptions()
    def get_bundle_service_class(self):return ObservationBundleService
    def get_analysis_options(self):return ObservationAnalysisOptions()
    def get_analysis_class(self):return ObservationAnalysis
    def configure(self):
        super().configure();self.register_instance(ObservationStoreOptions,self.get_store_options());self.register_instance(SpoolOptions,self.get_spool_options())
        self.register_instance(ObservationAnalysisOptions,self.get_analysis_options());self.register(ObservationAnalysis,self.get_analysis_class(),singleton=True)
        self.register(ObservationBundleService,self.get_bundle_service_class(),singleton=True)


class ObservationBundle:
    def __init__(self,path,config_type=ObservationBundleConfig):self.path,self.config_type=Path(path),config_type
    def _service(self):return get_injector(self.config_type()).inject(ObservationBundleService)
    def create(self,inputs,*,protected=()):return self._service().create(self.path,inputs,protected=protected)
    def append(self,stage_id,**data):return self._service().append(self.path,stage_id,**data)
    def open(self):return self._service().open(self.path)
    def import_stage(self,source,stage_id):return self._service().import_stage(self.path,source,stage_id)
