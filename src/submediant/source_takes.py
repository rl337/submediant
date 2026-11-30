"""Persist one real performance, then reopen exact stems and panel observations."""
from dataclasses import dataclass,replace
from pathlib import Path
import math
import os
import shutil
import tempfile
import wave
import numpy as np
from pyiv import Config,get_injector
from .component_model import RATE,SignalRef,require,integer,identity,canonical
from .equipment_model import EquipmentStudioDefinition,Endpoint,RoomDefinition
from .equipment_studio import EquipmentStudio,EquipmentStudioConfig
from .performance_model import MusicalSong,PerformanceBinding
from .performance_spool import SpooledPerformanceResult
from .signal_spool import SignalStoreBuilder,SpoolOptions
from .production_model import InputSnapshot
from .production_audio import file_hash,runtime_identity
from .production_storage import package_path,package_lock,read_json,write_json,Publication,recover
from .source_take_model import StemRole,SourceStem,TakeObservation,SourceTakeRecipe,TakeArtifact,SourceTakeManifest


@dataclass(frozen=True)
class TakeRetentionOptions:
    """Owning disk budgets, including full samples and transient spool copies."""
    max_retained_bytes: int=8*1024**3
    max_temporary_bytes: int=32*1024**3
    block_frames: int=4096
    def __post_init__(self):
        integer(self.max_retained_bytes,1,64*1024**3,'retained take byte budget')
        integer(self.max_temporary_bytes,1,128*1024**3,'temporary take byte budget')
        integer(self.block_frames,1,65536,'take copy block')


