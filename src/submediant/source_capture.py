"""Fresh microphone/room execution over verified saved emissions, never synthesis."""
from dataclasses import replace
from pathlib import Path
import os
import shutil
import tempfile
import numpy as np
from pyiv import get_injector
from .component_model import RATE,SignalRef,require,identity,canonical
from .source_takes import SourceTakeConfig,SourceTakeService
from .source_take_model import StemRole
from .source_capture_model import CaptureTrackSpec,RetainedCaptureRecipe,CaptureArtifact,RetainedCaptureManifest
from .production_model import InputSnapshot
from .production_audio import ProductionMixer,ProductionStripFactory,file_hash,runtime_identity,open_audio
from .production_storage import package_path,package_lock,read_json,write_json,atomic_json,recover,Publication
from .equipment_model import EquipmentStudioDefinition,Endpoint
from .equipment_binding_resolution import resolve_equipment
from .parameter_bindings import ParameterResolver
from .microphone_model import MicrophoneDefinition
from .room_capture_model import RoomMicrophoneDefinition
from .microphone_dsp import MicrophoneFactory,BandlimitedMicrophoneFactory
from .room_capture_dsp import RoomMicrophoneFactory,BandlimitedRoomMicrophoneFactory
from .audio_component import BlockOptions
from .signal_spool import SignalStoreBuilder,SpoolOptions
from .performance_spool import BlockGraphExecutor


def read_retained_capture(root):
    recipe=RetainedCaptureRecipe.from_dict(read_json(package_path(root,'capture.json')))
    manifest=RetainedCaptureManifest.from_dict(read_json(package_path(root,'manifest.json')))
    require(recipe.capture_id==manifest.capture_id,'Recapture recipe changed')
    for snapshot in recipe.inputs:
        path=package_path(root,snapshot.path);require(path.is_file() and file_hash(path)==snapshot.sha256,'Arrangement snapshot missing or changed')
    mixes={m.id:m for m in recipe.mixes}
    require(all(m.id in mixes and mixes[m.id]==m for m in manifest.mixes),'Published mix revision changed')
    expected={('capture',t.id):(t.frames,('mono',)) for t in recipe.tracks}
    for mix in recipe.mixes:
        frames=max(t.frames for t in recipe.tracks if t.id in {s.capture for s in mix.strips})+max(s.settings.tail_frames for s in mix.strips)
        expected['mix',mix.id]=(frames,mix.layout.channels)
    require(len({(a.role,a.subject) for a in manifest.artifacts})==len(manifest.artifacts),'Duplicate capture artifact subject')
    for a in manifest.artifacts:
        require((a.role,a.subject) in expected and (a.frames,a.channels)==expected[a.role,a.subject] and a.rate==recipe.rate,'Capture artifact metadata disagrees')
        if a.role=='capture':require(a.parents==(recipe.capture_id,*recipe.stem_hashes),'Capture parents disagree')
    captures={a.subject:a for a in manifest.artifacts if a.role=='capture'}
    for a in manifest.artifacts:
        if a.role=='mix':
            mix=mixes[a.subject]
            require(all(s.capture in captures for s in mix.strips),'Mix lacks captured parent metadata')
            parents=tuple(captures[s.capture].sha256 for s in mix.strips)+(identity((mix,recipe.mixer_id)),)
            require(a.parents==parents,'Mix parents disagree with retained captures/settings')
    recover(root,manifest);return recipe,manifest


