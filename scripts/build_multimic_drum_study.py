#!/usr/bin/env python3
"""Author a separate close/overhead arrangement; preserve the one-kit-mic example."""
from copy import deepcopy
import math
from pathlib import Path
from submediant.production_storage import read_json,write_json
from submediant import EquipmentStudioDefinition
from submediant.room_capture import RoomScene,RoomCaptureConfig

ROOT=Path(__file__).resolve().parents[1]


def main():
    original=read_json(ROOT/'studios/session-ensemble.equipment.json')
    base_scene=read_json(ROOT/'studios/rooms/rickshaw-stop.room.json')
    sources=[]
    kit_positions=(('kick',(3.5,1.8,1.65)),('snare',(3,1.8,2.15)),('high-tom',(3.4,1.65,2.2)),
        ('low-tom',(3.9,1.65,2.2)),('floor-tom',(4.2,1.5,2)),('hi-hat',(2.6,2,2.35)),
        ('crash',(3,1.25,2.8)),('ride',(4.2,1.35,2.8)))
    sources.extend(dict(source=['drums',voice],positionM=list(position)) for voice,position in kit_positions)
    mics=[]
    mics.extend(dict(id=id_,positionM=list(position),forward=list(forward)) for id_,position,forward in (
        ('kick-mic',(3.5,2.1,1.65),(0,-1,0)),('snare-mic',(3,2,2.25),(0,-1,-.5)),
        ('overhead-left',(2.7,1.6,3.4),(0,0,-1)),('overhead-right',(4.3,1.6,3.4),(0,0,-1))))
    doc=deepcopy(original);doc['id']='drum-kit-close-overhead';doc['layoutWidth']=3300;doc.pop('layoutTensions',None)
    doc['emitters']=[dict(source=s['source'],room='live-room') for s in sources]
    old_mics={d['id']:d for d in original['devices'] if d['kind']=='microphone'}
    mic_defs=[]
    for m in mics:
        d=deepcopy(old_mics.get(m['id'],old_mics['drums-mic']));d['id']=m['id']
        if m['id'] not in old_mics:
            d['label']=m['id'].replace('-',' ').title();d['pattern']='cardioid';d.pop('parameterBindings',None)
            d['lowCutHz']=20 if m['id']=='kick-mic' else 80;d['highCutHz']=10000
        d['arrivals']=[]
        for i,s in enumerate(sources):
            delta=[a-b for a,b in zip(s['positionM'],m['positionM'])];distance=math.hypot(*delta);norm=math.hypot(*m['forward'])
            cosine=sum(a*b for a,b in zip(delta,m['forward']))/(distance*norm)
            d['arrivals'].append(dict(id='source-'+str(i+1),source=s['source'],distanceM=round(distance,2),angleDegrees=round(math.degrees(math.acos(max(-1,min(1,cosine)))))))
        mic_defs.append(d)
    console=deepcopy(next(d for d in doc['devices'] if d['kind']=='stereo-mixer'))
    console['channels']=[]
    console['parameterBindings']=[]
    console['channels'].extend(dict(id=id_,label=id_.replace('-',' ').title(),gain=gain,left=left,right=right) for id_,gain,left,right in (
        ('kick',.22,.7,.7),('snare',.2,.7,.7),('overhead-left',.45,1,.15),('overhead-right',.45,.15,1)))
    console['parameterBindings']=[dict(child=c['id'],parameter=parameter,value=value) for c in console['channels']
        for parameter,value in (('low',0),('mid',0),('high',0),('input_db',0),('trim',1))]
    doc['devices']=[d for d in doc['devices'] if d['id']=='drums']+mic_defs+[console]
    doc['connections']=[]
    doc['connections'].extend(dict(source=[mic,'out'],target=['mix',channel]) for mic,channel in (
        ('kick-mic','kick'),('snare-mic','snare'),('overhead-left','overhead-left'),('overhead-right','overhead-right')))
    score=read_json(ROOT/'examples/performance/session-ensemble.song.json')
    score['title']='Rock kit / close and overhead';score['durationFrames']=24000*8
    score['parts']=[p for p in score['parts'] if p['id']=='drums']
    score['parts'][0]['events']=[e for e in score['parts'][0]['events'] if e['frame']<score['durationFrames']]
    write_json(ROOT/'examples/performance/drum-kit-close-overhead.song.json',score)
    write_json(ROOT/'examples/performance/drum-kit-close-overhead.binding.json',dict(format='submediant.binding',version=1,assignments=[dict(part='drums',device='drums')]))
    template=EquipmentStudioDefinition.from_dict(doc)
    write_json(ROOT/'studios/drum-kit-close-overhead.equipment.json',doc)
    for name in ('rickshaw-stop','abbey-road-studio-two'):
        scene=read_json(ROOT/'studios/rooms'/(name+'.room.json'));scene['id']=name+'-drum-close-overhead'
        scene['sources']=deepcopy(sources);scene['microphones']=deepcopy(mics)
        if name=='abbey-road-studio-two':
            # Translate the same stage-relative arrangement to the authored studio
            # origin; source/mic offsets and axes remain performance-owned.
            for placement in (*scene['sources'],*scene['microphones']):
                placement['positionM']=[placement['positionM'][0]+3,placement['positionM'][1]+3,placement['positionM'][2]-1.2]
            # Each preset owns its own copy of the arrangement.
        scene['provenance']+=' Close/overhead variant: eight kit voices are independent point emitters; these placements and microphone choices are authored, not measured. Aggregate kit out is excluded to avoid double counting.'
        path=ROOT/'studios/rooms'/(scene['id']+'.room.json');write_json(path,scene)
        compiled=RoomCaptureConfig().compile(template,RoomScene.load(path))
        RoomCaptureConfig().illustrate(RoomScene.load(path),compiled,ROOT/'build/multimic-arrangement'/(name+'.png'))
        print(path)


if __name__=='__main__':main()
