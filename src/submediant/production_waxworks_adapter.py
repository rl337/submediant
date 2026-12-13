"""Read-only adapter for the accepted Waxworks native scene-export JSON layout.

This is not native Waxworks support for production.handoff/1. It verifies the
Foley score's IDs/times and records explicit spatial/time mappings; it never
loads renderer Python, changes the scene or writes into the producer checkout.
"""
from fractions import Fraction
import math
from pathlib import Path
from .production_handoff import Artifact,ArtifactKey,ArtifactClock,CoordinateFrame,Handoff,ident
from .production_project import owned,read_json,file_hash,safe,write_new


def vector(value):
    if not isinstance(value,list) or len(value)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in value):raise ValueError('Expected finite three-dimensional scene vector')


def adapt_waxworks(manager,producer_root,project_id,edition,camera_path,layout_path,contacts_path,score_handoff,score_root,output,score_build_root=None,picture_rate=(24,1)):
    ident(project_id);ident(edition)
    manager.verify_handoff(score_handoff,score_root,score_build_root)
    source=Handoff.from_dict(read_json(Path(score_handoff)))
    nodes={a.key.identity:a for a in source.artifacts}
    candidates=[nodes[k.identity] for k in source.roots if nodes[k.identity].role=='score']
    if len(candidates)!=1:raise ValueError('Adapter requires one explicit source-score artifact')
    score_node=candidates[0]
    base=score_root if score_node.root=='project' else score_build_root
    score=read_json(owned(base,score_node.path))
    if score.get('format')!='submediant.local-foley-composition' or score.get('version')!=1:raise ValueError('Unsupported score format for this scene adapter')
    if score_node.clock is None or score_node.clock.origin!=0:raise ValueError('Score needs its explicit zero-origin timeline')
    clock=score_node.clock;duration=Fraction(score['durationFrames'],score['clockHz'])
    if clock.interval[1]-clock.interval[0]!=duration:raise ValueError('Score clock and source duration differ')
    picture=ArtifactClock(clock.timeline,picture_rate,0,1,clock.offset)
    frame_count=duration*Fraction(*picture.rate)
    if frame_count.denominator!=1:raise ValueError('Duration must cover a whole number of picture frames')
    root=Path(producer_root).absolute()
    paths={name:owned(root,path) for name,path in [('camera',camera_path),('layout',layout_path),('contacts',contacts_path)]}
    for p in paths.values():
        if p.stat().st_size>manager.workspace.max_bytes:raise ValueError('Scene export exceeds budget')
    camera=read_json(paths['camera']);layout=read_json(paths['layout']);contacts=read_json(paths['contacts'])
    if not isinstance(camera,list) or len(camera)!=int(frame_count)+1:raise ValueError('Camera samples must include both film boundary endpoints')
    for item in camera:vector(item['eye']);vector(item['target'])
    if layout.get('units')!='metres' or layout.get('up')!='Z':raise ValueError('Adapter expects the documented metre/Z-up export')
    objects=layout['objects']
    if len({v['source_id'] for v in objects})!=len(objects) or {v['source_id'] for v in objects}!={o['id'] for o in score['objects']}:raise ValueError('Scene object IDs differ from score')
    for item in objects:vector(item['position_m'])
    expected={e['id']:(e['impactFrame'],e.get('objectId',e.get('surfaceId'))) for e in score['impacts']+score['groundRain']['events']}
    actual={e['id']:(e['impactFrame'],e['source']) for e in contacts}
    if len(actual)!=len(contacts) or actual!=expected:raise ValueError('Scene contacts retime or reassign the score')
    for item in contacts:vector(item['contactPosition_m'])
    space=CoordinateFrame('metres','right-handed-z-up',(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1))
    produced=[]
    clocks=dict(camera=ArtifactClock(clock.timeline,picture.rate,0,int(frame_count),clock.offset),layout=None,contacts=ArtifactClock(clock.timeline,(score['clockHz'],1),0,score['durationFrames'],clock.offset))
    for name,path in paths.items():
        key=ArtifactKey('waxworks',project_id,edition,name,file_hash(path))
        produced.append(Artifact(key,path.relative_to(root).as_posix(),name,'waxworks.legacy-'+name+'-json/unversioned',source.roots,clocks[name],space))
    result=Handoff(tuple(a.key for a in produced),source.artifacts+tuple(produced),'Waxworks native-scene JSON adapter; not native production.handoff/1 support')
    result.validate()
    output=Path(output)
    if not output.is_absolute():output=manager.workspace.root/output
    output=safe(output,manager.workspace.root/'build');output.parent.mkdir(parents=True,exist_ok=True)
    write_new(output,result.to_dict())
    return dict(path=str(output),sha256=file_hash(output),adapter=result.adapter,verified_contacts=len(contacts),picture_frames=int(frame_count),source_score=score_node.key.to_dict(),roots=[k.to_dict() for k in result.roots])
