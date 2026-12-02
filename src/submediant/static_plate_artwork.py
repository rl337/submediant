"""Pure retained-data plate painters; no sessions, factories or room compilation."""
from dataclasses import dataclass
from html import escape
import json,math
from .component_model import require,identity,Direction,PortKind
from .equipment_representation import EquipmentViewRenderer,ViewTypography
from .equipment_representation_model import EquipmentViewOptions
from .static_plate_model import EquipmentPlate,RoomPlate
from .observation_views import RetainedEquipmentView
from .observation_plan_model import SnapshotRequirement,SnapshotKind,ObservationStageKind
from .room_capture import RoomScene


def audio_ancestors(reader,stage):
    reader.check();require(stage in reader.fragments,'Selected audio stage is not completed')
    result=set();todo=[stage]
    while todo:
        id=todo.pop()
        if id in result:continue
        result.add(id);todo.extend(p for p,h in reader.fragments[id].parents)
    return frozenset(result)


@dataclass(frozen=True)
class PlateArtwork:
    svg: str
    metadata_json: str
    @property
    def metadata(self):return json.loads(self.metadata_json)


class StaticPlateArtwork:
    implementation_id='submediant.retained-static-plates-v1'
    def __init__(self,equipment: EquipmentViewRenderer,typography: ViewTypography):self.equipment,self.typography=equipment,typography
    def render(self,reader,plate,output,*,audio_stage):
        lineage=audio_ancestors(reader,audio_stage)
        require(self.typography.width(plate.title)+48<=output.width,'Plate title exceeds readable width')
        if isinstance(plate,EquipmentPlate):
            view=RetainedEquipmentView.from_reader(reader,rate=plate.observation_rate,stage_ids=lineage,output_stage=audio_stage)
            rendered=self.equipment.render(view,plate.requests,EquipmentViewOptions(output.width,output.height,plate.start_sample,plate.stop_sample),routes=plate.routes)
            caption=f'Static snapshot / samples {plate.start_sample}:{plate.stop_sample} @ {plate.observation_rate} Hz'
            require(self.typography.width(caption)+48<=output.width,'Static observation caption exceeds width')
            svg=rendered.svg.replace('RETAINED EQUIPMENT / READ-ONLY',escape(plate.title),1)
            svg=svg.replace('Audio '+view.render_id[:12],escape(caption),1)
            data=dict(kind='equipment',view=plate.view.value,exposure=rendered.manifest,observation=dict(start=plate.start_sample,stop=plate.stop_sample,rate=plate.observation_rate,temporalMeaning='held static snapshot, not live activity'))
        else:
            require(isinstance(plate,RoomPlate),'Unsupported static plate definition')
            svg,data=self._room(reader,plate,output,lineage)
        metadata=dict(format='submediant.static-plate',version=1,renderer=self.implementation_id,id=plate.id,title=plate.title,
                      sourcePlan=reader.plan.acquisition_id,audioStage=audio_stage,ancestors={s:reader.fragments[s].identity for s in sorted(lineage)},
                      size=dict(width=output.width,height=output.height),content=data,fontSha256=self.typography.identity)
        return PlateArtwork(svg,json.dumps(metadata,allow_nan=False,sort_keys=True))
    def _room(self,reader,plate,output,lineage):
        offers={a.id:a for a in reader.plan.acquisitions}
        require(plate.geometry in offers and plate.capture in offers,'Room plate requires retained geometry and capture')
        geometry,capture=offers[plate.geometry],offers[plate.capture]
        require(isinstance(geometry.data,SnapshotRequirement) and geometry.data.kind is SnapshotKind.GEOMETRY and
                isinstance(capture.data,SnapshotRequirement) and capture.data.kind is SnapshotKind.ROUTING,'Room plate snapshot meanings differ')
        require(geometry.subject.stage==capture.subject.stage and geometry.subject.stage.kind is ObservationStageKind.CAPTURE and geometry.subject.stage.id in lineage,'Room/capture is unrelated to selected audio ancestry')
        retained={d.acquisition.id for d in reader.descriptors}
        require(plate.geometry in retained and plate.capture in retained,'Required room/capture snapshots are unavailable')
        scene=RoomScene.from_dict(reader.snapshot(plate.geometry)['scene']);scene_id=identity(scene)
        observed=reader.snapshot(plate.capture);mics=observed.get('capture')
        require(isinstance(mics,list) and {m['id'] for m in mics}=={m.id for m in scene.microphones} and all(m.get('scene_id')==scene_id for m in mics),'Retained microphone geometry/scene identity mismatch')
        timings=[d.acquisition.timeline for d in reader.descriptors if d.acquisition.subject.stage==capture.subject.stage and d.acquisition.timeline is not None]
        require(timings and all(t.physical_timing_id==scene_id for t in timings),'Retained capture timing belongs to another scene')
        view=RetainedEquipmentView.from_reader(reader,rate=timings[0].production_rate,stage_ids=lineage,output_stage=capture.subject.stage.id)
        # Capture output provenance may be selected for this descriptive validation;
        # no capture execution occurs, and the final audio ancestry was checked above.
        devices={d.id:d for d in view.studio.devices}
        for source in scene.sources:
            require(source.source.device in devices,'Room source has no retained equipment')
            port=devices[source.source.device].component.port(source.source.port)
            require(port.kind is PortKind.AUDIO and port.direction is Direction.OUTPUT,'Room emitter is not an audio output')
        for mic in scene.microphones:require(mic.id in devices and devices[mic.id].pattern is not None,'Room microphone has no retained polar pattern')
        w,h=output.width,output.height;font=escape(self.typography.load().getname()[0],quote=True);size=self.typography.options.size
        out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',f'<rect width="{w}" height="{h}" fill="white"/>',f'<g font-family="{font}" font-size="{size}" fill="black" stroke="none">']
        def text(x,y,s):out.append(f'<text x="{x:g}" y="{y:g}">{escape(str(s))}</text>')
        text(24,28,plate.title);text(24,52,'Authored room geometry / overhead schematic / static view')
        legend_x=max(w//2,380);available_w=legend_x-120;available_h=h-220
        require(available_w>100 and available_h>100,'Room plate has insufficient readable space')
        scale=min(available_w/scene.room.size.x,available_h/scene.room.size.y)
        left=70+(available_w-scene.room.size.x*scale)/2;top=130
        rw,rh=scene.room.size.x*scale,scene.room.size.y*scale
        out.append(f'<rect x="{left:g}" y="{top:g}" width="{rw:g}" height="{rh:g}" fill="none" stroke="black" stroke-width="2"/>')
        text(left,top-30,f'+x right / width {scene.room.size.x:g} m');text(left,top+rh+28,f'+y down / depth {scene.room.size.y:g} m')
        rows=[f'Room: {scene.id}',f'Ceiling: z={scene.room.size.z:g} m / +z above floor','Sources / emission endpoints']
        marks=[]
        def xy(p):return left+p.x*scale,top+p.y*scale
        for i,s in enumerate(scene.sources,1):
            x,y=xy(s.position);label='S'+str(i);marks.append((x,y,label))
            out.append(f'<rect x="{x-5:g}" y="{y-5:g}" width="10" height="10" fill="black"/>');text(x+10,y-10,label)
            rows.append(f'{label} {s.source.device}:{s.source.port} / z={s.position.z:g} m')
        rows.append('Microphones / capsule front direction')
        for i,m in enumerate(scene.microphones,1):
            x,y=xy(m.position);label='M'+str(i);marks.append((x,y,label))
            out.append(f'<circle cx="{x:g}" cy="{y:g}" r="5" fill="white" stroke="black"/>');text(x+10,y-10,label)
            norm=math.hypot(*m.forward.xyz);dx,dy=36*m.forward.x/norm,36*m.forward.y/norm
            if math.hypot(dx,dy)>1e-10:
                out.append(f'<path d="M{x:g} {y:g} l{dx:g} {dy:g}" stroke="black" stroke-width="2"/>')
                ex,ey=x+dx,y+dy;length=math.hypot(dx,dy);ux,uy=dx/length,dy/length
                out.append(f'<path d="M{ex-7*ux+4*uy:g} {ey-7*uy-4*ux:g} L{ex:g} {ey:g} L{ex-7*ux-4*uy:g} {ey-7*uy+4*ux:g}" fill="none" stroke="black"/>')
            else:text(x+10,y+20,'+z' if m.forward.z>0 else '-z')
            f=tuple(round(v/norm,3) for v in m.forward.xyz)
            rows.extend((f'{label} {m.id} / {devices[m.id].pattern.value}',f'z={m.position.z:g} m / forward {f}'))
        rows.append('Boundaries / broadband energy absorption')
        rows.extend(f'{name}: {s.label} / {s.absorption:g}' for name,s in zip(('x-min','x-max','y-min','y-max','floor','ceiling'),scene.room.surfaces))
        # Fail rather than obscure overlapping labels/markers or shrink the legend.
        for i,(x,y,label) in enumerate(marks):
            require(left+8<=x<=left+rw-60 and top+26<=y<=top+rh-8,'Room marker/label is too close to a boundary for this view')
            for ox,oy,other in marks[:i]:require(math.hypot(x-ox,y-oy)>=48,'Room markers overlap at this output size; author another view')
        y=100;line_width=w-legend_x-24
        for row in rows:
            words=row.split();line=''
            for word in words:
                candidate=(line+' '+word).strip()
                if self.typography.width(candidate)>line_width:
                    require(line,'Room legend word exceeds readable width');text(legend_x,y,line);y+=24;line=word
                else:line=candidate
            require(self.typography.width(line)<=line_width,'Room legend exceeds width');text(legend_x,y,line);y+=24
        require(y<h-75,'Room legend exceeds readable height; select another size or view')
        text(24,h-46,'Positions and effective materials are authored approximations; no unauthored props are inferred.')
        text(24,h-22,'Source scene '+scene_id[:16]);out.append('</g></svg>')
        return ''.join(out),dict(kind='room',view='physical-environment',sceneId=scene_id,captureFragment=reader.fragments[capture.subject.stage.id].identity,geometryAcquisition=plate.geometry,captureAcquisition=plate.capture,provenance=scene.provenance)
