"""Reproduce the accepted phrase through the current native Cedar instrument."""
import argparse,json,wave
from pathlib import Path
from hashlib import sha256
import numpy as np
from pyiv import get_injector
from submediant.cedar_native import PhysicalCedarFactory,availability
from submediant.equipment_dsp import CedarFactory
from submediant.equipment_model import SixStringCedarElectricDefinition,EquipmentStudioDefinition,MixerDefinition,Connection,Endpoint
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
from submediant.performance_model import Note,MusicalSong,MusicalPart,PerformanceBinding,PartAssignment
from submediant.component_model import InstrumentFamily,require
from scripts.auto_modeler import wav_file
ROOT=Path(__file__).resolve().parents[1]

def audition(output):
    require(not output.exists(),'Preserve existing release proof')
    source=ROOT/'build/physics-resonance/guitar'
    phrase=json.loads((ROOT/'build/cedar-two-path-v1/extended-phrase/manifest.json').read_text())
    notes=tuple(Note(**n) for n in phrase['notes']);d=SixStringCedarElectricDefinition('cedar','Cedar semi-hollow',level=1)
    studio=EquipmentStudioDefinition('cedar-release',(d,MixerDefinition('mix','Master')),(Connection(Endpoint('cedar','out'),Endpoint('mix','in')),),Endpoint('mix','out'))
    song=MusicalSong('Cedar accepted performance',phrase['frames'],(MusicalPart('guitar',InstrumentFamily.STRING,notes),))
    binding=PerformanceBinding((PartAssignment('guitar','cedar'),))
    factory=get_injector(EquipmentStudioConfig(song,studio,binding)).inject(CedarFactory)
    component=factory.create(d);frames=song.duration_frames+d.tail_frames
    signals=component.process(notes,{},frames).outputs
    with wave.open(str(source/'resonant.wav'),'rb') as f:
        require(f.getsampwidth()==4 and f.getnchannels()==1,'Expected accepted PCM32')
        pcm=f.readframes(f.getnframes())
    actual=np.rint(signals['out']*(2**31-1)).astype('<i4').tobytes()
    require(actual[:len(pcm)]==pcm and not np.any(signals['out'][len(pcm)//4:]),'Native Cedar changed accepted PCM')
    controls=availability(notes,component.profile)
    require([c.__dict__ for c in controls]==json.loads((source/'manifest.json').read_text())['controls'],'Accepted availability changed')
    output.mkdir(parents=True);wav_file(output/'cedar.wav',signals['out'],4)
    report=dict(accepted_pcm_prefix_exact=True,extra_tail_zero=True,frames=frames,gain=component.gain,
        implementation_identity=factory.implementation_identity(),controls=[c.__dict__ for c in controls],
        wav_sha256=sha256((output/'cedar.wav').read_bytes()).hexdigest())
    (output/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
    print(output/'cedar.wav',flush=True)

def video(output):
    from submediant.studio_video import VideoOptions
    from scripts.xylophone_equipment_study import verify_video
    from submediant.performance_model import BendPoint
    require(not output.exists(),'Preserve existing native proof');output.mkdir(parents=True)
    d=SixStringCedarElectricDefinition('cedar','Cedar / accepted physical model')
    notes=(Note('open',0,6000,40,.6,'string-1'),Note('bend',7000,7000,57,.6,'string-3',bends=(BendPoint(5000,2),)),Note('slide',14000,7000,62,.6,'string-3',slide_from='bend'))
    studio=EquipmentStudioDefinition('cedar-proof',(d,MixerDefinition('mix','Master')),(Connection(Endpoint('cedar','out'),Endpoint('mix','in')),),Endpoint('mix','out'))
    song=MusicalSong('Cedar native expression',24000,(MusicalPart('guitar',InstrumentFamily.STRING,notes),))
    binding=PerformanceBinding((PartAssignment('guitar','cedar'),))
    with EquipmentStudio(studio).session(song,binding).export(output/'cedar.wav',output/'cedar.mp4',options=VideoOptions(fps=12)) as result:
        report=dict(frames=result.frames,render_id=result.render_id,wav_sha256=result.wav_sha256)
    report.update(verify_video(output/'cedar.wav',output/'cedar.mp4',report['frames']))
    import subprocess
    subprocess.run(['ffmpeg','-v','error','-ss','0.5','-i',str(output/'cedar.mp4'),'-frames:v','1',str(output/'preview.png')],check=True)
    (output/'proof.json').write_text(json.dumps(report,indent=2)+'\n');print(output/'cedar.mp4',flush=True)


def main(argv):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    for name in ('audition','video'):
        command=sub.add_parser(name);command.add_argument('output',type=Path);command.add_argument('--ffmpeg',type=Path)
    a=p.parse_args(argv)
    if a.action=='audition':audition(a.output)
    else:
        from scripts.xylophone_equipment_study import encoder_path
        with encoder_path(a.ffmpeg):video(a.output)
