"""Initialize, build, verify and clean manifest-driven local recording packages.

Run ``python -m submediant.production --help``. No command infers media meaning
from a filename; recipes and typed inventory records own every relationship.
"""
from dataclasses import replace
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import numpy as np
from pyiv import Config,get_injector
from .component_model import require, identity, RATE
from .audio_component import BlockOptions
from .production_model import (ProductionRecipe,ProductionManifest,InputSnapshot,Artifact,
    MixRevision,MixStrip,BusLayout)
from .production_audio import (ProductionCapture,ProductionMixer,ProductionStripFactory,
    file_hash,runtime_identity,open_audio)
from .production_storage import (package_path,package_lock,read_json,write_json,atomic_json,
    read_package,artifact_status,recover,Publication)
from .master_meter import MasterInputMeter,MeterOptions


def _capture_inputs(root,recipe):return {s.role:package_path(root,s.path) for s in recipe.inputs}


def console_mix_revision(studio,tracks):
    from .stereo_console import StereoMixerDefinition
    from .session_equipment import MixerChannel
    console=next(d for d in studio.devices if d.id==studio.master.device)
    require(isinstance(console,StereoMixerDefinition),'Production requires an explicit stereo console template')
    strips=[]
    for c in console.channels:
        routes=[r for r in studio.connections if r.target.device==console.id and r.target.port==c.id]
        require(len(routes)==1 and routes[0].source.device in tracks and routes[0].source.port=='out' and routes[0].gain.as_dsp_float()==1,
            'Production requires one unity microphone connection per console strip')
        settings=MixerChannel(c.id,c.label,**{n:getattr(c,n) for n in ('gain','trim','input_db','low','mid','high')})
        strips.append(MixStrip(tracks[routes[0].source.device],settings,(c.left.as_dsp_float(),c.right.as_dsp_float())))
    return MixRevision('console-original',BusLayout.STEREO,tuple(strips),console.gain.as_dsp_float(),(console.left.as_dsp_float(),console.right.as_dsp_float()))


def _default_mix(prepared):
    return console_mix_revision(prepared.session.plan.effective_studio,{t.source_device:t.id for t in prepared.tracks})

def _check_inventory(recipe,manifest):
    allowed={('capture',t.id) for t in recipe.tracks}|{(r,m.id) for r in ('mix','measurement','listening') for m in manifest.mixes}
    require(len({(a.role,a.subject) for a in manifest.artifacts})==len(manifest.artifacts),'Duplicate artifact subject')
    require(all((a.role,a.subject) in allowed for a in manifest.artifacts),'Unknown artifact subject')
    for t in recipe.tracks:
        for a in manifest.artifacts:
            if a.role=='capture' and a.subject==t.id:
                require(a.frames==t.frames and a.channels==('mono',) and a.parents==(recipe.capture_id,),'Capture metadata disagrees with recipe')
    artifacts={(a.role,a.subject):a for a in manifest.artifacts}
    for m in manifest.mixes:
        mixed=artifacts.get(('mix',m.id))
        if mixed is not None:
            require(all(('capture',s.capture) in artifacts for s in m.strips),'Mix has missing capture metadata')
            require(len(mixed.parents)==len(m.strips)+1 and mixed.parents[:-1]==tuple(artifacts['capture',s.capture].sha256 for s in m.strips),'Mix parent hashes disagree')
        for a in manifest.artifacts:
            if a.role!='capture' and a.subject==m.id:
                require(a.channels==m.layout.channels,'Mix channel order disagrees with revision')
                if a.role in ('measurement','listening'):
                    require(mixed is not None and a.frames==mixed.frames and a.parents and a.parents[0]==mixed.sha256,'Derivative parent disagrees')
                    require(len(a.parents)==(2 if a.role=='measurement' else 1),'Invalid derivative parents')


