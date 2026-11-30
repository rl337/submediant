"""Skin-owned equipment painting. Geometry, values and signal semantics stay in the model."""
from abc import ABC,abstractmethod
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from .performance_layout import Rect
from .component_model import DisplayOrientation,StereoLevelDisplay
from dataclasses import dataclass
from hashlib import sha256
import math
import textwrap
import numpy as np

from .skin_model import SkinDefinition,SkinStyle
from .component_model import DisplayKind,NumericControlKind,PortKind,Presentation,require


def rms_peak(values):
    peak=float(np.max(np.abs(values),initial=0))
    rms=peak*min(1.,float(np.sqrt(np.mean((values/peak)**2)))) if peak else 0.
    return rms,peak


def metric_text(db,peak):
    # A bounded metric envelope covers every finite double, without parsing or
    # rounding declared parameter values. Scientific peaks remain <=10 chars.
    peak_text=f'{peak:.3e}' if peak>=1000 or 0<peak<.001 else f'{peak:.3f}'
    return f'{db:.1f}',peak_text


def compact_rms_text(rms):
    from .ranged_values import FixedRange
    percent=rms*100 if rms<=9.99 else float('inf')
    if percent<=9.99: return FixedRange(0,9.99,2,3).quantized(percent).compact_text
    if percent<=99.9: return FixedRange(0,99.9,1,3).quantized(percent).compact_text
    if percent<=999: return str(round(percent))
    return '---'  # Explicit overrange: do not clamp the signal.


SEGMENTS={'0':'abcdef','1':'bc','2':'abdeg','3':'abcdg','4':'bcfg','5':'acdfg','6':'acdefg',
          '7':'abc','8':'abcdefg','9':'abcdfg','-':'g','e':'adefg','E':'adefg','+':'g',' ':' '}


def seven_segment(image,text,box,*,color='#ffc36c'):
    """Every digit/sign/decimal is drawn geometrically; never silently abbreviate."""
    from PIL import ImageDraw
    require(all(c in SEGMENTS or c=='.' for c in text),'Unsupported seven-segment character')
    x,y,w,h=box;units=sum(.4 if c=='.' else 1.25 for c in text)
    digit=min((h-8)/2,(w-12)/max(units,1))
    require(digit>=6,'Numeric display needs more layout space')
    draw=ImageDraw.Draw(image)
    draw.rounded_rectangle((x,y,x+w,y+h),radius=4,fill='#101611',outline='#c7a16b',width=1)
    draw.line((x+4,y+3,x+w-4,y+3),fill='#596047')
    px=x+6;py=y+(h-2*digit)/2;t=max(1,digit*.16)
    for char in text:
        if char=='.':
            draw.ellipse((px,py+2*digit-t,px+t,py+2*digit),fill=color);px+=digit*.4;continue
        lines={'a':(px+t,py,px+digit-t,py),'b':(px+digit,py+t,px+digit,py+digit-t),
               'c':(px+digit,py+digit+t,px+digit,py+2*digit-t),'d':(px+t,py+2*digit,px+digit-t,py+2*digit),
               'e':(px,py+digit+t,px,py+2*digit-t),'f':(px,py+t,px,py+digit-t),'g':(px+t,py+digit,px+digit-t,py+digit)}
        for key,line in lines.items(): draw.line(line,fill=color if key in SEGMENTS[char] else '#263126',width=max(1,round(t)))
        if char=='+': draw.line((px+digit/2,py+digit/2,px+digit/2,py+1.5*digit),fill=color,width=max(1,round(t)))
        px+=digit*1.25


@dataclass(frozen=True)
class SignalRegions:
    frame: 'Rect'
    wave: 'Rect'
    bar: 'Rect'
    history: 'Rect'
    reading: 'Rect'
    vu: 'Rect | None'=None

    def validate(self,bounds):
        regions=(self.wave,self.bar,self.history,self.reading)+((self.vu,) if self.vu else ())
        require(all(bounds.contains(r) for r in (self.frame,*regions)),'Skin signal display exceeds its layout rectangle')
        for i,r in enumerate(regions):
            require(all(not r.overlaps(other) for other in regions[:i]),'Skin signal elements overlap')