class RecordedSignalCapture:
    """Feed actual saved mono buffers to the existing microphone block graphs."""
    implementation_id='submediant.recorded-signal-capture-v1'
    def __init__(self,microphones: MicrophoneFactory,rooms: RoomMicrophoneFactory,bandlimited: BandlimitedMicrophoneFactory,
                 bandlimited_rooms: BandlimitedRoomMicrophoneFactory,blocks: BlockOptions,spools: SpoolOptions):
        self.microphones,self.rooms,self.bandlimited,self.bandlimited_rooms=microphones,rooms,bandlimited,bandlimited_rooms
        self.blocks,self.spools=blocks,spools
    @property
    def identity(self):return identity((self.implementation_id,self.blocks.frames,*(f.implementation_id for f in (self.microphones,self.rooms,self.bandlimited,self.bandlimited_rooms))))
    def _factory(self,mic):
        if isinstance(mic,RoomMicrophoneDefinition):return self.bandlimited_rooms if mic.model_version=='2' else self.rooms
        return self.bandlimited if mic.model_version=='2' else self.microphones
    def render(self,recipe,studio,source_paths,directory):
        require(recipe.rate==RATE,'Recapture runtime is currently qualified at24k only')
        result={};by_ref={}
        with SignalStoreBuilder(self.spools) as writer:
            for stem,path in source_paths:
                if stem.signal in by_ref:continue
                values=open_audio(path,stem.frames,1,mono=True)
                try:
                    writer.add_windows(stem.signal,(values[start:start+self.blocks.frames] for start in range(0,len(values),self.blocks.frames)),stem.frames)
                finally:values._mmap.close()
                by_ref[stem.signal]=stem
            execution=BlockGraphExecutor(writer,self.spools,self.blocks)
            microphones={d.id:d for d in studio.devices if isinstance(d,(MicrophoneDefinition,RoomMicrophoneDefinition))}
            stems={s.id:s for s in recipe.stems}
            for track in recipe.tracks:
                if track.role=='di':reader=writer[stems[track.id].signal]
                else:
                    mic=microphones[track.id];device=self._factory(mic).create(mic)
                    execution.validate(device,mic.component,())
                    inputs={a.id:SignalRef((a.source.device,),a.source.port) for a in mic.arrivals}
                    frames=track.frames-track.alignment_frames
                    outputs=execution.run(device,mic.component,(mic.id,),(),inputs,frames)
                    reader=writer[outputs['out']]
                path=directory/(track.id+'.npy');out=np.lib.format.open_memmap(path,mode='w+',dtype='<f8',shape=(track.frames,));out[:]=0
                try:
                    for start in range(0,len(reader),self.blocks.frames):
                        stop=min(len(reader),start+self.blocks.frames)
                        out[start+track.alignment_frames:stop+track.alignment_frames]=reader[start:stop]
                    out.flush()
                finally:out._mmap.close()
                result[track.id]=path
        return result


