#!/usr/bin/env python3
"""Capture one saved guitar emission in padded and reflective booth controls."""
import argparse
from dataclasses import replace
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from submediant import EquipmentStudioDefinition
from submediant.room_capture import RoomScene,RoomSurface,RoomCaptureConfig
from submediant.source_takes import SourceTakePackage
from submediant.source_capture import RetainedCapturePackage
from submediant.production_storage import read_json,write_json,package_path
from submediant.production_audio import file_hash
from submediant.component_model import identity
from submediant.production import _listening
from submediant.production_model import BusLayout
from check_room_comparison import compiled_document

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/padded-booth-study')
    args=parser.parse_args();root=args.output_dir.resolve();root.mkdir(parents=True,exist_ok=False)
    studio_path=ROOT/'studios/padded-booth-guitar.equipment.json'
    template=EquipmentStudioDefinition.load(studio_path);raw=read_json(studio_path)
    scene=RoomScene.load(ROOT/'studios/rooms/padded-booth.room.json')
    control=replace(scene,id='reflective-booth-control',provenance='Analytic control: same authored booth geometry and placements; all boundary absorption set to zero. No measured room claim.',room=replace(scene.room,surfaces=tuple(RoomSurface(s.label,0) for s in scene.room.surfaces)))
    take=SourceTakePackage(root/'take');take.initialize('booth-emission',studio=studio_path,
        song=ROOT/'examples/performance/padded-booth-guitar.song.json',binding=ROOT/'examples/performance/padded-booth-guitar.binding.json')
    saved=take.build();rows=[];(root/'room-scenes').mkdir()
    from submediant.performance_execution import PerformanceRenderer
    from submediant.equipment_dsp import GuitarFactory,AmplifierFactory
    with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('source rerendered')),patch.object(GuitarFactory,'create',side_effect=AssertionError('guitar rerendered')),patch.object(AmplifierFactory,'create',side_effect=AssertionError('amp rerendered')):
        for current in (scene,control):
            authored=deepcopy(read_json(ROOT/'studios/rooms/padded-booth.room.json'))
            authored['id']=current.id;authored['provenance']=current.provenance
            authored['surfaces']=[dict(label=s.label,absorption=s.absorption) for s in current.room.surfaces]
            scene_path=root/'room-scenes'/(current.id+'.room.json');write_json(scene_path,authored)
            assert identity(RoomScene.load(scene_path))==identity(current)
            compiled=RoomCaptureConfig().compile(template,current);path=root/(current.id+'.json')
            write_json(path,compiled_document(raw,compiled))
            RoomCaptureConfig().illustrate(current,compiled,root/(current.id+'.png'),protected_inputs=(path,studio_path,scene_path))
            recording=RetainedCapturePackage(root/current.id);recording.initialize(current.id,source_take=take.path,studio=path)
            manifest=recording.build(source_take=take.path);assert recording.verify()['complete']
            mixed=next(a for a in manifest.artifacts if a.role=='mix')
            gain=_listening(root/(current.id+'-listening.wav'),package_path(recording.path,mixed.path),mixed.frames,BusLayout.STEREO)
            hashes={a.id:a.sha256 for a in manifest.artifacts};recording.clean()
            assert hashes=={a.id:a.sha256 for a in recording.build(source_take=take.path).artifacts}
            rows.append(dict(id=current.id,mixSha256=mixed.sha256,listeningGain=gain,
                roomScene=dict(role='room-authoring',path=str(scene_path.relative_to(root)),sha256=file_hash(scene_path),identity=identity(current)),
                recording=dict(role='compiled-recording',path=str(path.relative_to(root)),sha256=file_hash(path))))
    assert all(file_hash(package_path(take.path,a.path))==a.sha256 for a in saved.artifacts)
    write_json(root/'verification.json',dict(sourceUnchanged=True,sourceExecutionBlockedDuringRecapture=True,cleanRebuildIdentical=True,
        sampleRate=24000,comparisons=rows,scope='Authored broadband early reflections; no wall transmission or measured isolation. PCM16 listening derivatives, not release masters. Typed Performance composition is not implemented.'))
    print(root/'verification.json',flush=True)


if __name__=='__main__':main()