class EquipmentSkin(ABC):
    def hardware_priority(self,element): return 0

    def hardware_group(self,image,theme,group):
        from PIL import ImageDraw
        b=group.box
        ImageDraw.Draw(image).rounded_rectangle((b.x,b.y,b.right,b.bottom),radius=5,outline=theme.excerpt.edge,width=1)

    def hardware_shadow(self,layers,key): layers.shadow(key)

    def hardware_text(self,element,width):
        labels=textwrap.wrap(element.label,width=max(1,width//10),break_long_words=True)
        value=(element.value or '')+(' '+element.numeric.unit if element.numeric and element.numeric.unit else '')
        values=textwrap.wrap(value,width=max(1,width//12),break_long_words=True)
        return labels,values

    def hardware_minimum_size(self,element):
        if element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL) and element.orientation is DisplayOrientation.VERTICAL:
            return 48,188
        width=156;labels,values=self.hardware_text(element,width)
        if element.kind is DisplayKind.LED_STRIP: return width,len(labels)*10+22
        if element.signal is not None: return width,len(labels)*10+62
        return width,max(32,len(labels)*10+14*len(values)+8)

    def hardware_element(self,image,theme,p):
        b,e=p.box,p.element
        if isinstance(e,StereoLevelDisplay):return
        labels,values=self.hardware_text(e,b.width)
        for i,line in enumerate(labels): self.text(image,theme,(b.x,b.y+10*i),line,9,True)
        if e.signal is None:
            for i,line in enumerate(values): self.text(image,theme,(b.x,b.y+10*len(labels)+4+14*i),line,11)

    def hardware_signal(self,image,theme,p,values,index):
        require(not isinstance(p.element,StereoLevelDisplay),'Use stereo_levels with both L/R windows')
        from PIL import ImageDraw
        from .visual import _scope
        b,e=p.box,p.element;d=ImageDraw.Draw(image)
        lines=len(self.hardware_text(e,b.width)[0]);top=b.y+lines*10+4
        rms,peak=rms_peak(values);level=float(np.clip((20*np.log10(max(rms,1e-6))+60)/60,0,1))
        if e.kind is DisplayKind.LED_STRIP:
            if e.orientation is DisplayOrientation.VERTICAL:
                count=18;bottom=b.bottom-4;cell=(bottom-top-2*(count-1))/count
                d.rounded_rectangle((b.x-2,top-2,b.right+2,b.bottom),radius=3,fill='#11150f',outline='#766a50')
                for i in range(count):
                    color=('#55dc70' if i<12 else '#f5c94b' if i<16 else '#f45d42') if i<round(level*count) else '#263023'
                    y=bottom-(i+1)*cell-i*2;d.rectangle((b.x,y,b.right,y+cell),fill=color)
                return
            count=18;gap=2;cell=(b.width-gap*(count-1))/count
            d.rounded_rectangle((b.x-2,top-2,b.right+2,top+13),radius=3,fill='#11150f',outline='#766a50')
            for i in range(count):
                color=('#55dc70' if i<12 else '#f5c94b' if i<16 else '#f45d42') if i<round(level*count) else '#263023'
                x=b.x+i*(cell+gap);d.rectangle((x,top,x+cell,top+9),fill=color)
            return
        color=theme.full_song.source_colors[index%len(theme.full_song.source_colors)]
        d.rounded_rectangle((b.x,top,b.right,top+35),radius=3,fill='#101613',outline=theme.excerpt.edge)
        if e.kind is DisplayKind.METER:
            d.rectangle((b.x+3,top+4,b.x+3+(b.width-6)*level,top+31),fill=color)
        else: _scope(d,(b.x+3,top+3,b.width-6,29),np.clip(values,-1,1)*32767,color)
        d.rectangle((b.x,top+40,b.right,top+43),fill='#242820')
        if level: d.rectangle((b.x,top+40,b.x+b.width*level,top+43),fill=color)
        self.text(image,theme,(b.x,top+47),f'RMS {20*np.log10(max(rms,1e-6)):.1f} dBFS',8)

    def hardware_cable(self,image,theme,connection,index):
        from PIL import ImageDraw
        from .physical import _cable
        d=ImageDraw.Draw(image);color=self.connection_color(theme,connection,index)
        if connection.kind is PortKind.AUDIO:
            _cable(d,connection.physical_path,True,color,0,0,jacket=connection.cable_color)
        else:
            from .patch_cable_geometry import dashed_runs
            acoustic=connection.kind is PortKind.ACOUSTIC
            for points in dashed_runs(connection.physical_path,dash=2 if acoustic else 10,gap=6 if acoustic else 7,terminal=0 if acoustic else 8):
                d.line(points,fill=connection.cable_color or '#71bfff',width=2 if acoustic else 3)

    def hardware_plug(self,image,theme,port,kind):
        if kind is PortKind.ACOUSTIC:return
        from PIL import ImageDraw
        from .physical import _plug
        _plug(ImageDraw.Draw(image),port,True,'#71bfff' if kind in (PortKind.MUSICAL,PortKind.PERFORMANCE) else theme.full_song.source_colors[0],False)

    def flow_metrics(self,*,exact=False):
        from .text_flow import FlowFont,TextMetrics
        return TextMetrics(FlowFont.system(),exact=exact)

    def validate_flow(self,flow):
        from .text_flow import TextMetrics,TextRole
        require(self.flow_metrics(exact=True).font==flow.font,'Selected skin text font differs from compiled layout')
        metrics=TextMetrics(flow.font,exact=True)
        for word in flow.words:
            required=metrics.dynamic_width() if word.token.role is TextRole.VALUE and word.token.element.signal is not None else metrics.width(word.token.text,word.token.bold)
            require(required<=word.width,'Selected font cannot fit text flow word')
            require(metrics.height(word.token.text,word.token.bold)<=word.height,'Selected font cannot fit text flow line')

    def paint_flow(self,image,theme,flow,readings):
        from PIL import ImageDraw
        from .text_flow import TextRole
        draw=ImageDraw.Draw(image)
        for word in flow.words:
            token=word.token;value=token.text
            if token.role is TextRole.VALUE and token.element.signal is not None:
                value=readings[token.observation_ref]
            font=flow.font.load(token.bold);ink=font.getbbox(value)
            origin=(word.x+1-min(0,ink[0]),word.y+1-min(0,ink[1]))
            draw.text(origin,value,font=font,fill=theme.excerpt.ink,
                stroke_width=1 if token.bold and not flow.font.path else 0)


    def stereo_levels(self,image,theme,p,left,right):
        from .stereo_levels import stereo_level_reading,paint_stereo_levels
        reading=stereo_level_reading(left,right);b=p.box
        if p.hardware or p.presentation is Presentation.STANDARD:
            paint_stereo_levels(image,(b.x,b.y,b.width,b.height),reading)
        else:
            value=p.element.label+': L '+compact_rms_text(reading.rms[0])+' / R '+compact_rms_text(reading.rms[1])+' RMS %'
            for i,line in enumerate(textwrap.wrap(value,width=max(1,b.width//12),break_long_words=True)):
                self.text(image,theme,(b.x,b.y+2+12*i),line,10)

    def compact_lines(self,element,presentation,width,reading=None):
        # Conservative 12 px character cells contain both supported 9/10 px
        # fonts, including wide glyphs in the proportional Pillow fallback.
        # Keep this independent of Pillow so audio-only preflight stays light.
        unit=element.numeric.unit if element.numeric else 'RMS %' if element.signal else ''
        if presentation is Presentation.TINY or not (element.numeric or element.signal):
            value=reading if reading is not None else element.numeric.value.compact_text if element.numeric else element.value if element.signal is None else '.000'
            label=element.label+': '+value+(' '+unit if unit else '')
            return textwrap.wrap(label,width=max(1,width//12),break_long_words=True)
        label=element.label+(' / '+unit if unit else '')
        return textwrap.wrap(label,width=max(1,(width-66)//12),break_long_words=True)

    def measure(self,element,presentation,*,hardware=False):
        if hardware: return self.hardware_minimum_size(element)
        if isinstance(element,StereoLevelDisplay) and presentation is not Presentation.STANDARD:
            lines=textwrap.wrap(element.label+': L .000 / R .000 RMS %',width=11,break_long_words=True)
            return 140,max(28,4+12*len(lines))
        if presentation is Presentation.STANDARD: return self.minimum_size(element)
        lines=self.compact_lines(element,presentation,140)
        line_height=12 if presentation is Presentation.TINY or not (element.numeric or element.signal) else 10
        return 140,max(28,4+line_height*len(lines))

    def compartment(self,image,theme,group):
        # Child panels share the parent's material. Only the assembly enclosure
        # is rounded; sibling boundaries are straight separators.
        from PIL import ImageDraw
        draw=ImageDraw.Draw(image)
        if group.enclosure:
            b=group.enclosure
            draw.rounded_rectangle((b.x,b.y,b.right,b.bottom),radius=10,outline='#f4f1e9',width=2)
            for a,b in group.dividers: draw.line((*a,*b),fill='#f4f1e9',width=2)

    def compact(self,image,theme,p,values=None):
        b,e=p.box,p.element
        require(not isinstance(e,StereoLevelDisplay),'Use stereo_levels with both L/R windows')
        unit=e.numeric.unit if e.numeric else 'RMS %' if e.signal else ''
        if e.numeric: reading=e.numeric.value.compact_text
        elif e.signal is not None:
            rms,_=rms_peak(values) if values is not None else (0,0)
            reading=compact_rms_text(rms)
        else: reading=e.value or ''
        lines=self.compact_lines(e,p.presentation,b.width,reading)
        plain=p.presentation is Presentation.TINY or not (e.numeric or e.signal)
        for i,line in enumerate(lines):
            self.text(image,theme,(b.x,b.y+2+i*(12 if plain else 10)),line,10 if plain else 9,not plain)
        if not plain: seven_segment(image,reading,(b.right-60,b.y+2,60,26))

    def minimum_size(self,element):
        if element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL): return self.hardware_minimum_size(element)
        lines=len(textwrap.wrap(element.label,width=32,break_long_words=True))
        if element.signal is not None: return 220,max(148,lines*12+132)
        if element.numeric:
            n=element.numeric
            require(all(c in SEGMENTS or c=='.' for c in n.text),'Unsupported numeric format')
            if n.control is not NumericControlKind.READOUT: return max(220,len(n.text)*8+115),lines*12+98
            return max(220,len(n.text)*8+24),lines*12+(56 if n.unit else 48)
        return 220,max(44,16+lines*12+len(textwrap.wrap(element.value or '',width=32))*12)

    def text(self,image,theme,xy,value,size=10,bold=False,color=None):
        from PIL import ImageDraw
        from .visual import font
        ImageDraw.Draw(image).text(xy,value,font=font(size,bold),fill=color or theme.excerpt.ink)

    def background(self,image,theme):
        from PIL import ImageDraw
        ImageDraw.Draw(image).rectangle((0,0,image.width,image.height),fill=theme.excerpt.background)

    @abstractmethod
    def paint_group(self,image,theme,group): raise NotImplementedError

    def port(self,image,theme,point,kind):
        from PIL import ImageDraw
        x,y=point;color='#71bfff' if kind in (PortKind.MUSICAL,PortKind.PERFORMANCE) else theme.full_song.source_colors[0]
        d=ImageDraw.Draw(image);d.ellipse((x-5,y-5,x+5,y+5),fill='#131512',outline='#c9c5aa',width=2)
        d.ellipse((x-2,y-2,x+2,y+2),fill=color)

    def element(self,image,theme,placement):
        b,e=placement.box,placement.element
        if isinstance(e,StereoLevelDisplay):return
        for i,line in enumerate(textwrap.wrap(e.label,width=32,break_long_words=True)):
            self.text(image,theme,(b.x,b.y+i*12),line,bold=True)
        if e.kind is DisplayKind.SETTING:
            for i,line in enumerate(textwrap.wrap(e.value or '',width=32,break_long_words=True)):
                self.text(image,theme,(b.x,b.y+16+i*12),line,11)

    def signal_regions(self,p):
        from .performance_layout import Rect
        b=p.box;y=b.y+12*len(textwrap.wrap(p.element.label,width=32))+10;x=b.x;w=b.width
        return SignalRegions(Rect(x,y,w,92),Rect(x+5,y+5,w-10,30),Rect(x+5,y+40,w-10,4),
                             Rect(x+5,y+55,w-10,25),Rect(x,y+96,w,16))

    def signal(self,image,theme,p,values,history,index):
        if p.element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL): return self.hardware_signal(image,theme,p,values,index)
        from PIL import ImageDraw
        from .visual import _scope
        d=ImageDraw.Draw(image);color=theme.full_song.source_colors[index%len(theme.full_song.source_colors)]
        regions=self.signal_regions(p);regions.validate(p.box)
        rms,peak=rms_peak(values)
        db=20*np.log10(max(rms,1e-6));level=float(np.clip((db+60)/60,0,1))
        r=regions.frame;d.rounded_rectangle((r.x,r.y,r.right,r.bottom),radius=4,fill='#101613',outline=theme.excerpt.edge)
        r=regions.wave
        if p.element.kind is DisplayKind.METER:
            d.rectangle((r.x,r.y,r.x+max(1,r.width*level),r.bottom),fill=color)
        else: _scope(d,(r.x,r.y,r.width,r.height),np.clip(values,-1,1)*32767,color)
        r=regions.bar;d.rectangle((r.x,r.y,r.right,r.bottom),fill=theme.excerpt.edge)
        if level: d.rectangle((r.x,r.y,r.x+int(r.width*level),r.bottom),fill=color)
        if len(history)>1:
            r=regions.history;levels=np.clip((20*np.log10(np.maximum(history,1e-6))+60)/60,0,1)
            xs=np.linspace(r.x,r.right,len(history))
            d.line([(float(xx),r.bottom-float(v)*r.height) for xx,v in zip(xs,levels)],fill=color,width=1)
        r=regions.reading;self.reading(image,theme,(r.x,r.y,r.width,r.height),db,peak)

    def validate_reading(self,box):
        require(box.width>=216 and box.height>=14,'Skin metric envelope needs more space')

    def reading(self,image,theme,box,db,peak):
        a,b=metric_text(db,peak)
        self.text(image,theme,(box[0],box[1]),f'RMS {a} dBFS / peak {b}',9)

    def cover(self,image,theme,cover,title):
        from PIL import Image
        from .jewel_case import paint_jewel_case
        case=Image.new('RGBA',(1680,720));paint_jewel_case(case,cover,title=title)
        region=case.crop((1280,145,1680,552));image.paste(region,(image.width-400,145),region)

    def part(self,image,theme,part):
        from PIL import ImageDraw
        b=part.box
        ImageDraw.Draw(image).rounded_rectangle((b.x,b.y,b.right,b.bottom),radius=8,outline='#71bfff',width=2)
        y=b.y+8
        for line in part.label.splitlines():
            for text in textwrap.wrap(line,width=18): self.text(image,theme,(b.x+8,y),text,10,color='#71bfff');y+=12

    def legend(self,image,theme,xy,label,color):
        from PIL import ImageDraw
        x,y=xy;ImageDraw.Draw(image).line((x,y+4,x+20,y+4),fill=color,width=2)
        for i,line in enumerate(textwrap.wrap(label,width=40)): self.text(image,theme,(x+28,y-2+i*12),line,10,color=color)

    def connection_color(self,theme,c,index):
        if c.cable_color is not None:return c.cable_color
        return '#71bfff' if c.kind in (PortKind.MUSICAL,PortKind.PERFORMANCE) else theme.full_song.source_colors[index%len(theme.full_song.source_colors)]

    def flow_marker(self,image,theme,point,direction,color):
        from PIL import ImageDraw
        x,y=point;ux,uy=direction
        ImageDraw.Draw(image).polygon(((x+5*ux,y+5*uy),(x-5*ux-5*uy,y-5*uy+5*ux),(x-5*ux+5*uy,y-5*uy-5*ux)),fill=color)

    def connection(self,image,theme,c,index):
        from PIL import ImageDraw
        draw=ImageDraw.Draw(image);color=self.connection_color(theme,c,index);points=c.points
        for a,b in zip(points,points[1:]):
            if c.kind is PortKind.ACOUSTIC:
                from .patch_cable_geometry import dashed_runs
                for run in dashed_runs((a,b),dash=2,gap=6,terminal=0):draw.line(run,fill=color,width=2)
            elif c.kind in (PortKind.MUSICAL,PortKind.PERFORMANCE):
                dx,dy=b[0]-a[0],b[1]-a[1];length=max(abs(dx),abs(dy))
                for step in range(0,length,10):
                    end=min(length,step+6)
                    if length: draw.line((a[0]+dx*step/length,a[1]+dy*step/length,a[0]+dx*end/length,a[1]+dy*end/length),fill=color,width=2)
            else: draw.line((*a,*b),fill=color,width=2)
        a,b=next(((a,b) for a,b in reversed(tuple(zip(points,points[1:]))) if a!=b),(points[0],points[-1]))
        dx,dy=b[0]-a[0],b[1]-a[1];length=max(1,math.hypot(dx,dy));ux,uy=dx/length,dy/length
        draw.polygon((b,(b[0]-8*ux-4*uy,b[1]-8*uy+4*ux),(b[0]-8*ux+4*uy,b[1]-8*uy-4*ux)),fill=color)


class DiagnosticSkin(EquipmentSkin):
    def paint_group(self,image,theme,group):
        from PIL import ImageDraw
        b=group.box
        ImageDraw.Draw(image).rounded_rectangle((b.x,b.y,b.right,b.bottom),radius=8,
            fill=theme.excerpt.panel,outline=theme.excerpt.edge,width=2)


class AtomcoreSkin(EquipmentSkin):
    def background(self,image,theme):
        from .materials import floor
        image.paste(floor(image.size,True).convert('RGB'),(0,0))

    def paint_group(self,image,theme,group):
        from .materials import paint_chassis
        b=group.box
        paint_chassis(image,(b.x,b.y,b.width,b.height),True,'bank','/'.join(group.path))

    def signal_regions(self,p):
        from dataclasses import replace
        from .performance_layout import Rect
        regions=super().signal_regions(p);area=regions.frame
        return replace(regions,wave=replace(regions.wave,width=area.width-90),
            bar=replace(regions.bar,width=area.width-90),history=replace(regions.history,width=area.width-90),
            vu=Rect(area.right-75,area.y+8,68,72))

    def signal(self,image,theme,p,values,history,index):
        if p.element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL): return self.hardware_signal(image,theme,p,values,index)
        super().signal(image,theme,p,values,history,index)
        from PIL import ImageDraw
        b=self.signal_regions(p).vu;x,y=b.x,b.y;draw=ImageDraw.Draw(image)
        draw.rounded_rectangle((x,y,b.right,b.bottom),radius=4,fill='#e0c899',outline='#a18755')
        rms,_=rms_peak(values)
        angle=math.radians(155-130*float(np.clip((20*np.log10(max(rms,1e-6))+60)/60,0,1)))
        cx,cy=x+34,y+60
        draw.arc((x+5,y+16,x+63,y+74),205,335,fill='#614b2f')
        draw.line((cx,cy,cx+28*math.cos(angle),cy-28*math.sin(angle)),fill='#823a23',width=2)
        self.text(image,theme,(x+24,y+5),'VU',10,color='#4f4029')


class LedCitySkin(EquipmentSkin):
    def background(self,image,theme):
        from .materials import floor
        image.paste(floor(image.size,False).convert('RGB'),(0,0))

    def paint_group(self,image,theme,group):
        from .materials import paint_chassis
        b=group.box
        paint_chassis(image,(b.x,b.y,b.width,b.height),False,'bank','/'.join(group.path))


class GuitarSkin(EquipmentSkin):
    def hardware_minimum_size(self,element):
        if not element.numeric: return super().hardware_minimum_size(element)
        lines=len(textwrap.wrap(element.label,width=15,break_long_words=True))
        extra=76 if element.numeric.control is NumericControlKind.KNOB else 98 if element.numeric.control is NumericControlKind.SLIDER else 54
        return 156,lines*12+extra

    def hardware_element(self,image,theme,p):
        if p.element.numeric: self.element(image,theme,p)
        else: super().hardware_element(image,theme,p)

    def minimum_size(self,element):
        width,height=super().minimum_size(element)
        if element.signal is not None and element.kind is not DisplayKind.LED_STRIP:
            lines=len(textwrap.wrap(element.label,width=32,break_long_words=True))
            height=max(height,lines*12+142)
        return width,height

    def signal_regions(self,p):
        from dataclasses import replace
        regions=super().signal_regions(p)
        return replace(regions,reading=replace(regions.reading,height=32))

    def paint_group(self,image,theme,group):
        from PIL import Image,ImageDraw
        b=group.box;w,h=b.width,b.height
        seed=int.from_bytes(sha256(('/'.join(group.path)+theme.id).encode()).digest()[:4],'little')
        x=np.arange(w,dtype=np.float32)[None,:];y=np.arange(h,dtype=np.float32)[:,None]
        grain=4*np.sin(y*.18+np.sin(x*.012)*3)+2*np.sin(y*.65+x*.025+seed%31)
        vignette=np.clip(1-((x/w-.48)**2*2.4+(y/h-.42)**2*.6),0,1)
        gloss=24*np.exp(-((y/h-.12-x/w*.10)/.075)**2)+30*np.exp(-((y/h-.06-x/w*.04)/.018)**2)
        base=np.array([int(theme.excerpt.panel[i:i+2],16) for i in (1,3,5)],dtype=np.float32)
        base*=.73 if len(group.path)==1 else .5
        color=base+vignette[...,None]*np.array([74,48,24])+grain[...,None]+gloss[...,None]
        layer=Image.fromarray(np.clip(color,0,255).astype(np.uint8));mask=Image.new('L',(w,h));md=ImageDraw.Draw(mask)
        md.rounded_rectangle((0,0,w-1,h-1),radius=22 if len(group.path)==1 else 12,fill=255)
        image.paste(layer,(b.x,b.y),mask);d=ImageDraw.Draw(image)
        d.rounded_rectangle((b.x,b.y,b.right,b.bottom),radius=22 if len(group.path)==1 else 12,outline='#f0d39a',width=3)
        d.rounded_rectangle((b.x+5,b.y+5,b.right-5,b.bottom-5),radius=17 if len(group.path)==1 else 9,outline='#5a230e',width=2)
        d.line((b.x+18,b.y+7,b.right-20,b.y+7),fill='#efcfa0',width=2)
        # A restrained f-hole accent lives in a content-free right header margin.
        if len(group.path)==1 and b.width>=560 and b.height>=420:
            # Decorative cavities are part of the material layer. Descendant
            # groups and all declared controls are painted over them afterwards.
            for cx,mirror in ((b.right-210,1),(b.right-380,-1)):
                cy=b.bottom-150
                ts=np.linspace(-1,1,90)
                points=[(cx+mirror*(10*math.sin(t*math.pi)+4*math.sin(t*2*math.pi)),cy+t*65) for t in ts]
                d.line(points,fill='#c68f51',width=11);d.line(points,fill='#1d0b06',width=7)
                for px,py in (points[0],points[-1]):
                    d.ellipse((px-6,py-6,px+6,py+6),fill='#1d0b06',outline='#b07b40')
                d.line((cx-8,cy,cx+8,cy),fill='#1d0b06',width=4)

    def element(self,image,theme,p):
        from PIL import ImageDraw
        b,e=p.box,p.element;d=ImageDraw.Draw(image)
        if isinstance(e,StereoLevelDisplay):return
        for i,line in enumerate(textwrap.wrap(e.label,width=max(1,b.width//10))):
            self.text(image,theme,(b.x,b.y+i*12),line,bold=True)
        if e.kind is not DisplayKind.SETTING: return
        if e.numeric is None:
            for i,line in enumerate(textwrap.wrap(e.value or '',width=max(1,b.width//10))):
                self.text(image,theme,(b.x,b.y+16+i*12),line,11)
            return
        n=e.numeric;y=b.y+12*len(textwrap.wrap(e.label,width=max(1,b.width//10)))+5
        if n.control is NumericControlKind.KNOB:
            cx,cy=b.x+34,y+26;r=23;position=n.position
            for i in range(11):
                a=math.radians(140+i*26)
                d.line((cx+28*math.cos(a),cy+28*math.sin(a),cx+31*math.cos(a),cy+31*math.sin(a)),fill='#f4d9a0')
            d.ellipse((cx-r-2,cy-r-2,cx+r+2,cy+r+2),fill='#b6a986',outline='#fff0cb',width=2)
            d.ellipse((cx-r+2,cy-r+2,cx+r-2,cy+r-2),fill='#191914',outline='#736849',width=2)
            d.arc((cx-r+4,cy-r+4,cx+r-4,cy+r-4),195,330,fill='#827d66',width=2)
            angle=math.radians(140+position*260)
            d.line((cx,cy,cx+17*math.cos(angle),cy+17*math.sin(angle)),fill='#ffe5a6',width=3)
            seven_segment(image,n.text,(b.x+80,y+7,b.width-85,32))
            self.text(image,theme,(b.x+83,y+45),n.unit or 'VALUE',9,color='#f0d8a4')
        elif n.control is NumericControlKind.SLIDER:
            position=n.position;cy=y+20
            d.rounded_rectangle((b.x+10,cy-5,b.right-12,cy+5),radius=4,fill='#24150c',outline='#cea872')
            for i in range(11):
                xx=b.x+14+(b.width-32)*i/10;d.line((xx,cy-12,xx,cy-8),fill='#cdb388')
            xx=b.x+14+(b.width-32)*position
            d.rounded_rectangle((xx-6,cy-13,xx+6,cy+13),radius=3,fill='#ded8c4',outline='#393a33')
            d.line((xx,cy-10,xx,cy+10),fill='#6e5430',width=2)
            seven_segment(image,n.text,(b.x+8,y+43,b.width-20,32))
            if n.unit: self.text(image,theme,(b.x+8,y+81),n.unit,8)
        else:
            seven_segment(image,n.text,(b.x,y+3,b.width-10,32))
            if n.unit: self.text(image,theme,(b.x,y+38),n.unit,9)

    def validate_reading(self,box):
        require(box.width>=188 and box.height>=32,'Seven-segment metric envelope needs more space')

    def reading(self,image,theme,box,db,peak):
        x,y,w,h=box
        # Dynamic summaries have explicit display precision; parameter values do not lose digits.
        self.text(image,theme,(x,y),'RMS dBFS',8);self.text(image,theme,(x+w/2+4,y),'PEAK',8)
        a,b=metric_text(db,peak)
        seven_segment(image,a,(x,y+10,w/2-8,22))
        seven_segment(image,b,(x+w/2+4,y+10,w/2-8,22))


class AmpSkin(GuitarSkin):
    """Black textured chassis, real VU output and numeric hardware controls."""
    def paint_group(self,image,theme,group):
        from PIL import Image,ImageDraw
        b=group.box;seed=int.from_bytes(sha256(('/'.join(group.path)+theme.id).encode()).digest()[:4],'little')
        rng=np.random.default_rng(seed);y,x=np.mgrid[:b.height,:b.width]
        rough=rng.integers(-4,5,size=(b.height,b.width))+2*((x+y)%3==0)
        base=np.array([int(theme.excerpt.panel[i:i+2],16) for i in (1,3,5)])
        pixels=np.clip(base+rough[...,None],0,255).astype('uint8')
        layer=Image.fromarray(pixels);mask=Image.new('L',layer.size);ImageDraw.Draw(mask).rounded_rectangle((0,0,b.width-1,b.height-1),radius=10,fill=255)
        image.paste(layer,(b.x,b.y),mask);d=ImageDraw.Draw(image)
        d.rounded_rectangle((b.x,b.y,b.right,b.bottom),radius=10,outline=theme.excerpt.edge,width=2)
        for x,y in ((b.x+9,b.y+9),(b.right-9,b.y+9),(b.x+9,b.bottom-9),(b.right-9,b.bottom-9)):
            d.ellipse((x-3,y-3,x+3,y+3),fill='#111314',outline='#747875');d.line((x-2,y,x+2,y),fill='#a6aaa5')

    def element(self,image,theme,p):
        super().element(image,theme,p)
        if not p.element.numeric or p.element.numeric.control is not NumericControlKind.KNOB: return
        from PIL import ImageDraw
        b,e=p.box,p.element;d=ImageDraw.Draw(image)
        y=b.y+12*len(textwrap.wrap(e.label,width=max(1,b.width//10)))+5;cx,cy=b.x+34,y+26
        d.ellipse((cx-25,cy-25,cx+25,cy+25),fill='#171a1b',outline='#c3c8c2',width=2)
        for i in range(28):
            angle=2*math.pi*i/28
            d.line((cx+21*math.cos(angle),cy+21*math.sin(angle),cx+23*math.cos(angle),cy+23*math.sin(angle)),fill='#69716e')
        d.ellipse((cx-18,cy-18,cx+18,cy+18),fill='#282c2b',outline='#454c48')
        angle=math.radians(140+e.numeric.position*260)
        d.line((cx,cy,cx+17*math.cos(angle),cy+17*math.sin(angle)),fill='#f4f2de',width=3)

    def hardware_minimum_size(self,e):
        if e.signal and e.kind not in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL):
            return 156,len(self.hardware_text(e,156)[0])*10+126
        return super().hardware_minimum_size(e)

    def hardware_signal(self,image,theme,p,values,index):
        if p.element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL): return super().hardware_signal(image,theme,p,values,index)
        from PIL import ImageDraw
        from .visual import _scope
        b=p.box;d=ImageDraw.Draw(image);top=b.y+len(self.hardware_text(p.element,b.width)[0])*10+4
        rms,peak=rms_peak(values);db=20*np.log10(max(rms,1e-6));level=float(np.clip((db+60)/60,0,1))
        d.rounded_rectangle((b.x,top,b.right,top+76),radius=6,fill='#e5dfc8',outline='#0b0e0d',width=3)
        cx,cy=b.x+b.width/2,top+72;r=b.width*.39
        for i in range(11):
            a=math.radians(215+i*11);color='#a12c22' if i>=9 else '#343934'
            d.line((cx+r*.86*math.cos(a),cy+r*.86*math.sin(a),cx+r*math.cos(a),cy+r*math.sin(a)),fill=color,width=2)
        angle=math.radians(215+level*110)
        d.line((cx,cy,cx+r*.88*math.cos(angle),cy+r*.88*math.sin(angle)),fill='#b12920',width=2)
        d.ellipse((cx-4,cy-4,cx+4,cy+4),fill='#303831')
        d.text((b.x+8,top+7),'VU / dBFS',fill='#303831')
        _scope(d,(b.x+2,top+82,b.width-4,17),np.clip(values,-1,1)*32767,theme.excerpt.ink)
        self.text(image,theme,(b.x,top+105),f'RMS {db:.1f} dBFS',8)


class MixerSkin(AmpSkin):
    def minimum_size(self,e):
        if e.numeric:return self.hardware_minimum_size(e)
        return super().minimum_size(e)

    def hardware_priority(self,element):
        if element.numeric and element.numeric.control is NumericControlKind.SLIDER: return 2
        if element.numeric: return 1
        return 0

    def hardware_minimum_size(self,e):
        if e.kind is DisplayKind.METER: return 128,186
        if e.numeric and e.numeric.control is NumericControlKind.SLIDER:
            # Three numeric digits plus sign/point; retain the original text.
            units=sum(.4 if c=='.' else 1.25 for c in e.numeric.text)
            width=max(76,math.ceil(28+6*units))
            labels,_=self.hardware_text(e,width)
            return width,140+max(24,10*len(labels)+4)+(12 if e.numeric.unit else 0)
        return super().hardware_minimum_size(e)

    def hardware_element(self,image,theme,p):
        if not p.element.numeric or p.element.numeric.control is not NumericControlKind.SLIDER:
            return super().hardware_element(image,theme,p)
        from PIL import ImageDraw
        b,e=p.box,p.element;d=ImageDraw.Draw(image)
        labels,_=self.hardware_text(e,b.width)
        for i,line in enumerate(labels):self.text(image,theme,(b.x+2,b.y+i*10),line,9,True)
        top=b.y+max(24,len(labels)*10+4);bottom=b.bottom-38-(12 if e.numeric.unit else 0);cx=b.x+b.width/2
        d.rounded_rectangle((cx-4,top,cx+4,bottom),radius=4,fill='#080a09')
        for i in range(11):
            y=top+(bottom-top)*i/10;d.line((cx-22,y,cx-8,y),fill='#eceee5');d.line((cx+8,y,cx+22,y),fill='#eceee5')
        y=bottom-(bottom-top)*e.numeric.position
        d.rounded_rectangle((cx-28,y-6,cx+28,y+6),radius=3,fill='#c6cbc6',outline='#080a09',width=2)
        d.line((cx-22,y,cx+22,y),fill='#202623',width=2)
        seven_segment(image,e.numeric.text,(b.x+8,b.bottom-30-(12 if e.numeric.unit else 0),b.width-16,24))
        if e.numeric.unit:self.text(image,theme,(b.x+8,b.bottom-12),e.numeric.unit,8)

    def hardware_signal(self,image,theme,p,values,index):
        if p.element.kind is not DisplayKind.METER: return super().hardware_signal(image,theme,p,values,index)
        from PIL import ImageDraw
        b=p.box;d=ImageDraw.Draw(image);top=b.y+18;bottom=b.bottom-30
        rms,peak=rms_peak(values);db=20*np.log10(max(rms,1e-6));level=float(np.clip((db+60)/60,0,1))
        for i in range(24):
            y=bottom-(bottom-top)*(i+1)/24
            color=('#51d96b' if i<16 else '#ebcc49' if i<21 else '#ec5245') if i<round(level*24) else '#193025'
            d.rectangle((b.x+15,y,b.x+42,y+max(2,(bottom-top)/24-2)),fill=color)
        self.text(image,theme,(b.x+53,top),'-0',8);self.text(image,theme,(b.x+53,bottom-8),'-60',8)
        self.text(image,theme,(b.x,bottom+7),f'{db:.1f} dBFS',9)


class DrumMachineSkin(AmpSkin):
    def hardware_minimum_size(self,e):
        if e.kind is DisplayKind.LED_STRIP and e.orientation is DisplayOrientation.HORIZONTAL: return 156,76
        return super().hardware_minimum_size(e)

    def hardware_signal(self,image,theme,p,values,index):
        if p.element.kind is not DisplayKind.LED_STRIP or p.element.orientation is DisplayOrientation.VERTICAL: return super().hardware_signal(image,theme,p,values,index)
        from PIL import ImageDraw
        b=p.box;d=ImageDraw.Draw(image);top=b.y+22;rms,peak=rms_peak(values)
        level=float(np.clip((20*np.log10(max(rms,1e-6))+60)/60,0,1))
        d.rounded_rectangle((b.x,top,b.right,top+44),radius=7,fill='#343c3b',outline='#89918b',width=2)
        d.rounded_rectangle((b.x+6,top+6,b.right-6,top+38),radius=4,fill=tuple(int(v) for v in np.array((35,47,43))+level*np.array((25,130,75))))
        d.rectangle((b.x+10,top+32,b.x+10+(b.width-20)*level,top+35),fill='#91f0b3')


class BassSkin(GuitarSkin):
    def paint_group(self,image,theme,group):
        from PIL import Image,ImageDraw
        b=group.box;y,x=np.mgrid[:b.height,:b.width]
        shine=10*np.exp(-((y/b.height-.12-x/b.width*.05)/.07)**2)
        base=np.array([int(theme.excerpt.panel[i:i+2],16) for i in (1,3,5)])
        pixels=np.clip(base+shine[...,None]-4*y[...,None]/b.height,0,255).astype('uint8')
        layer=Image.fromarray(pixels);mask=Image.new('L',layer.size);ImageDraw.Draw(mask).rounded_rectangle((0,0,b.width-1,b.height-1),radius=20,fill=255)
        image.paste(layer,(b.x,b.y),mask);ImageDraw.Draw(image).rounded_rectangle((b.x,b.y,b.right,b.bottom),radius=20,outline=theme.excerpt.edge,width=3)


@dataclass(frozen=True)
class BoundSkin:
    definition: SkinDefinition
    renderer: EquipmentSkin

    def __post_init__(self):
        require(isinstance(self.definition,SkinDefinition) and isinstance(self.renderer,EquipmentSkin),'Expected a typed theme and equipment skin renderer')


class EquipmentSkinFactory:
    def __init__(self,atomcore: AtomcoreSkin,led_city: LedCitySkin,guitar: GuitarSkin,diagnostic: DiagnosticSkin,amp: AmpSkin,mixer: MixerSkin,drums: DrumMachineSkin,bass: BassSkin):
        self.atomcore,self.led_city,self.guitar,self.diagnostic=atomcore,led_city,guitar,diagnostic
        self.amp,self.mixer,self.drums,self.bass=amp,mixer,drums,bass

    def bind(self,definition: SkinDefinition):
        require(isinstance(definition,SkinDefinition),'Expected typed skin definition')
        if definition.style is SkinStyle.ATOMCORE: renderer=self.atomcore
        elif definition.style is SkinStyle.LED_CITY: renderer=self.led_city
        elif definition.style is SkinStyle.GUITAR: renderer=self.guitar
        elif definition.style is SkinStyle.DIAGNOSTIC: renderer=self.diagnostic
        elif definition.style is SkinStyle.AMP: renderer=self.amp
        elif definition.style is SkinStyle.MIXER: renderer=self.mixer
        elif definition.style is SkinStyle.DRUM_MACHINE: renderer=self.drums
        elif definition.style is SkinStyle.BASS: renderer=self.bass
        else: raise ValueError('Unsupported equipment skin renderer family')
        return BoundSkin(definition,renderer)