class RetainedCaptureService:
    def __init__(self,takes: SourceTakeService,capture: RecordedSignalCapture,mixer: ProductionMixer,resolver: ParameterResolver):
        self.takes,self.capture,self.mixer,self.resolver=takes,capture,mixer,resolver
    def _source(self,root):
        recipe,manifest=self.takes._open(root)
        artifacts={a.id:a for a in manifest.artifacts}
        require(all(s.id in artifacts and self.takes._status(root,artifacts[s.id],recipe)=='valid' for s in recipe.stems),'Required emitted/DI source is missing or corrupt')
        return recipe,manifest,artifacts
    def _resolved(self,studio_path):
        studio=EquipmentStudioDefinition.load(studio_path)
        from .recording_model import RecordingStudioDefinition
        require(isinstance(studio,RecordingStudioDefinition),'Recapture needs an authored recording arrangement')
        return replace(studio,devices=tuple(resolve_equipment(d,self.resolver) for d in studio.devices))
    def _prepare(self,source,source_root,studio):
        require(source.rate==RATE,'Recapture runtime needs a qualified native source clock; no implicit resampling')
        original=read_json(package_path(source_root,next(s.path for s in source.inputs if s.role=='resolved-studio')))
        old_devices={d['id']:d for d in original['devices']};new_devices={d.id:d for d in studio.devices}
        acoustic={s.signal:s for s in source.stems if s.role is StemRole.EMITTER}
        used=set()
        for emitter in studio.emitters:
            ref=SignalRef((emitter.source.device,),emitter.source.port)
            require(ref in acoustic,'Arrangement requests an emission absent from this take')
            used.add(emitter.source.device)
        while True:
            parents=used|{c.source.device for c in studio.connections if c.target.device in used}
            if parents==used:break
            used=parents
        require(all(id_ in old_devices and canonical(new_devices[id_])==old_devices[id_] for id_ in used),'Arrangement changes recorded source definitions; create a new take')
        old_edges=[c for c in original['connections'] if c['target']['device'] in used]
        new_edges=canonical(tuple(c for c in studio.connections if c.target.device in used))
        require(old_edges==new_edges,'Arrangement changes recorded source routing')
        emission_latencies={acoustic[SignalRef((e.source.device,),e.source.port)].latency_frames for e in studio.emitters}
        require(len(emission_latencies)==1,'Emission timing requires explicit source alignment')
        emission_latency=next(iter(emission_latencies))
        mics=tuple(d for d in studio.devices if isinstance(d,(MicrophoneDefinition,RoomMicrophoneDefinition)))
        direct=tuple(s for s in source.stems if s.role is StemRole.DI)
        target=max([emission_latency+m.processing_latency_frames for m in mics]+[s.latency_frames for s in direct])
        tracks=[]
        for mic in mics:
            raw_frames=max(acoustic[SignalRef((a.source.device,),a.source.port)].frames for a in mic.arrivals)+mic.tail_frames
            padding=target-emission_latency-mic.processing_latency_frames
            tracks.append(CaptureTrackSpec(mic.id,'microphone',raw_frames+padding,target,padding))
        tracks.extend(CaptureTrackSpec(s.id,'di',s.frames+target-s.latency_frames,target,target-s.latency_frames) for s in direct)
        return tuple(tracks)
    def initialize(self,root,id,source_take,studio,mixes=None):
        from .production import console_mix_revision
        root=Path(root).absolute();source_take=Path(source_take)
        require(not root.exists() and not root.is_symlink(),'Recapture destination already exists')
        root.parent.mkdir(parents=True,exist_ok=True);temporary=Path(tempfile.mkdtemp(prefix='.recapture-init-',dir=root.parent))
        try:
            (temporary/'inputs').mkdir();target=temporary/'inputs/studio.json'
            require(Path(studio).stat().st_size<=4_000_000,'Arrangement exceeds metadata budget');shutil.copyfile(studio,target)
            resolved=self._resolved(target)
            with package_lock(source_take):
                source,manifest,artifacts=self._source(source_take);tracks=self._prepare(source,source_take,resolved)
                chosen=tuple(mixes) if mixes is not None else (console_mix_revision(resolved,{t.id:t.id for t in tracks if t.role=='microphone'}),)
                path=temporary/'inputs/resolved-studio.json';write_json(path,canonical(resolved))
                snapshots=(InputSnapshot('studio','inputs/studio.json',file_hash(target)),InputSnapshot('resolved-studio','inputs/resolved-studio.json',file_hash(path)))
                recipe=RetainedCaptureRecipe(id,source.identity,identity(manifest),runtime_identity(),self.capture.identity,self._mixer_id(),snapshots,source.stems,
                    tuple(artifacts[s.id].sha256 for s in source.stems),tracks,chosen,source.rate)
                write_json(temporary/'capture.json',recipe.to_dict());write_json(temporary/'manifest.json',RetainedCaptureManifest(recipe.capture_id,recipe.mixes).to_dict())
                os.rename(temporary,root);return recipe
        finally:
            if temporary.exists():shutil.rmtree(temporary)
    def _open(self,root):return read_retained_capture(root)
    def _status(self,root,a):
        path=package_path(root,a.path)
        if not path.exists():return 'missing'
        if not path.is_file() or file_hash(path)!=a.sha256:return 'corrupt'
        try:
            value=open_audio(path,a.frames,len(a.channels),mono=a.role=='capture')
            try:
                for start in range(0,a.frames,4096):require(np.isfinite(value[start:start+4096]).all(),'Nonfinite recorded capture')
            finally:value._mmap.close()
        except (ValueError,OSError,EOFError):return 'corrupt'
        return 'valid'
    def _mixer_id(self):return identity((self.mixer.implementation_id,self.mixer.strips.implementation_id,self.mixer.blocks.frames))
    def verify(self,root):
        with package_lock(root):
            recipe,manifest=self._open(root)
            rows=[dict(id=a.id,role=a.role,path=a.path,status=self._status(root,a)) for a in manifest.artifacts]
            return dict(captureId=recipe.capture_id,complete=len(rows)==len(recipe.tracks)+len(recipe.mixes) and all(r['status']=='valid' for r in rows),
                runtimeCompatible=runtime_identity()==recipe.runtime_id and self.capture.identity==recipe.processor_id and self._mixer_id()==recipe.mixer_id,sourceId=recipe.source_id,artifacts=rows)
    def clean(self,root,*,mixes_only=False):
        with package_lock(root):
            _,manifest=self._open(root)
            paths=[package_path(root,a.path) for a in manifest.artifacts if not mixes_only or a.role=='mix']
            for path in paths:require(not path.exists() or path.is_file(),'Capture output must be a file')
            for path in paths:
                if path.exists():path.unlink()
            return len(paths)
    def add_mix(self,root,mix):
        from .production_model import MixRevision
        require(isinstance(mix,MixRevision),'Expected immutable mix revision')
        with package_lock(root):
            recipe,_=self._open(root);previous=next((m for m in recipe.mixes if m.id==mix.id),None)
            if previous is not None:require(previous==mix,'Mix revisions are immutable');return previous
            updated=replace(recipe,mixes=(*recipe.mixes,mix));atomic_json(root,'capture.json',updated.to_dict());return mix
    def _build(self,root,recipe,old,source_paths):
        existing={(a.role,a.subject):a for a in old.artifacts};states={key:self._status(root,a) for key,a in existing.items()}
        require(all(value!='corrupt' for value in states.values()),'Corrupt captured artifact; explicitly clean before rebuilding')
        publication=Publication(root,manifest_decoder=RetainedCaptureManifest.from_dict);published=old
        try:
            for role in ('capture','mix'):(publication.stage/role).mkdir()
            records=[]
            def retain(role,subject,path,frames,channels,parents):
                sha=file_hash(path);artifact=CaptureArtifact(role+'-'+identity(subject)[:24],subject,role,
                    'artifacts/'+role+'/'+identity((subject,sha,parents))+'.npy',sha,parents,frames,recipe.rate,channels)
                previous=existing.get((role,subject))
                if previous:require(artifact==previous,'Recapture reproduction differs from recorded artifact')
                target=package_path(root,artifact.path)
                if target.exists():require(file_hash(target)==sha,'Unindexed capture artifact is corrupt')
                else:publication.publish_file(path,artifact.path)
                records.append(artifact);return artifact,target
            need_capture=any(states.get(('capture',t.id))!='valid' for t in recipe.tracks)
            captured={}
            if need_capture:
                require(source_paths is not None,'Rebuilding captures requires the explicit source-take locator')
                studio=self._resolved(package_path(root,next(s.path for s in recipe.inputs if s.role=='studio')))
                require(canonical(studio)==read_json(package_path(root,next(s.path for s in recipe.inputs if s.role=='resolved-studio'))),'Resolved capture arrangement changed')
                captured=self.capture.render(recipe,studio,source_paths,publication.stage/'capture')
            captures={}
            for track in recipe.tracks:
                key=('capture',track.id)
                if states.get(key)=='valid':
                    a=existing[key];records.append(a);captures[track.id]=(a,package_path(root,a.path))
                else:captures[track.id]=retain('capture',track.id,captured[track.id],track.frames,('mono',),(recipe.capture_id,*recipe.stem_hashes))
            for mix in recipe.mixes:
                parents=tuple(captures[s.capture][0].sha256 for s in mix.strips)+(identity((mix,recipe.mixer_id)),)
                key=('mix',mix.id)
                if states.get(key)=='valid':
                    previous=existing[key];require(previous.parents==parents,'Mix implementation changed');records.append(previous)
                else:
                    path=publication.stage/'mix'/(mix.id+'.npy');selected={s.capture:captures[s.capture] for s in mix.strips}
                    frames=self.mixer.render(mix,selected,path);retain('mix',mix.id,path,frames,mix.layout.channels,parents)
            require(runtime_identity()==recipe.runtime_id,'Runtime changed during recapture')
            new=RetainedCaptureManifest(recipe.capture_id,recipe.mixes,tuple(records));publication.commit(new);published=new;return new
        finally:publication.finish(published)
    def build(self,root,source_take=None):
        with package_lock(root):
            recipe,old=self._open(root);require(runtime_identity()==recipe.runtime_id,'Recorded capture runtime unavailable or changed')
            require(self.capture.identity==recipe.processor_id and self._mixer_id()==recipe.mixer_id,'Recorded recapture/mix implementation changed')
            require(recipe.rate==RATE,'This capture/mix runtime is qualified at24k only')
            if source_take is None:return self._build(root,recipe,old,None)
            source_take=Path(source_take)
            require(source_take.resolve()!=Path(root).resolve(),'Take and recapture package must differ')
            with package_lock(source_take):
                source,manifest,artifacts=self._source(source_take)
                require(source.identity==recipe.source_id and identity(manifest)==recipe.source_manifest_id,'Wrong source-take identity')
                require(source.stems==recipe.stems and tuple(artifacts[s.id].sha256 for s in source.stems)==recipe.stem_hashes,'Source stem identities changed')
                paths=tuple((s,package_path(source_take,artifacts[s.id].path)) for s in source.stems)
                return self._build(root,recipe,old,paths)