class SourceTakeService:
    implementation_id='submediant.full-fidelity-source-take-v1'
    def __init__(self,options: TakeRetentionOptions,spools: SpoolOptions):self.options,self.spools=options,spools
    def get_equipment_config(self):return EquipmentStudioConfig
    def _prepare(self,paths,direct_inputs):
        studio=EquipmentStudioDefinition.load(paths['studio']);song=MusicalSong.load(paths['song']);binding=PerformanceBinding.load(paths['binding'])
        from .recording_model import RecordingStudioDefinition
        from .microphone_model import MicrophoneDefinition
        from .room_capture_model import RoomMicrophoneDefinition
        supported={'simple-electric-guitar','cedar-electric-guitar','solid-wood-bass','rock-drum-kit','guitar-amp','bass-amp',
            'amplifier','cabinet','microphone','room-microphone','stereo-mixer'}
        require(isinstance(studio,RecordingStudioDefinition) and all(d.KIND in supported for d in studio.devices),'Unsupported source-take equipment profile')
        session=EquipmentStudio(studio,self.get_equipment_config()).session(song,binding);plan=session.plan
        require(song.sample_rate==RATE,'This source execution is qualified at24k; native48k requires a qualified runtime')
        roots={p.definition.id:p for p in plan.devices};stems=[]
        requests=tuple((StemRole.EMITTER,SignalRef((e.source.device,),e.source.port)) for e in studio.emitters)+tuple((StemRole.DI,ref) for ref in direct_inputs)
        for role,ref in requests:
            require(ref in plan.signals,'Unresolved retained source reference')
            ancestors={ref.path[0]}
            while True:
                expanded=ancestors|{c.source.device for c in studio.routing if c.target.device in ancestors}
                if expanded==ancestors:break
                ancestors=expanded
            require(not any(isinstance(roots[id_].definition,(MicrophoneDefinition,RoomMicrophoneDefinition,RoomDefinition)) for id_ in ancestors),
                'Emitter/DI sources cannot contain capture-room or microphone feedback')
            producer=roots[ref.path[0]]
            meaning=('Acoustic emission after authored source processing' if role is StemRole.EMITTER else 'Electrical direct input before acoustic capture')
            stems.append(SourceStem(role.value+'-'+identity(ref)[:24],role,ref,producer.output_frames,RATE,
                producer.output_frames-song.duration_frames,0,meaning))
        visible={ref for p in plan.layout.placements for ref in p.element.signal_refs}
        observations=[];offset=0
        for ref in sorted(visible,key=lambda r:(r.path,r.port)):
            frames=roots[ref.path[0]].output_frames
            observations.append(TakeObservation(ref,offset,frames,RATE));offset+=frames
        implementations=session.renderer.factories.implementation_ids(tuple(p.definition for p in plan.devices))
        execution_id=identity((self.implementation_id,session.renderer.implementation_id,session.renderer.parameters.implementation_id,
            implementations,plan.interpretation_identity,plan.signals,session.renderer.spooler.blocks.frames))
        return session,tuple(stems),tuple(observations),execution_id
    def _budget(self,session,stems,observations,root,*,view_only=False):
        observation_bytes=sum(o.frames*8 for o in observations)
        monitor_bytes=session.plan.output_frames*len(session.plan.master_ports)*2+256
        retained=sum(s.frames*8+256 for s in stems)+observation_bytes+256+monitor_bytes
        require(retained<=self.options.max_retained_bytes,'Take exceeds retained byte budget')
        # A block-sized page may reserve filesystem space beyond its payload.
        pages=sum(math.ceil(o.frames/min(self.spools.chunk_samples,self.spools.cache_samples)) for o in observations)
        temporary=observation_bytes+pages*4096+monitor_bytes
        if not view_only:
            signal_bytes=sum(next(p.output_frames for p in session.plan.devices if p.definition.id==ref.path[0])*8 for ref in session.plan.signals)
            routing_bytes=sum(p.output_frames*8*(len(p.inputs)+sum(len(c.connections) for _,c in p.definition.component.walk())) for p in session.plan.devices)
            temporary+=retained+signal_bytes+routing_bytes
        require(temporary<=self.options.max_temporary_bytes,'Take exceeds temporary spool byte budget')
        # Package artifacts, rendering spools and reopened-view copies may use
        # different volumes. Check every actual location before any execution.
        locations={Path(root),Path(self.spools.directory or tempfile.gettempdir())}
        if not view_only:locations.add(Path(session.renderer.spooler.options.directory or tempfile.gettempdir()))
        for location in locations:
            require(shutil.disk_usage(location).free>=temporary,'Insufficient temporary disk space for complete take retention: '+str(location))
    def initialize(self,root,id,song,studio,binding,direct_inputs):
        root=Path(root).absolute();require(not root.exists() and not root.is_symlink(),'Source-take destination already exists')
        require(isinstance(direct_inputs,(tuple,list)) and len(direct_inputs)<=24 and all(isinstance(e,Endpoint) for e in direct_inputs),'Expected explicit DI endpoints')
        root.parent.mkdir(parents=True,exist_ok=True);temporary=Path(tempfile.mkdtemp(prefix='.take-init-',dir=root.parent))
        try:
            (temporary/'inputs').mkdir();snapshots=[];paths={}
            for role,source in (('song',song),('studio',studio),('binding',binding)):
                require(Path(source).is_file() and Path(source).stat().st_size<=4_000_000,'Take input exceeds metadata budget')
                path=temporary/'inputs'/(role+'.json');shutil.copyfile(source,path);paths[role]=path
                snapshots.append(InputSnapshot(role,'inputs/'+path.name,file_hash(path)))
            session,stems,observations,execution=self._prepare(paths,tuple(SignalRef((e.device,),e.port) for e in direct_inputs))
            self._budget(session,stems,observations,temporary)
            resolved=temporary/'inputs/resolved-studio.json';write_json(resolved,canonical(session.plan.effective_studio))
            snapshots.append(InputSnapshot('resolved-studio','inputs/resolved-studio.json',file_hash(resolved)))
            recipe=SourceTakeRecipe(id,tuple(snapshots),runtime_identity(),session.plan.configuration_id,execution,RATE,
                session.song.duration_frames,session.plan.output_frames,('FL','FR'),stems,observations)
            write_json(temporary/'take.json',recipe.to_dict());write_json(temporary/'manifest.json',SourceTakeManifest(recipe.identity).to_dict())
            os.rename(temporary,root);return recipe
        finally:
            if temporary.exists():shutil.rmtree(temporary)
    def _open(self,root):
        recipe=SourceTakeRecipe.from_dict(read_json(package_path(root,'take.json')))
        manifest=SourceTakeManifest.from_dict(read_json(package_path(root,'manifest.json')))
        require(manifest.recipe_id==recipe.identity,'Source-take recipe changed')
        for source in recipe.inputs:
            path=package_path(root,source.path);require(path.is_file() and file_hash(path)==source.sha256,'Take input snapshot missing or changed')
        expected={s.id:('stem',(s.frames,)) for s in recipe.stems}
        expected.update(observations=('observations',(recipe.observation_samples,)),monitor=('monitor',(recipe.output_frames,len(recipe.monitor_channels))))
        if manifest.artifacts:
            require(set(expected)=={a.id for a in manifest.artifacts},'Incomplete take artifact inventory')
            for a in manifest.artifacts:
                require((a.role,a.shape)==expected[a.id] and a.parents==(recipe.identity,manifest.render_id),'Take artifact metadata disagrees with recipe')
            artifacts={a.id:a for a in manifest.artifacts}
            for signal in {s.signal for s in recipe.stems}:
                require(len({artifacts[s.id].sha256 for s in recipe.stems if s.signal==signal})==1,'One source signal has conflicting role artifacts')
        recover(root,manifest);return recipe,manifest
    def _array(self,path,shape):
        value=np.load(path,mmap_mode='r',allow_pickle=False)
        if not (isinstance(value,np.memmap) and value.dtype==np.dtype('<f8') and value.shape==shape):
            if isinstance(value,np.memmap):value._mmap.close()
            raise ValueError('Invalid retained observation shape/dtype')
        return value
    def _status(self,root,artifact,recipe):
        path=package_path(root,artifact.path)
        if not path.exists():return 'missing'
        if not path.is_file() or file_hash(path)!=artifact.sha256:return 'corrupt'
        try:
            if artifact.role=='monitor':
                with wave.open(str(path),'rb') as stream:
                    require((stream.getnframes(),stream.getnchannels(),stream.getsampwidth(),stream.getframerate())==(*artifact.shape,2,recipe.rate),'Invalid retained monitor WAV')
            else:
                array=self._array(path,artifact.shape)
                try:
                    for start in range(0,len(array),self.options.block_frames):require(np.isfinite(array[start:start+self.options.block_frames]).all(),'Nonfinite retained take')
                finally:array._mmap.close()
        except (ValueError,OSError,EOFError,wave.Error):return 'corrupt'
        return 'valid'
    def verify(self,root):
        with package_lock(root):
            recipe,manifest=self._open(root)
            rows=[dict(id=a.id,role=a.role,path=a.path,status=self._status(root,a,recipe)) for a in manifest.artifacts]
            compatible=runtime_identity()==recipe.runtime_id
            if compatible:
                try:self._session(root,recipe)
                except ValueError:compatible=False
            return dict(recipeId=recipe.identity,complete=bool(rows) and all(r['status']=='valid' for r in rows),runtimeCompatible=compatible,artifacts=rows)
    def clean(self,root):
        with package_lock(root):
            _,manifest=self._open(root)
            paths=[package_path(root,a.path) for a in manifest.artifacts]
            for path in paths:require(not path.exists() or path.is_file(),'Take output must be a file')
            for path in paths:
                if path.exists():path.unlink()
            return len(paths)
    def _session(self,root,recipe,*,layout_tensions=None):
        paths={s.role:package_path(root,s.path) for s in recipe.inputs}
        session,stems,observations,execution=self._prepare(paths,tuple(s.signal for s in recipe.stems if s.role is StemRole.DI))
        require(session.plan.configuration_id==recipe.configuration_id and execution==recipe.execution_id,'Recorded take execution profile changed')
        require(stems==recipe.stems and session.plan.output_frames==recipe.output_frames,'Recorded source timing changed')
        require(canonical(session.plan.effective_studio)==read_json(paths['resolved-studio']),'Resolved source definition changed')
        retained={o.signal for o in recipe.observations}
        require({o.signal for o in observations}<=retained,'Requested view needs unretained observations')
        if layout_tensions is not None:
            studio=replace(session.studio,layout_tensions=layout_tensions)
            session=EquipmentStudio(studio,self.get_equipment_config()).session(session.song,session.binding)
            require(session.plan.configuration_id==recipe.configuration_id,'View changes audio configuration')
        return session
    def _copy_signal(self,path,reader,frames):
        require(len(reader)==frames,'Retained stem extent changed')
        out=np.lib.format.open_memmap(path,mode='w+',dtype='<f8',shape=(frames,))
        try:
            for start in range(0,frames,self.options.block_frames):out[start:start+self.options.block_frames]=reader[start:start+self.options.block_frames]
            out.flush()
        finally:out._mmap.close()
    def build(self,root):
        with package_lock(root):
            recipe,old=self._open(root)
            require(runtime_identity()==recipe.runtime_id,'Recorded take runtime unavailable or changed')
            session=self._session(root,recipe)
            states={a.id:self._status(root,a,recipe) for a in old.artifacts}
            require(all(s!='corrupt' for s in states.values()),'Corrupt take artifact; explicitly clean before rebuilding')
            if states and all(s=='valid' for s in states.values()):return old
            self._budget(session,recipe.stems,recipe.observations,root)
            publication=Publication(root,manifest_decoder=SourceTakeManifest.from_dict);published=old
            try:
                for role in ('stem','observations','monitor'):(publication.stage/role).mkdir()
                with session.export(publication.stage/'monitor'/'monitor.wav') as result:
                    require(old.render_id is None or old.render_id==result.render_id,'Source-take render identity changed')
                    files=[]
                    for stem in recipe.stems:
                        path=publication.stage/'stem'/(stem.id+'.npy');self._copy_signal(path,result.signals[stem.signal],stem.frames)
                        files.append((stem.id,'stem',path,(stem.frames,),'float64-npy'))
                    path=publication.stage/'observations'/'data.npy';bank=np.lib.format.open_memmap(path,mode='w+',dtype='<f8',shape=(recipe.observation_samples,))
                    try:
                        for observation in recipe.observations:
                            reader=result.signals[observation.signal];require(len(reader)==observation.frames,'Observation extent changed')
                            for start in range(0,observation.frames,self.options.block_frames):
                                stop=min(observation.frames,start+self.options.block_frames)
                                bank[observation.offset+start:observation.offset+stop]=reader[start:stop]
                        bank.flush()
                    finally:bank._mmap.close();del bank
                    files.extend((('observations','observations',path,(recipe.observation_samples,),'float64-npy'),
                        ('monitor','monitor',publication.stage/'monitor'/'monitor.wav',(recipe.output_frames,len(session.plan.master_ports)),'pcm16-wave')))
                    records=[];previous={a.id:a for a in old.artifacts}
                    for id_,role,path,shape,encoding in files:
                        sha=file_hash(path);parents=(recipe.identity,result.render_id)
                        artifact=TakeArtifact(id_,role,'artifacts/'+role+'/'+identity((id_,sha,parents))+path.suffix,sha,parents,shape,encoding)
                        if id_ in previous:require(artifact==previous[id_],'Take reproduction differs from recorded artifact')
                        target=package_path(root,artifact.path)
                        if target.exists():require(file_hash(target)==sha,'Unindexed take artifact is corrupt')
                        else:publication.publish_file(path,artifact.path)
                        records.append(artifact)
                    require(runtime_identity()==recipe.runtime_id,'Runtime changed during take publication')
                    new=SourceTakeManifest(recipe.identity,result.render_id,tuple(records));publication.commit(new);published=new;return new
            finally:publication.finish(published)
    def _open_view(self,root,*,layout_tensions=None):
        with package_lock(root):
            recipe,manifest=self._open(root)
            require(manifest.artifacts and all(self._status(root,a,recipe)=='valid' for a in manifest.artifacts),'Take observations missing or corrupt')
            require(runtime_identity()==recipe.runtime_id,'View needs the recorded presentation runtime')
            session=self._session(root,recipe,layout_tensions=layout_tensions)
            self._budget(session,recipe.stems,recipe.observations,root,view_only=True)
            bank_artifact=next(a for a in manifest.artifacts if a.role=='observations')
            bank=self._array(package_path(root,bank_artifact.path),(recipe.observation_samples,))
            try:
                with SignalStoreBuilder(self.spools) as writer:
                    for observation in recipe.observations:
                        require(observation.offset+observation.frames<=len(bank),'Observation slice exceeds retained bank')
                        def windows(observation=observation):
                            for start in range(0,observation.frames,self.options.block_frames):
                                stop=min(observation.frames,start+self.options.block_frames)
                                yield bank[observation.offset+start:observation.offset+stop]
                        writer.add_windows(observation.signal,windows(),observation.frames)
                    monitor=next(a for a in manifest.artifacts if a.role=='monitor');path=writer.directory/'monitor.wav'
                    shutil.copyfile(package_path(root,monitor.path),path)
                    result=SpooledPerformanceResult(writer.finish(),path,recipe.output_frames,manifest.render_id,monitor.sha256,session.plan)
                    return session,result
            finally:bank._mmap.close()
    def open_view(self,root,*,layout_tensions=None):return self._open_view(root,layout_tensions=layout_tensions)[1]
    def render_view(self,root,audio,video,*,options,layout_tensions=None):
        from .output_paths import check_output_paths
        from .studio_video import VideoOptions
        require(isinstance(options,VideoOptions),'Expected typed video options')
        require(options.config_path is None,'Equipment view comes from its component model')
        with package_lock(root):
            recipe,manifest=self._open(root)
            check_output_paths([options.cover,options.sequence_path,*[package_path(root,p) for p in ('take.json','manifest.json',*[s.path for s in recipe.inputs],*[a.path for a in manifest.artifacts])]], [audio,video])
        session,result=self._open_view(root,layout_tensions=layout_tensions)
        with result:return session.video.render(result,audio,video,title=options.title or session.song.title,studio=result.plan.effective_studio,options=options)