def _listening(path,source,frames,layout):
    samples=open_audio(source,frames,len(layout.channels));peak=0.
    for start in range(0,frames,4096):peak=max(peak,float(np.max(np.abs(samples[start:start+4096]))))
    gain=min(1.,.95/peak) if peak else 1.
    channels=len(layout.channels);length=frames*channels*2
    mask={BusLayout.MONO:4,BusLayout.STEREO:3,BusLayout.SURROUND:0x60f}[layout]
    pcm_guid=bytes.fromhex('0100000000001000800000aa00389b71')
    with path.open('wb') as stream:
        stream.write(b'RIFF'+struct.pack('<I',60+length)+b'WAVEfmt '+struct.pack('<I',40))
        stream.write(struct.pack('<HHIIHHHHI16s',0xfffe,channels,RATE,RATE*channels*2,channels*2,16,22,16,mask,pcm_guid))
        stream.write(b'data'+struct.pack('<I',length))
        for start in range(0,frames,4096):stream.write(np.rint(samples[start:start+4096]*gain*32767).astype('<i2').tobytes())
    return gain


def validate_capture_timing(root,recipe):
    from .component_model import record
    from .propagation_profile import propagation_latency
    inputs=_capture_inputs(root,recipe)
    studio=read_json(inputs['studio'])
    versions={d['id']:d.get('modelVersion','1') for d in studio['devices'] if d.get('kind') in ('microphone','room-microphone')}
    if 'capture-timing' not in inputs:
        require(all(v=='1' for v in versions.values()),'Model-2 captures require explicit timing metadata')
        return
    timing=read_json(inputs['capture-timing'])
    record(timing,('format','version','convention','tracks'))
    require(timing['format']=='submediant.capture-timing' and type(timing['version']) is int and timing['version']==1,'Unsupported capture timing')
    require(timing['convention']=='Stored frame zero; preserve common algorithmic latency','Unsupported capture timeline')
    require(isinstance(timing['tracks'],list) and len(timing['tracks'])==len(recipe.tracks),'Incomplete timing tracks')
    for t in timing['tracks']:record(t,('id','algorithmicLatencyFrames','modelVersion'))
    require(len({t['id'] for t in timing['tracks']})==len(recipe.tracks) and {t['id'] for t in timing['tracks']}=={t.id for t in recipe.tracks},'Timing track IDs disagree')
    latencies=set()
    for t in timing['tracks']:
        require(t['modelVersion']==versions[t['id']] and type(t['algorithmicLatencyFrames']) is int and
            t['algorithmicLatencyFrames']==propagation_latency(t['modelVersion']),'Timing model/latency disagrees')
        latencies.add(t['algorithmicLatencyFrames'])
    require(len(latencies)==1,'Mixed capture latencies require explicit alignment before mixing')