class RetainedCaptureConfig(SourceTakeConfig):
    def get_service_class(self):return SourceTakeService
    def get_capture_service_class(self):return RetainedCaptureService
    def get_processor_class(self):return RecordedSignalCapture
    def get_microphone_factory_class(self):return MicrophoneFactory
    def get_room_factory_class(self):return RoomMicrophoneFactory
    def get_bandlimited_factory_class(self):return BandlimitedMicrophoneFactory
    def get_bandlimited_room_factory_class(self):return BandlimitedRoomMicrophoneFactory
    def get_mixer_class(self):return ProductionMixer
    def get_strip_factory_class(self):return ProductionStripFactory
    def get_block_options(self):return BlockOptions()
    def configure(self):
        super().configure();self.register_instance(BlockOptions,self.get_block_options())
        for contract,implementation in ((MicrophoneFactory,self.get_microphone_factory_class()),(RoomMicrophoneFactory,self.get_room_factory_class()),
            (BandlimitedMicrophoneFactory,self.get_bandlimited_factory_class()),(BandlimitedRoomMicrophoneFactory,self.get_bandlimited_room_factory_class()),
            (RecordedSignalCapture,self.get_processor_class()),(ProductionMixer,self.get_mixer_class()),(ProductionStripFactory,self.get_strip_factory_class()),
            (ParameterResolver,ParameterResolver),(RetainedCaptureService,self.get_capture_service_class())):
            self.register(contract,implementation,singleton=True)


