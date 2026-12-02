"""Explicitly record a bounded fifteen-second Porchlight excerpt in the padded booth.

This is audio production, separate from the retained-only video proof. Output must
be a new directory. All authoring inputs are copied alongside the observation bundle.
"""
import argparse,json,shutil
from pathlib import Path
from pyiv import get_injector
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.room_capture import RoomScene,RoomCaptureConfig
from submediant.equipment_observations import EquipmentObservationConfig,EquipmentObservationRecorder

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=ROOT/'build/static-plate-example');args=parser.parse_args()
    output=args.output.resolve();output.mkdir(parents=True)
    song=json.loads((ROOT/'examples/performance/slide-study.song.json').read_text());stop=24000*15
    song['title']='Porchlight / first fifteen seconds in the padded booth';song['durationFrames']=stop
    for part in song['parts']:
        if part.get('strums') or part.get('events'):raise ValueError('Example excerpt expects the checked-in note-only Porchlight score')
        part['notes']=[n for n in part['notes'] if n['startFrame']+n['durationFrames']<=stop]
    (output/'song.json').write_text(json.dumps(song,indent=2)+'\n')
    for source,name in ((ROOT/'studios/padded-booth-guitar.equipment.json','studio.json'),(ROOT/'studios/rooms/padded-booth.room.json','room.json'),(ROOT/'examples/performance/cedar.binding.json','binding.json')):shutil.copyfile(source,output/name)
    scene=RoomScene.load(output/'room.json');studio=RoomCaptureConfig().compile(EquipmentStudioDefinition.load(output/'studio.json'),scene)
    session=EquipmentStudio(studio).session(MusicalSong.load(output/'song.json'),PerformanceBinding.load(output/'binding.json'))
    recorder=get_injector(EquipmentObservationConfig()).inject(EquipmentObservationRecorder);prepared=recorder.prepare(session,scene)
    recorder.record(session,prepared,output/'observations',output/'source.wav',protected=tuple(output/name for name in ('song.json','studio.json','room.json','binding.json')))
    print(json.dumps(dict(status='recorded',audioExecutions=1,observations=str(output/'observations'),audio=str(output/'source.wav'))))


if __name__=='__main__':main()