class ProductionService:
    """Fixed-stage package operations; all collaborators are constructor-injected."""
    def __init__(self,capture: ProductionCapture,mixer: ProductionMixer,meter: MasterInputMeter):
        self.capture,self.mixer,self.meter=capture,mixer,meter
    def initialize(self,root,id,song,studio,binding,room=None):
        root=Path(root).absolute();require(not root.exists() and not root.is_symlink(),'Package destination already exists')
        root.parent.mkdir(parents=True,exist_ok=True)
        temporary=Path(tempfile.mkdtemp(prefix='.production-init-',dir=root.parent))
        try:
            (temporary/'inputs').mkdir();inputs=[]
            def snapshot(role,source):
                target=temporary/'inputs'/(role+'.json');shutil.copyfile(source,target)
                inputs.append(InputSnapshot(role,str(target.relative_to(temporary)),file_hash(target)))
                return target
            song_path=snapshot('song',song);binding_path=snapshot('binding',binding)
            if room is not None:
                template_path=snapshot('authored-studio',studio);room_path=snapshot('room',room)
                from copy import deepcopy
                from .room_capture import RoomScene,RoomCaptureConfig
                from .room_capture_model import RoomMicrophoneDefinition
                from .equipment_model import EquipmentStudioDefinition
                compiled=RoomCaptureConfig().compile(EquipmentStudioDefinition.load(template_path),RoomScene.load(room_path))
                document=deepcopy(read_json(template_path));document['version']=3
                microphones={d.id:d for d in compiled.devices if isinstance(d,RoomMicrophoneDefinition)}
                document['devices']=[{**d,**microphones[d['id']].capture_fields()} if d['id'] in microphones else d for d in document['devices']]
                document['emitters']=[dict(source=[e.source.device,e.source.port],room=e.room) for e in compiled.emitters]
                studio_path=temporary/'inputs/studio.json';write_json(studio_path,document)
                inputs.append(InputSnapshot('studio','inputs/studio.json',file_hash(studio_path)))
            else:studio_path=snapshot('studio',studio)
            prepared=self.capture.prepare(song_path,studio_path,binding_path)
            resolved=temporary/'inputs/resolved-studio.json';write_json(resolved,prepared.resolved_studio)
            inputs.append(InputSnapshot('resolved-studio','inputs/resolved-studio.json',file_hash(resolved)))
            timing=temporary/'inputs/capture-timing.json';write_json(timing,prepared.timing)
            inputs.append(InputSnapshot('capture-timing','inputs/capture-timing.json',file_hash(timing)))
            recipe=ProductionRecipe(id,tuple(inputs),runtime_identity(),prepared.capture_id,prepared.tracks,(_default_mix(prepared),))
            write_json(temporary/'production.json',recipe.to_dict())
            write_json(temporary/'manifest.json',ProductionManifest(recipe.capture_id,recipe.mixes,capture_recipe_id=recipe.capture_recipe_id).to_dict())
            os.rename(temporary,root)
        finally:
            if temporary.exists():shutil.rmtree(temporary)
        return recipe
    def _open(self,root):
        recipe,manifest=read_package(root);_check_inventory(recipe,manifest)
        self._validate_timing(root,recipe)
        recover(root,manifest)
        return recipe,manifest
    def _validate_timing(self,root,recipe):return validate_capture_timing(root,recipe)
    def verify(self,root):
        with package_lock(root):
            recipe,manifest=self._open(root)
            rows=[dict(id=a.id,role=a.role,subject=a.subject,path=a.path,status=artifact_status(root,a)) for a in manifest.artifacts]
            # An initialized recipe with no inventory is valid but not built.
            expected=len(recipe.tracks)+3*len(recipe.mixes)
            return dict(recipeValid=True,runtimeCompatible=runtime_identity()==recipe.runtime_id,measurementToolAvailability='checked when rebuilding',complete=len(rows)==expected and all(a['status']=='valid' for a in rows),
                unbuiltArtifacts=expected-len(rows),artifacts=rows)
    def add_mix(self,root,mix):
        require(isinstance(mix,MixRevision),'Expected typed mix revision')
        with package_lock(root):
            recipe,_=self._open(root)
            same=next((m for m in recipe.mixes if m.id==mix.id),None)
            require(same is None or same==mix,'Mix revision is immutable; use a new ID')
            if same is None:atomic_json(root,'production.json',replace(recipe,mixes=(*recipe.mixes,mix)).to_dict())
    def clean(self,root,stage='all'):
        allowed={'all':{'capture','mix','measurement','listening'},'mixes':{'mix','measurement','listening'},
                 'measurements':{'measurement'},'listening':{'listening'}}
        require(stage in allowed,'Unknown cleanup stage')
        with package_lock(root):
            _,manifest=self._open(root)
            paths=[package_path(root,a.path) for a in manifest.artifacts if a.role in allowed[stage]]
            require(all(not p.exists() or p.is_file() for p in paths),'Cleanup requires recorded files')
            for path in paths:
                if path.exists():path.unlink()
            return len(paths)
    def build(self,root):
        root=Path(root)
        with package_lock(root):
            recipe,old=self._open(root)
            require(runtime_identity()==recipe.runtime_id,'Recorded software/runtime unavailable or changed; initialize a new package')
            existing={(a.role,a.subject):a for a in old.artifacts}
            states={key:artifact_status(root,a) for key,a in existing.items()}
            require(all(s!='corrupt' for s in states.values()),'Corrupt artifact; verify and explicitly clean it before rebuilding')
            if len(existing)==len(recipe.tracks)+3*len(recipe.mixes) and all(s=='valid' for s in states.values()):return old
            # Check optional tool before synthesis or artifact publication.
            tool_id=identity(self.meter.preflight())
            for a in old.artifacts:
                if a.role=='measurement':require(a.parents[1]==tool_id,'Recorded measurement implementation unavailable or changed')
            publication=Publication(root);records=[];render_id=old.capture_render_id
            for role in ('capture','mix','measurement','listening'):(publication.stage/role).mkdir()
            published_manifest=old
            try:
                def retain(role,subject,source,parents,frames,channels,dtype,gain=1):
                    nonlocal records
                    sha=file_hash(source);previous=existing.get((role,subject))
                    if previous is not None:
                        require(previous.sha256==sha and previous.parents==tuple(parents) and previous.frames==frames and previous.channels==tuple(channels)
                            and previous.gain==gain,'Reproduction differs from recorded artifact')
                        artifact=previous
                    else:
                        token=identity((role,subject,sha,parents))
                        artifact=Artifact(role+'-'+identity(subject)[:24],subject,role,'artifacts/'+role+'/'+token+source.suffix,
                            sha,tuple(parents),frames,tuple(channels),dtype=dtype,gain=gain)
                    destination=package_path(root,artifact.path)
                    if destination.exists():require(file_hash(destination)==artifact.sha256,'Unindexed immutable artifact is corrupt')
                    else:publication.publish_file(source,artifact.path)
                    records.append(artifact);return artifact,destination
                need_capture=any(states.get(('capture',t.id))!='valid' for t in recipe.tracks)
                captured={}
                if need_capture:
                    inputs=_capture_inputs(root,recipe)
                    prepared=self.capture.prepare(inputs['song'],inputs['studio'],inputs['binding'])
                    require(prepared.capture_id==recipe.capture_id and prepared.tracks==recipe.tracks,'Capture implementation/configuration changed')
                    require(prepared.resolved_studio==read_json(inputs['resolved-studio']),'Resolved studio changed')
                    captured,new_render_id=self.capture.render(prepared,publication.stage/'capture')
                    require(render_id is None or render_id==new_render_id,'Capture render identity changed')
                    render_id=new_render_id
                captures={}
                for track in recipe.tracks:
                    key=('capture',track.id)
                    if states.get(key)=='valid':
                        artifact=existing[key];records.append(artifact);captures[track.id]=(artifact,package_path(root,artifact.path))
                    else:captures[track.id]=retain('capture',track.id,captured[track.id],(recipe.capture_id,),track.frames,('mono',),'<f8')
                for mix in recipe.mixes:
                    key=('mix',mix.id)
                    mix_parents=tuple(captures[s.capture][0].sha256 for s in mix.strips)+(identity((mix,self.mixer.implementation_id,self.mixer.strips.implementation_id)),)
                    previous=existing.get(key)
                    if states.get(key)=='valid':
                        require(previous.parents==mix_parents,'Mix implementation changed')
                        mix_artifact=previous;records.append(previous);mix_path=package_path(root,previous.path)
                    else:
                        mix_path=publication.stage/'mix'/(mix.id+'.npy');frames=self.mixer.render(mix,captures,mix_path)
                        mix_artifact,mix_path=retain('mix',mix.id,mix_path,mix_parents,frames,mix.layout.channels,'<f8')
                    for role in ('measurement','listening'):
                        key=(role,mix.id);previous=existing.get(key)
                        if states.get(key)=='valid':records.append(previous);continue
                        if role=='measurement':
                            path=publication.stage/'measurement'/(mix.id+'.json');data=self.meter.measure(mix_path,mix_artifact.frames,mix.layout)
                            write_json(path,data);parents=(mix_artifact.sha256,tool_id);dtype='json';gain=1
                        else:
                            path=publication.stage/'listening'/(mix.id+'.wav');gain=_listening(path,mix_path,mix_artifact.frames,mix.layout)
                            parents=(mix_artifact.sha256,);dtype='<i2'
                        retain(role,mix.id,path,parents,mix_artifact.frames,mix.layout.channels,dtype,gain)
                require(runtime_identity()==recipe.runtime_id,'Runtime changed during build')
                new=ProductionManifest(recipe.capture_id,recipe.mixes,tuple(records),render_id,recipe.capture_recipe_id)
                publication.commit(new);published_manifest=new
                return new
            finally:publication.finish(published_manifest)


