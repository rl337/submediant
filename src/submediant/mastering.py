"""Manifest-driven post-mix mastering bundles, imported from retained productions."""
from pathlib import Path
import json
import os
import platform
import shutil
import tempfile
import wave
import numpy as np
from pyiv import Config,get_injector
from .component_model import require,identity
from .production_model import BusLayout
from .production_audio import file_hash,runtime_identity,open_audio
from .production_storage import package_path,package_lock,read_package,read_json,write_json,artifact_status,recover,Publication
from .production import ProductionPackage
from .master_meter import MasterInputMeter,MeterOptions
from .mastering_model import MasteringSettings,MasteringRecipe,MasterSource,MasterArtifact,MasterManifest
from .mastering_dsp import MasteringEngine,MasteringOptions


class MasteringService:
    """Consume immutable mix PCM; synthesis and capture are outside this service."""
    def __init__(self,engine: MasteringEngine):self.engine=engine
    def initialize(self,root,id,source_package,mix_id,settings):
        root=Path(root).absolute();source_package=Path(source_package)
        require(not root.exists() and not root.is_symlink(),'Mastering destination already exists')
        # Verification does not require the original capture runtime to be installed.
        ProductionPackage(source_package).verify()
        with package_lock(source_package):
            production,inventory=read_package(source_package)
            mixed=next((a for a in inventory.artifacts if a.role=='mix' and a.subject==mix_id),None)
            require(mixed is not None and artifact_status(source_package,mixed)=='valid','Selected mix is missing or corrupt')
            revision=next((m for m in inventory.mixes if m.id==mix_id),None)
            require(revision is not None and mixed.channels==revision.layout.channels,'Mix channel layout disagrees')
            layout=revision.layout;backend=self.engine.preflight(layout)
            latencies={0}
            timing=next((s for s in production.inputs if s.role=='capture-timing'),None)
            if timing:
                data=read_json(package_path(source_package,timing.path));used={s.capture for s in revision.strips}
                latencies={t['algorithmicLatencyFrames'] for t in data['tracks'] if t['id'] in used}
            require(len(latencies)==1,'Unaligned source capture timings')
            root.parent.mkdir(parents=True,exist_ok=True)
            temporary=Path(tempfile.mkdtemp(prefix='.mastering-init-',dir=root.parent))
            try:
                (temporary/'inputs').mkdir();pcm=temporary/'inputs/mix.npy'
                shutil.copyfile(package_path(source_package,mixed.path),pcm)
                require(file_hash(pcm)==mixed.sha256,'Source mix changed while importing')
                samples=open_audio(pcm,mixed.frames,len(mixed.channels));del samples
                import scipy
                code=runtime_identity()
                provenance=dict(format='submediant.master-source-provenance',version=1,
                    productionRecipe=production.to_dict(),productionManifest=inventory.to_dict(),
                    scope='Historical provenance snapshots; only the selected float mix is imported, no capture runtime is needed',
                    processingEnvironment=dict(codeRuntimeSha256=code,python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,backend=backend))
                provenance_path=temporary/'inputs/source-provenance.json';write_json(provenance_path,provenance)
                source=MasterSource(production.id,production.capture_id,mix_id,mixed.id,'inputs/mix.npy',mixed.sha256,
                    'inputs/source-provenance.json',file_hash(provenance_path),mixed.frames,mixed.sample_rate,layout,next(iter(latencies)))
                recipe=MasteringRecipe(id,source,settings,code,identity(backend))
                write_json(temporary/'mastering.json',recipe.to_dict());write_json(temporary/'manifest.json',MasterManifest(recipe.identity).to_dict())
                os.rename(temporary,root)
            finally:
                if temporary.exists():shutil.rmtree(temporary)
        return recipe
    def _open(self,root):
        recipe=MasteringRecipe.from_dict(read_json(package_path(root,'mastering.json')))
        manifest=MasterManifest.from_dict(read_json(package_path(root,'manifest.json')))
        require(recipe.identity==manifest.recipe_id,'Mastering settings changed; create a new revision/package')
        source=recipe.source
        for relative,sha in ((source.pcm_path,source.pcm_sha256),(source.provenance_path,source.provenance_sha256)):
            p=package_path(root,relative);require(p.is_file() and file_hash(p)==sha,'Master input snapshot missing or changed')
        samples=open_audio(package_path(root,source.pcm_path),source.frames,len(source.layout.channels));del samples
        expected=(source.frames+round(recipe.settings.tail_seconds*source.rate))*recipe.settings.output_rate
        expected=(expected+source.rate-1)//source.rate
        for a in manifest.artifacts:
            require(a.parents==(source.pcm_sha256,recipe.identity) and a.channels==source.layout.channels and a.rate==recipe.settings.output_rate
                and a.frames==expected,'Master artifact metadata disagrees with recipe')
        recover(root,manifest);return recipe,manifest
    def _status(self,root,artifact):
        status=artifact_status(root,artifact)
        if status!='valid':return status
        try:
            path=package_path(root,artifact.path)
            if artifact.role=='float-master':
                source=open_audio(path,artifact.frames,len(artifact.channels));del source
            elif artifact.encoding.endswith('wave'):
                with wave.open(str(path),'rb') as stream:
                    require((stream.getnframes(),stream.getframerate(),stream.getnchannels(),stream.getsampwidth())==
                        (artifact.frames,artifact.rate,len(artifact.channels),3 if artifact.encoding=='pcm24-wave' else 2),'Invalid master WAV profile')
        except (ValueError,OSError,EOFError,wave.Error):return 'corrupt'
        return 'valid'
    def verify(self,root):
        with package_lock(root):
            recipe,manifest=self._open(root)
            rows=[dict(role=a.role,path=a.path,status=self._status(root,a)) for a in manifest.artifacts]
            return dict(recipeValid=True,runtimeCompatible=runtime_identity()==recipe.runtime_id,
                complete=len(rows)==5 and all(a['status']=='valid' for a in rows),artifacts=rows)
    def clean(self,root):
        with package_lock(root):
            _,manifest=self._open(root);paths=[package_path(root,a.path) for a in manifest.artifacts]
            require(all(not p.exists() or p.is_file() for p in paths),'Cleanup accepts only recorded generated files')
            count=0
            for p in paths:
                if p.exists():p.unlink();count+=1
            return count
    def build(self,root):
        root=Path(root)
        with package_lock(root):
            recipe,old=self._open(root)
            require(runtime_identity()==recipe.runtime_id,'Recorded mastering runtime unavailable or changed')
            backend=self.engine.preflight(recipe.source.layout)
            require(identity(backend)==recipe.backend_id,'Recorded mastering backend unavailable or changed')
            states={a.role:self._status(root,a) for a in old.artifacts}
            require(all(s!='corrupt' for s in states.values()),'Corrupt master artifact; explicitly clean before rebuilding')
            if len(states)==5 and all(s=='valid' for s in states.values()):return old
            publication=Publication(root,MasterManifest.from_dict)
            try:
                source=recipe.source
                report=self.engine.render(package_path(root,source.pcm_path),source.frames,source.rate,source.layout,recipe.settings,publication.stage)
                report.update(recipeId=recipe.identity,sourceMixSha256=source.pcm_sha256,
                    inputAlgorithmicLatency=dict(frames=source.algorithmic_latency_frames,rate=source.rate),
                    outputAlgorithmicLatency=dict(frames=source.algorithmic_latency_frames*recipe.settings.output_rate/source.rate,rate=recipe.settings.output_rate))
                write_json(publication.stage/'measurements.json',report)
                outputs=(('float-master','master.npy','float64-npy'),('pcm24-master','master-24bit.wav','pcm24-wave'),
                    ('measurements','measurements.json','json'),('reference-listening','reference-listening.wav','pcm16-wave'),('master-listening','master-listening.wav','pcm16-wave'))
                previous={a.role:a for a in old.artifacts};artifacts=[]
                for role,name,encoding in outputs:
                    path=publication.stage/name;sha=file_hash(path)
                    if role in previous:
                        a=previous[role];require(a.sha256==sha,'Master reproduction differs from recorded bytes')
                    else:
                        token=identity((recipe.identity,role,sha))
                        a=MasterArtifact(role,'artifacts/'+role+'/'+token+path.suffix,sha,(source.pcm_sha256,recipe.identity),
                            report['outputFrames'],recipe.settings.output_rate,source.layout.channels,encoding)
                    target=package_path(root,a.path)
                    if target.exists():require(file_hash(target)==sha,'Unindexed immutable master is corrupt')
                    else:publication.publish_file(path,a.path)
                    artifacts.append(a)
                require(runtime_identity()==recipe.runtime_id,'Runtime changed during mastering')
                new=MasterManifest(recipe.identity,tuple(artifacts));publication.commit(new);return new
            finally:publication.finish(old)


