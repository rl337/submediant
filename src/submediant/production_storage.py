"""Constrained inventory paths, single-writer locks and recoverable publication."""
from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from .component_model import require
from .production_model import relative_path, ProductionRecipe, ProductionManifest
from .production_audio import file_hash, open_audio


def package_path(root,relative):
    relative_path(relative)
    root=Path(root)
    require(root.is_dir() and not root.is_symlink(),'Expected real package directory')
    p=root
    for part in relative.split('/'):
        p=p/part;require(not p.is_symlink(),'Package paths must not traverse symlinks')
    require(p.resolve().is_relative_to(root.resolve()),'Package path escapes root')
    return p


def read_json(path):
    require(path.stat().st_size<=4_000_000,'Metadata exceeds bounded size')
    return json.loads(path.read_text())


def write_json(path,data):path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def atomic_json(root,name,data):
    target=package_path(root,name)
    handle,tmp=tempfile.mkstemp(prefix='.metadata-',dir=root)
    try:
        with os.fdopen(handle,'w') as stream:
            stream.write(json.dumps(data,indent=2,allow_nan=False)+'\n');stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,target)
    finally:
        if Path(tmp).exists():Path(tmp).unlink()


@contextmanager
def package_lock(root):
    path=package_path(root,'.production.lock')
    try:handle=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:raise ValueError('Production package is busy; inspect a stale .production.lock before removing it') from None
    try:
        with os.fdopen(handle,'w') as stream:stream.write(str(os.getpid())+'\n')
        yield
    finally:path.unlink()


def read_package(root):
    recipe=ProductionRecipe.from_dict(read_json(package_path(root,'production.json')))
    manifest=ProductionManifest.from_dict(read_json(package_path(root,'manifest.json')))
    require(recipe.capture_id==manifest.capture_id and recipe.capture_recipe_id==manifest.capture_recipe_id,'Capture recipe changed')
    current={m.id:m for m in recipe.mixes}
    require(all(m.id in current and current[m.id]==m for m in manifest.mixes),'Existing mix revision was changed or removed')
    for source in recipe.inputs:
        path=package_path(root,source.path)
        require(path.is_file() and file_hash(path)==source.sha256,'Input snapshot missing or changed: '+source.role)
    return recipe,manifest


def artifact_status(root,artifact):
    path=package_path(root,artifact.path)
    if not path.exists():return 'missing'
    if not path.is_file() or file_hash(path)!=artifact.sha256:return 'corrupt'
    try:
        if artifact.role in ('capture','mix'):
            source=open_audio(path,artifact.frames,len(artifact.channels),mono=artifact.role=='capture')
            del source
    except (ValueError,OSError,EOFError):return 'corrupt'
    return 'valid'


def recover(root,manifest,*,max_outputs=72):
    journal=package_path(root,'.pending.json')
    if not journal.exists():return
    from .component_model import record
    data=read_json(journal);record(data,('stage','outputs'))
    require(isinstance(data['stage'],str) and re.fullmatch(r'\.stage-[a-z0-9_]+',data['stage']),'Invalid recovery stage')
    require(isinstance(data['outputs'],list) and len(data['outputs'])<=max_outputs,'Invalid recovery inventory')
    retained={a.path for a in manifest.artifacts}
    # Preflight every journal path before any deletion.
    outputs=[]
    for relative in data['outputs']:
        relative_path(relative,'artifacts');outputs.append((relative,package_path(root,relative)))
    stage=package_path(root,data['stage'])
    require(not stage.exists() or stage.is_dir(),'Invalid recovery directory')
    for relative,path in outputs:
        if relative not in retained and path.exists():
            require(path.is_file(),'Recovery output must be a file');path.unlink()
    if stage.exists():shutil.rmtree(stage)
    journal.unlink()


class Publication:
    """Owned stage; immutable outputs, then one atomic manifest switch."""
    def __init__(self,root,manifest_decoder=None,*,max_outputs=72):
        require(type(max_outputs) is int and 1<=max_outputs<=100000,'Invalid publication output bound')
        self.max_outputs=max_outputs
        self.manifest_decoder=manifest_decoder or ProductionManifest.from_dict
        self.root=Path(root);self.stage=Path(tempfile.mkdtemp(prefix='.stage-',dir=root));self.outputs=[]
        try:atomic_json(root,'.pending.json',dict(stage=self.stage.name,outputs=[]))
        except BaseException:
            shutil.rmtree(self.stage);raise
    def publish_file(self,source,relative):
        require(len(self.outputs)<self.max_outputs,'Publication output inventory exceeds bound')
        relative_path(relative,'artifacts');destination=package_path(self.root,relative)
        require(not destination.exists(),'Refusing to overwrite an immutable artifact')
        destination.parent.mkdir(parents=True,exist_ok=True)
        self.outputs.append(relative)
        atomic_json(self.root,'.pending.json',dict(stage=self.stage.name,outputs=self.outputs))
        # Link is atomic and refuses an existing destination; stage shares volume.
        os.link(source,destination)
    def commit(self,manifest):atomic_json(self.root,'manifest.json',manifest.to_dict())
    def finish(self,manifest):
        # Read the actual commit point, including an exception after replacement.
        current=self.manifest_decoder(read_json(package_path(self.root,'manifest.json')))
        recover(self.root,current,max_outputs=self.max_outputs)