class ProductionConfig(Config):
    """Override typed service hooks; each package operation creates a fresh Config."""
    def get_capture_class(self):return ProductionCapture
    def get_mixer_class(self):return ProductionMixer
    def get_strip_factory_class(self):return ProductionStripFactory
    def get_meter_class(self):return MasterInputMeter
    def get_meter_options(self):return MeterOptions()
    def get_block_options(self):return BlockOptions(4096)
    def configure(self):
        super().configure();self.register_instance(MeterOptions,self.get_meter_options());self.register_instance(BlockOptions,self.get_block_options())
        for contract,implementation in ((ProductionCapture,self.get_capture_class()),(ProductionMixer,self.get_mixer_class()),
            (ProductionStripFactory,self.get_strip_factory_class()),(MasterInputMeter,self.get_meter_class()),(ProductionService,ProductionService)):
            self.register(contract,implementation,singleton=True)


class ProductionPackage:
    """Portable retained recipe and inventory; generated audio may be cleaned/rebuilt."""
    def __init__(self,path,config_type=ProductionConfig):self.path,self.config_type=Path(path),config_type
    def _service(self):return get_injector(self.config_type()).inject(ProductionService)
    def initialize(self,id,*,song,studio,binding,room=None):return self._service().initialize(self.path,id,song,studio,binding,room)
    def build(self):return self._service().build(self.path)
    def verify(self):return self._service().verify(self.path)
    def add_mix(self,mix):return self._service().add_mix(self.path,mix)
    def clean(self,stage='all'):return self._service().clean(self.path,stage)


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    init=sub.add_parser('init');init.add_argument('package',type=Path);init.add_argument('--id',required=True)
    for name in ('song','studio','binding'):init.add_argument('--'+name,type=Path,required=True)
    init.add_argument('--room',type=Path)
    for command in ('build','verify','clean','add-mix'):
        child=sub.add_parser(command);child.add_argument('package',type=Path)
        if command=='build':child.add_argument('--ffmpeg',default='ffmpeg')
        if command=='clean':child.add_argument('--stage',choices=('all','mixes','measurements','listening'),default='all')
        if command=='add-mix':child.add_argument('settings',type=Path)
    args=parser.parse_args()
    class CLIConfig(ProductionConfig):
        def get_meter_options(self):return MeterOptions(getattr(args,'ffmpeg','ffmpeg'))
    package=ProductionPackage(args.package,CLIConfig)
    if args.command=='init':package.initialize(args.id,song=args.song,studio=args.studio,binding=args.binding,room=args.room)
    elif args.command=='build':package.build()
    elif args.command=='clean':print('Removed',package.clean(args.stage),'recorded generated artifacts')
    elif args.command=='add-mix':package.add_mix(MixRevision.from_dict(read_json(args.settings)))
    report=package.verify();print(json.dumps(report,indent=2))
    return 0 if report['complete'] or args.command in ('init','clean','add-mix') else 1


if __name__=='__main__':raise SystemExit(main())
