"""A physical-coordinate room schematic, separate from compact equipment panels."""
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import tempfile
from .component_model import require,integer,identity
from .output_paths import check_output_paths


@dataclass(frozen=True)
class RoomIllustrationOptions:
    """Pixel dimensions for a labelled overhead view; never acoustic parameters."""
    width: int=1400
    height: int=1000
    def __post_init__(self):
        integer(self.width,1200,2400,'room image width');integer(self.height,900,1800,'room image height')


class RoomIllustrator:
    """Draw a compiler-validated recording arrangement without executing audio."""
    implementation_id='submediant.room-overhead-illustration-v1'
    def render(self,scene,recording,compiler,path,options=RoomIllustrationOptions(),*,protected_inputs=()):
        from .room_capture_model import RoomMicrophoneDefinition
        from .microphone_model import MicrophoneDefinition,MicrophoneArrival
        from dataclasses import replace,fields
        # Recover a direct template only to validate the scene's resolved paths.
        # The actual drawing and recorded identity use the supplied recording.
        mics={m.id:m for m in scene.microphones}
        direct=[]
        for d in recording.devices:
            if isinstance(d,RoomMicrophoneDefinition):
                require(d.id in mics,'Room image microphone inventory disagrees')
                arrivals=tuple(MicrophoneArrival(a.id,a.source,1,0) for a in d.arrivals)
                values={f.name:getattr(d,f.name) for f in fields(MicrophoneDefinition) if f.name!='arrivals'}
                if d.model_version=='3':
                    values['model_version']='2'
                direct.append(MicrophoneDefinition(**values,arrivals=arrivals))
            else:direct.append(d)
        template=replace(recording,devices=tuple(direct))
        expected=compiler.compile(template,scene)
        require(identity(expected)==identity(recording),'Room image scene/compiler differs from the recorded arrangement')
        require(isinstance(options,RoomIllustrationOptions),'Expected typed room illustration options')
        check_output_paths(protected_inputs,[path])
        from PIL import Image,ImageDraw,ImageFont,PngImagePlugin
        image=Image.new('RGB',(options.width,options.height),'#15232e');draw=ImageDraw.Draw(image)
        font=ImageFont.load_default(size=18);small=ImageFont.load_default(size=15);heading=ImageFont.load_default(size=27)
        draw.text((36,26),scene.id+' / room arrangement',fill='#f6e5bd',font=heading)
        draw.text((36,65),'Overhead schematic · authored approximation · physical coordinates, not panel layout',fill='#bdd3df',font=small)
        legend_x=options.width-490;left=80;top=140;available_width=legend_x-left-70;available_height=options.height-top-95
        scale=min(available_width/scene.room.size.x,available_height/scene.room.size.y)
        room_width=scene.room.size.x*scale;room_height=scene.room.size.y*scale
        left+=(available_width-room_width)/2
        def xy(p):return (left+p.x*scale,top+p.y*scale)
        draw.rectangle((left,top,left+room_width,top+room_height),fill='#334751',outline='#d0b27b',width=4)
        for value in range(1,math.ceil(scene.room.size.x)):
            x=left+value*scale;draw.line((x,top,x,top+room_height),fill='#405660')
        for value in range(1,math.ceil(scene.room.size.y)):
            y=top+value*scale;draw.line((left,y,left+room_width,y),fill='#405660')
        draw.text((left,top-30),f'x: {scene.room.size.x:g} m (right)',font=font,fill='#e4d6ba')
        draw.text((left,top+room_height+16),f'y: {scene.room.size.y:g} m (down) / ceiling z: {scene.room.size.z:g} m',font=small,fill='#e4d6ba')
        # Source and microphone badges are keyed to a legend to avoid overlapping labels.
        for i,source in enumerate(scene.sources,1):
            x,y=xy(source.position);draw.rectangle((x-9,y-9,x+9,y+9),fill='#eeb865')
            draw.text((x+12,y-20),'S'+str(i),fill='#ffe2a3',font=small)
        for i,mic in enumerate(scene.microphones,1):
            x,y=xy(mic.position);draw.ellipse((x-7,y-7,x+7,y+7),fill='#6de0d8')
            v=mic.forward;horizontal=math.hypot(v.x,v.y);full=math.hypot(*v.xyz)
            if horizontal>1e-12:
                dx,dy=32*v.x/full,32*v.y/full;end=(x+dx,y+dy)
                draw.line((x,y,*end),fill='#6de0d8',width=3)
                ux,uy=v.x/horizontal,v.y/horizontal
                draw.polygon((end,(end[0]-8*ux+5*uy,end[1]-8*uy-5*ux),(end[0]-8*ux-5*uy,end[1]-8*uy+5*ux)),fill='#6de0d8')
            else:draw.text((x+10,y+8),'+z' if v.z>0 else '-z',font=small,fill='#6de0d8')
            draw.text((x+12,y-18),'M'+str(i),fill='#adfff6',font=small)
        devices={d.id:d for d in recording.devices};y=130
        def line(text,color='#d6e2e6'):
            nonlocal y
            # Wrap measured text without clipping or shrinking.
            words=text.split();row=''
            for word in words:
                candidate=(row+' '+word).strip()
                if draw.textlength(candidate,font=small)>450 and row:
                    draw.text((legend_x,y),row,fill=color,font=small);y+=20;row=word
                else:row=candidate
            draw.text((legend_x,y),row,fill=color,font=small);y+=25
        line('SOURCES · squares are emission endpoints','#ffe2a3')
        for i,s in enumerate(scene.sources,1):line(f'S{i} {devices[s.source.device].label} / {s.source.device}:{s.source.port} · z={s.position.z:g} m')
        y+=8;line('MICROPHONES · arrows point toward capsule front','#adfff6')
        for i,m in enumerate(scene.microphones,1):
            d=devices[m.id];length=math.hypot(*m.forward.xyz);f=tuple(round(v/length,3) for v in m.forward.xyz)
            line(f'M{i} {d.label} · {d.pattern.value} · z={m.position.z:g} m · forward {f}')
        y+=8
        banded=scene.acoustics
        line('BOUNDARIES · absorption'+(' (low / mid / high)' if banded else ''),'#e4d6ba')
        for i,(name,surface) in enumerate(zip(('x-min','x-max','y-min','y-max','floor','ceiling'),scene.room.surfaces)):
            absorption='/'.join(f'{n:g}' for n in banded.surface_bands[i]) if banded else f'{surface.absorption:g}'
            line(f'{name}: {surface.label} / {absorption}')
        y+=8;line('1 m grid. +x right, +y down, +z above floor. Vertical pointing uses a z marker. No unauthored stage, balcony or treatment geometry is inferred.')
        require(y<options.height-30,'Room illustration legend exceeds canvas')
        metadata=dict(format='submediant.room-illustration',version=1,sceneId=identity(scene),captureId=identity(recording),
            compiler=compiler.implementation_id,renderer=self.implementation_id,options=dict(width=options.width,height=options.height),
            sources=[[s.source.device,s.source.port] for s in scene.sources],microphones=[m.id for m in scene.microphones],provenance=scene.provenance)
        metadata['illustrationId']=identity(metadata)
        info=PngImagePlugin.PngInfo();info.add_text('submediant',json.dumps(metadata,allow_nan=False))
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);handle,temporary=tempfile.mkstemp(prefix='.room-image-',suffix='.png',dir=path.parent);os.close(handle)
        try:image.save(temporary,pnginfo=info);os.replace(temporary,path)
        finally:
            if Path(temporary).exists():Path(temporary).unlink()
        return metadata