class MasteringConfig(Config):
    def get_engine_class(self):return MasteringEngine
    def get_meter_class(self):return MasterInputMeter
    def get_meter_options(self):return MeterOptions()
    def get_mastering_options(self):return MasteringOptions()
    def configure(self):
        super().configure();self.register_instance(MeterOptions,self.get_meter_options());self.register_instance(MasteringOptions,self.get_mastering_options())
        self.register(MasterInputMeter,self.get_meter_class(),singleton=True)
        self.register(MasteringEngine,self.get_engine_class(),singleton=True);self.register(MasteringService,MasteringService,singleton=True)


class MasteringPackage:
    """An immutable saved post-mix revision with independently rebuildable delivery."""
    def __init__(self,path,config_type=MasteringConfig):self.path,self.config_type=Path(path),config_type
    def _service(self):return get_injector(self.config_type()).inject(MasteringService)
    def initialize(self,id,*,source_package,mix_id='console-original',settings=MasteringSettings()):return self._service().initialize(self.path,id,source_package,mix_id,settings)
    def build(self):return self._service().build(self.path)
    def verify(self):return self._service().verify(self.path)
    def clean(self):return self._service().clean(self.path)


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    for command in ('init','build','verify','clean'):
        p=sub.add_parser(command);p.add_argument('package',type=Path)
        if command in ('init','build'):p.add_argument('--ffmpeg',default='ffmpeg')
        if command=='init':
            p.add_argument('--id',required=True);p.add_argument('--source-package',type=Path,required=True)
            p.add_argument('--mix-id',default='console-original');p.add_argument('--settings',type=Path)
    args=parser.parse_args()
    class CLIConfig(MasteringConfig):
        def get_meter_options(self):return MeterOptions(getattr(args,'ffmpeg','ffmpeg'))
    package=MasteringPackage(args.package,CLIConfig)
    if args.command=='init':
        settings=MasteringSettings.from_dict(read_json(args.settings)) if args.settings else MasteringSettings()
        package.initialize(args.id,source_package=args.source_package,mix_id=args.mix_id,settings=settings)
    elif args.command=='build':package.build()
    elif args.command=='clean':print('Removed',package.clean(),'generated master artifacts')
    report=package.verify();print(json.dumps(report,indent=2))
    return 0 if report['complete'] or args.command in ('init','clean') else 1


if __name__=='__main__':raise SystemExit(main())