class RetainedCapturePackage:
    """Mic arrangements and saved mixes consuming a take at an explicit locator."""
    def __init__(self,path,config_type=RetainedCaptureConfig):self.path,self.config_type=Path(path),config_type
    def _service(self):return get_injector(self.config_type()).inject(RetainedCaptureService)
    def initialize(self,id,*,source_take,studio,mixes=None):return self._service().initialize(self.path,id,source_take,studio,mixes)
    def build(self,*,source_take=None):return self._service().build(self.path,source_take)
    def verify(self):return self._service().verify(self.path)
    def clean(self,*,mixes_only=False):return self._service().clean(self.path,mixes_only=mixes_only)
    def add_mix(self,mix):return self._service().add_mix(self.path,mix)


def main():
    """Record a new microphone arrangement, or rebuild mixes from saved captures."""
    import argparse
    import json
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    for name in ('init','build','verify','clean'):
        command=commands.add_parser(name);command.add_argument('package',type=Path)
        if name in ('init','build'):command.add_argument('--source-take',type=Path,required=name=='init')
        if name=='init':
            command.add_argument('--id',required=True);command.add_argument('--studio',type=Path,required=True)
        if name=='clean':command.add_argument('--mixes-only',action='store_true')
    args=parser.parse_args();package=RetainedCapturePackage(args.package)
    if args.command=='init':package.initialize(args.id,source_take=args.source_take,studio=args.studio)
    elif args.command=='build':package.build(source_take=args.source_take)
    elif args.command=='clean':package.clean(mixes_only=args.mixes_only)
    report=package.verify();print(json.dumps(report,indent=2))
    return 0 if report['complete'] or args.command in ('init','clean') else 1


if __name__=='__main__':raise SystemExit(main())
