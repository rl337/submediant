"""Import one verified published mix without executing or requiring its ancestors."""
from contextlib import contextmanager
from dataclasses import dataclass
import json
from pathlib import Path
import numpy as np
from .component_model import require
from .production_model import BusLayout
from .production_audio import file_hash,open_audio
from .production_storage import package_path,package_lock,read_json,read_package,recover


@dataclass(frozen=True)
class MasterMixSelection:
    """Owned source lock protects this selection until its snapshot is copied."""
    package_format: str
    version: int
    package_id: str
    capture_id: str
    mix_id: str
    artifact_id: str
    path: Path
    sha256: str
    frames: int
    rate: int
    layout: BusLayout
    algorithmic_latency_frames: int
    settings_parent_verification: str
    settings_parent_digest: str
    recipe_json: str
    manifest_json: str


class MasterMixReader:
    """Validate metadata and the selected PCM, independent of capture runtimes."""
    @contextmanager
    def open(self,root,mix_id):
        root=Path(root)
        with package_lock(root):
            entries=[name for name in ('production.json','capture.json') if package_path(root,name).exists()]
            require(len(entries)==1,'Expected exactly one supported master-source entry document')
            header=read_json(package_path(root,entries[0]));kind=header.get('format')
            if kind=='submediant.production':
                from .production import _check_inventory,validate_capture_timing
                require(entries[0]=='production.json','Unexpected production entry location')
                recipe,manifest=read_package(root);_check_inventory(recipe,manifest);validate_capture_timing(root,recipe);recover(root,manifest)
                rate=recipe.sample_rate
            elif kind=='submediant.retained-capture':
                from .source_capture import read_retained_capture
                require(entries[0]=='capture.json','Unexpected retained-capture entry location')
                recipe,manifest=read_retained_capture(root);rate=recipe.rate
            else:raise ValueError('Unsupported master-source format')
            revision=next((m for m in manifest.mixes if m.id==mix_id),None)
            artifact=next((a for a in manifest.artifacts if a.role=='mix' and a.subject==mix_id),None)
            require(revision is not None and artifact is not None,'Selected mix has not been published')
            require(artifact.channels==revision.layout.channels,'Selected mix layout disagrees')
            tracks=recipe.tracks if kind=='submediant.production' else tuple(t for t in recipe.tracks if t.id in {s.capture for s in revision.strips})
            expected_frames=max(t.frames for t in tracks)+max(s.settings.tail_frames for s in revision.strips)
            require(artifact.frames==expected_frames,'Selected mix extent disagrees with capture/strip tails')
            used={s.capture for s in revision.strips}
            if kind=='submediant.retained-capture':
                latency={t.latency_frames for t in recipe.tracks if t.id in used}
            else:
                timing=next((s for s in recipe.inputs if s.role=='capture-timing'),None)
                latency={t['algorithmicLatencyFrames'] for t in read_json(package_path(root,timing.path))['tracks'] if t['id'] in used} if timing else {0}
            require(len(latency)==1,'Unaligned source capture timings')
            path=package_path(root,artifact.path)
            require(path.is_file() and file_hash(path)==artifact.sha256,'Selected mix is missing or corrupt')
            values=open_audio(path,artifact.frames,len(artifact.channels))
            try:
                for start in range(0,len(values),4096):require(np.isfinite(values[start:start+4096]).all(),'Nonfinite selected mix')
            finally:values._mmap.close()
            yield MasterMixSelection(kind,1,recipe.id,recipe.capture_id,mix_id,artifact.id,path,artifact.sha256,
                artifact.frames,rate,revision.layout,next(iter(latency)),
                'recorded_only' if kind=='submediant.production' else 'recomputed',artifact.parents[-1],
                json.dumps(recipe.to_dict(),sort_keys=True,allow_nan=False),json.dumps(manifest.to_dict(),sort_keys=True,allow_nan=False))
