#!/usr/bin/env python3
"""One ensemble take, two fresh-process room captures, original observation replay."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
import numpy as np
from submediant import EquipmentStudioDefinition
from submediant.component_model import SignalRef
from submediant.equipment_model import Endpoint
from submediant.production_audio import file_hash
from submediant.production_storage import read_json,write_json,package_path
from submediant.room_capture import RoomScene,RoomCaptureConfig
from submediant.source_takes import SourceTakePackage
from submediant.source_capture import RetainedCapturePackage
from check_room_comparison import compiled_document

ROOT=Path(__file__).resolve().parents[1]
ROOMS=('rickshaw-stop','abbey-road-studio-two')


def guarded(root):
    """This process never executes the performance renderer or a source factory."""
    from submediant.performance_execution import PerformanceRenderer
    from submediant.equipment_dsp import GuitarFactory,DrumKitFactory,PercussionKitFactory,AmplifierFactory,CabinetFactory
    from submediant.cedar_native import PhysicalCedarFactory
    take=SourceTakePackage(root/'take');rows={}
    original=read_json(take.path/'manifest.json')
    with ExitStack() as guards:
        for cls,method in ((PerformanceRenderer,'render'),*((c,'create') for c in (GuitarFactory,DrumKitFactory,PercussionKitFactory,AmplifierFactory,CabinetFactory,PhysicalCedarFactory))):
            guards.enter_context(patch.object(cls,method,side_effect=AssertionError('Source execution forbidden in recapture process')))
        with take.open_view() as result:
            # A real panel image uses exact retained observations, not an envelope substitute.
            service=take._service();session=service._session(take.path,service._open(take.path)[0])
            session.video.boards.create(result,session.song.title,session.plan.effective_studio,None,session.studio.skin).frame(6,6).save(root/'retained-components.png')
            original_mics={d.id:result.signals[SignalRef((d.id,),'out')][:] for d in session.studio.devices if d.KIND=='room-microphone'}
        for name in ROOMS:
            package=RetainedCapturePackage(root/name)
            recipe=package.initialize(name,source_take=take.path,studio=root/(name+'.json'))
            first=package.build(source_take=take.path)
            if name==ROOMS[0]:
                for a in first.artifacts:
                    if a.role=='capture' and a.subject in original_mics:
                        np.testing.assert_allclose(np.load(package_path(package.path,a.path)),original_mics[a.subject],atol=2e-12,rtol=0)
            hashes={a.id:a.sha256 for a in first.artifacts};package.clean()
            rebuilt=package.build(source_take=take.path)
            assert hashes=={a.id:a.sha256 for a in rebuilt.artifacts}
            rows[name]=dict(captureId=recipe.capture_id,artifacts=hashes,complete=package.verify()['complete'])
        assert original==read_json(take.path/'manifest.json')
        assert all(file_hash(package_path(take.path,a['path']))==a['sha256'] for a in original['artifacts'])
    write_json(root/'verification.json',dict(freshProcess=True,sourceExecutionBlocked=True,sourceUnchanged=True,
        originalObservationReplay=True,cleanRebuildIdentical=True,sampleRate=24000,rooms=rows))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/retained-performance')
    parser.add_argument('--profile',choices=('ensemble','drum-close-overhead'),default='ensemble')
    parser.add_argument('--capture-process',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args();root=args.output_dir.resolve()
    if args.capture_process:guarded(root);return
    root.mkdir(parents=True,exist_ok=False)
    drum_study=args.profile=='drum-close-overhead'
    stem='drum-kit-close-overhead' if drum_study else 'session-ensemble'
    template_path=ROOT/'studios'/(stem+'.equipment.json')
    template=EquipmentStudioDefinition.load(template_path);raw=read_json(template_path)
    for name in ROOMS:
        scene=RoomScene.load(ROOT/'studios/rooms'/(name+('-drum-close-overhead' if drum_study else '')+'.room.json'))
        config=RoomCaptureConfig();compiled=config.compile(template,scene)
        write_json(root/(name+'.json'),compiled_document(raw,compiled))
        config.illustrate(scene,compiled,root/(name+'-room.png'),protected_inputs=(template_path,))
    take=SourceTakePackage(root/'take')
    take.initialize('ensemble-take',song=ROOT/'examples/performance'/(stem+'.song.json'),studio=root/(ROOMS[0]+'.json'),
        binding=ROOT/'examples/performance'/(stem+'.binding.json'),direct_inputs=() if drum_study else (Endpoint('rhythm','out'),))
    print('Synthesizing ensemble once',flush=True);take.build()
    subprocess.run([sys.executable,str(Path(__file__).resolve()),'--output-dir',str(root),'--capture-process'],check=True)
    print(root/'verification.json',flush=True)


if __name__=='__main__':main()