class SourceTakeConfig(Config):
    """Fresh injectable retention services; numerical/runtime state is never shared."""
    def get_service_class(self):return SourceTakeService
    def get_retention_options(self):return TakeRetentionOptions()
    def get_spool_options(self):return SpoolOptions()
    def configure(self):
        super().configure();self.register_instance(TakeRetentionOptions,self.get_retention_options())
        self.register_instance(SpoolOptions,self.get_spool_options());self.register(SourceTakeService,self.get_service_class(),singleton=True)


class SourceTakePackage:
    """An immutable emitted performance and exact visible observations, not a mix."""
    def __init__(self,path,config_type=SourceTakeConfig):self.path,self.config_type=Path(path),config_type
    def _service(self):return get_injector(self.config_type()).inject(SourceTakeService)
    def initialize(self,id,*,song,studio,binding,direct_inputs=()):return self._service().initialize(self.path,id,song,studio,binding,direct_inputs)
    def build(self):return self._service().build(self.path)
    def verify(self):return self._service().verify(self.path)
    def clean(self):return self._service().clean(self.path)
    def open_view(self,*,layout_tensions=None):return self._service().open_view(self.path,layout_tensions=layout_tensions)
    def render_view(self,audio,video,*,options=None,layout_tensions=None):
        from .studio_video import VideoOptions
        return self._service().render_view(self.path,audio,video,options=options or VideoOptions(),layout_tensions=layout_tensions)


def main():
    """Manage explicitly inventoried take artifacts without filename inference."""
    import argparse
    import json
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    for name in ('init','build','verify','clean'):
        command=commands.add_parser(name);command.add_argument('package',type=Path)
        if name=='init':
            command.add_argument('--id',required=True)
            for role in ('song','studio','binding'):command.add_argument('--'+role,type=Path,required=True)
            command.add_argument('--di',nargs=2,action='append',default=[],metavar=('DEVICE','PORT'))
    args=parser.parse_args();package=SourceTakePackage(args.package)
    if args.command=='init':package.initialize(args.id,song=args.song,studio=args.studio,binding=args.binding,direct_inputs=tuple(Endpoint(*e) for e in args.di))
    elif args.command=='build':package.build()
    elif args.command=='clean':package.clean()
    report=package.verify();print(json.dumps(report,indent=2))
    return 0 if report['complete'] or args.command in ('init','clean') else 1


if __name__=='__main__':raise SystemExit(main())
