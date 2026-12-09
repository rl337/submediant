"""Skin-owned equipment painting. Geometry, values and signal semantics stay in the model."""
from abc import ABC
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from .performance_layout import Rect
from .component_model import DisplayOrientation,StereoLevelDisplay
from dataclasses import dataclass
from .equipment_pack_artwork import EquipmentPackArtwork
import math
import textwrap
import numpy as np

from .skin_model import SkinDefinition,SkinStyle,MaterialStyle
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


NUMERIC_CHARACTERS='0123456789-eE+ .'


def seven_segment(image,text,box,*,artwork,theme,color='#ffc36c'):
    artwork.digits(image,theme,box,text,color)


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
    def __init__(self,artwork: EquipmentPackArtwork):
        self.artwork=artwork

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
        if element.kind is DisplayKind.PIANO_KEYS:
            return 370,16+11*element.rows
        if element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL) and element.orientation is DisplayOrientation.VERTICAL:
            return 48,188
        if element.numeric: return 156,12*len(textwrap.wrap(element.label,width=15))+100
        width=156;labels,values=self.hardware_text(element,width)
        if element.kind is DisplayKind.LED_STRIP: return width,len(labels)*10+22
        if element.signal is not None: return width,len(labels)*10+62
        return width,max(32,len(labels)*10+14*len(values)+8)

    def hardware_element(self,image,theme,p):
        if p.element.numeric:return self.element(image,theme,p)
        b,e=p.box,p.element
        if isinstance(e,StereoLevelDisplay):return
        if e.kind is DisplayKind.PIANO_KEYS:
            return self.piano_keys(image,theme,p,(),0,0)
        labels,values=self.hardware_text(e,b.width)
        for i,line in enumerate(labels):self.text(image,theme,(b.x,b.y+10*i),line,9,True)
        if e.signal is None:
            for i,line in enumerate(values):self.text(image,theme,(b.x,b.y+10*len(labels)+4+14*i),line,11)

    def hardware_signal(self,image,theme,p,values,index):
        require(not isinstance(p.element,StereoLevelDisplay),'Use stereo_levels with both L/R windows')
        b,e=p.box,p.element
        top=b.y+len(self.hardware_text(e,b.width)[0])*10+4
        rms,peak=rms_peak(values);db=20*np.log10(max(rms,1e-6))
        if e.kind is DisplayKind.LED_STRIP:
            vertical=e.orientation is DisplayOrientation.VERTICAL
            self.artwork.meter(image,theme,(b.x,top,b.width,b.bottom-top-4 if vertical else 10),db,vertical=vertical)
            return
        color=theme.full_song.source_colors[index%len(theme.full_song.source_colors)]
        if e.kind is DisplayKind.METER:self.artwork.meter(image,theme,(b.x,top,b.width,35),db,segments=0)
        else:self.artwork.waveform(image,theme,(b.x+3,top+3,b.width-6,29),np.clip(values,-1,1),color)
        self.artwork.meter(image,theme,(b.x,top+40,b.width,4),db,segments=0)
        self.text(image,theme,(b.x,top+47),f'RMS {db:.1f} dBFS',8)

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
            paint_stereo_levels(image,(b.x,b.y,b.width,b.height),reading,artwork=self.artwork,theme=theme)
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
        if hardware or element.kind is DisplayKind.PIANO_KEYS: return self.hardware_minimum_size(element)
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
        if e.kind is DisplayKind.PIANO_KEYS:
            return self.piano_keys(image,theme,p,(),0,0)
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
        if not plain: seven_segment(image,reading,(b.right-60,b.y+2,60,26),artwork=self.artwork,theme=theme)

    def minimum_size(self,element):
        if element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL): return self.hardware_minimum_size(element)
        lines=len(textwrap.wrap(element.label,width=32,break_long_words=True))
        if element.signal is not None: return 220,max(148,lines*12+132)
        if element.numeric:
            n=element.numeric
            require(all(c in NUMERIC_CHARACTERS for c in n.text),'Unsupported numeric format')
            if n.control is not NumericControlKind.READOUT: return max(220,len(n.text)*8+115),lines*12+98
            return max(220,len(n.text)*8+24),lines*12+76
        return 220,max(44,16+lines*12+len(textwrap.wrap(element.value or '',width=32))*12)

    def text(self,image,theme,xy,value,size=10,bold=False,color=None):
        from PIL import ImageDraw
        from .visual import font
        ImageDraw.Draw(image).text(xy,value,font=font(size,bold),fill=color or theme.excerpt.ink)

    def background(self,image,theme):
        from PIL import ImageDraw
        ImageDraw.Draw(image).rectangle((0,0,image.width,image.height),fill=theme.excerpt.background)

    def paint_group(self,image,theme,group):
        b=group.box
        if theme.material is MaterialStyle.GLOSS_BLACK:
            from PIL import Image,ImageDraw
            y=np.arange(b.height)/max(1,b.height-1)
            levels=np.rint(8+39*np.exp(-((y-.10)/.14)**2)+13*np.exp(-((y-.8)/.21)**2)).astype(np.uint8)
            band=np.broadcast_to(levels[:,None],(b.height,b.width))
            lacquer=Image.fromarray(np.stack([band,band+1,band+4],axis=-1))
            mask=Image.new('L',lacquer.size)
            ImageDraw.Draw(mask).rounded_rectangle((0,0,b.width-1,b.height-1),radius=12,fill=255)
            image.paste(lacquer,(b.x,b.y),mask)
            ImageDraw.Draw(image).rounded_rectangle((b.x,b.y,b.right-1,b.bottom-1),radius=12,
                outline=theme.excerpt.edge,width=1)
            return
        self.artwork.panel(image,theme,(b.x,b.y,b.width,b.height))

    def port(self,image,theme,point,kind):
        from PIL import ImageDraw
        x,y=point;color='#71bfff' if kind in (PortKind.MUSICAL,PortKind.PERFORMANCE) else theme.full_song.source_colors[0]
        d=ImageDraw.Draw(image);d.ellipse((x-5,y-5,x+5,y+5),fill='#131512',outline='#c9c5aa',width=2)
        d.ellipse((x-2,y-2,x+2,y+2),fill=color)

    def piano_keys(self,image,theme,p,notes,left,right):
        from .piano_lcd import key_rows,paint_keys
        b=p.box
        paint_keys(image,theme,(b.x,b.y,b.width,b.height),key_rows(notes,left,right,p.element.rows))

    def element(self,image,theme,p):
        b,e=p.box,p.element
        if e.kind is DisplayKind.PIANO_KEYS:
            return self.piano_keys(image,theme,p,(),0,0)
        if isinstance(e,StereoLevelDisplay):return
        lines=textwrap.wrap(e.label,width=max(1,b.width//10))
        for i,line in enumerate(lines):self.text(image,theme,(b.x,b.y+i*12),line,bold=True)
        top=b.y+len(lines)*12+5
        if e.numeric:
            self.artwork.numeric(image,theme,(b.x,top,b.width,b.bottom-top),e.numeric)
        elif e.kind is DisplayKind.SETTING:
            for i,line in enumerate(textwrap.wrap(e.value or '',width=max(1,b.width//10))):
                self.text(image,theme,(b.x,top+i*12),line,11)

    def signal_regions(self,p):
        from .performance_layout import Rect
        b=p.box;y=b.y+12*len(textwrap.wrap(p.element.label,width=32))+10;x=b.x;w=b.width
        return SignalRegions(Rect(x,y,w,92),Rect(x+5,y+5,w-10,30),Rect(x+5,y+40,w-10,4),
                             Rect(x+5,y+55,w-10,25),Rect(x,y+96,w,16))

    def signal(self,image,theme,p,values,history,index):
        if p.element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL):return self.hardware_signal(image,theme,p,values,index)
        color=theme.full_song.source_colors[index%len(theme.full_song.source_colors)]
        regions=self.signal_regions(p);regions.validate(p.box)
        rms,peak=rms_peak(values);db=20*np.log10(max(rms,1e-6))
        def box(r):return r.x,r.y,r.width,r.height
        self.artwork.symbol(image,theme,box(regions.frame),'readout')
        if p.element.kind is DisplayKind.METER:self.artwork.meter(image,theme,box(regions.wave),db,segments=0)
        else:self.artwork.waveform(image,theme,box(regions.wave),np.clip(values,-1,1),color)
        self.artwork.meter(image,theme,box(regions.bar),db,segments=0)
        if len(history)>1:
            levels=np.clip((20*np.log10(np.maximum(history,1e-6))+60)/60,0,1)
            self.artwork.history(image,theme,box(regions.history),levels,color)
        self.reading(image,theme,box(regions.reading),db,peak)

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
    pass


class AtomcoreSkin(EquipmentSkin):
    def background(self,image,theme):
        from .materials import floor
        image.paste(floor(image.size,True).convert('RGB'),(0,0))


    def signal_regions(self,p):
        from dataclasses import replace
        from .performance_layout import Rect
        regions=super().signal_regions(p);area=regions.frame
        return replace(regions,wave=replace(regions.wave,width=area.width-90),
            bar=replace(regions.bar,width=area.width-90),history=replace(regions.history,width=area.width-90),
            vu=Rect(area.right-75,area.y+8,68,72))

    def signal(self,image,theme,p,values,history,index):
        super().signal(image,theme,p,values,history,index)
        if p.element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL):return
        r=self.signal_regions(p).vu;rms,_=rms_peak(values)
        self.artwork.gauge(image,theme,(r.x,r.y,r.width,r.height),20*np.log10(max(rms,1e-6)))


class LedCitySkin(EquipmentSkin):
    def background(self,image,theme):
        from .materials import floor
        image.paste(floor(image.size,False).convert('RGB'),(0,0))



class GuitarSkin(EquipmentSkin):
    def hardware_minimum_size(self,element):
        if not element.numeric: return super().hardware_minimum_size(element)
        lines=len(textwrap.wrap(element.label,width=15,break_long_words=True))
        extra=76 if element.numeric.control is NumericControlKind.KNOB else 98 if element.numeric.control is NumericControlKind.SLIDER else 76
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



    def validate_reading(self,box):
        require(box.width>=188 and box.height>=32,'Seven-segment metric envelope needs more space')

    def reading(self,image,theme,box,db,peak):
        x,y,w,h=box
        # Dynamic summaries have explicit display precision; parameter values do not lose digits.
        self.text(image,theme,(x,y),'RMS dBFS',8);self.text(image,theme,(x+w/2+4,y),'PEAK',8)
        a,b=metric_text(db,peak)
        seven_segment(image,a,(x,y+10,w/2-8,22),artwork=self.artwork,theme=theme)
        seven_segment(image,b,(x+w/2+4,y+10,w/2-8,22),artwork=self.artwork,theme=theme)


class AmpSkin(GuitarSkin):
    """Black textured chassis, real VU output and numeric hardware controls."""


    def hardware_minimum_size(self,e):
        if e.signal and e.kind not in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL):
            return 156,len(self.hardware_text(e,156)[0])*10+126
        return super().hardware_minimum_size(e)

    def hardware_signal(self,image,theme,p,values,index):
        if p.element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL):return super().hardware_signal(image,theme,p,values,index)
        b=p.box;top=b.y+len(self.hardware_text(p.element,b.width)[0])*10+4
        rms,_=rms_peak(values);db=20*np.log10(max(rms,1e-6))
        self.artwork.gauge(image,theme,(b.x,top,b.width,76),db)
        self.artwork.waveform(image,theme,(b.x+2,top+82,b.width-4,17),np.clip(values,-1,1),theme.excerpt.ink)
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
        if not p.element.numeric or p.element.numeric.control is not NumericControlKind.SLIDER:return super().hardware_element(image,theme,p)
        b,e=p.box,p.element;labels,_=self.hardware_text(e,b.width)
        for i,line in enumerate(labels):self.text(image,theme,(b.x+2,b.y+i*10),line,9,True)
        top=b.y+max(24,len(labels)*10+4)
        self.artwork.numeric(image,theme,(b.x,top,b.width,b.bottom-top),e.numeric,vertical=True)

    def hardware_signal(self,image,theme,p,values,index):
        if p.element.kind is not DisplayKind.METER:return super().hardware_signal(image,theme,p,values,index)
        b=p.box;top=b.y+18;bottom=b.bottom-30
        rms,_=rms_peak(values);db=20*np.log10(max(rms,1e-6))
        self.artwork.meter(image,theme,(b.x+15,top,27,bottom-top),db,vertical=True,segments=24)
        self.text(image,theme,(b.x+53,top),'0',8);self.text(image,theme,(b.x+53,bottom-8),'-60',8)
        self.text(image,theme,(b.x,bottom+7),f'{db:.1f} dBFS',9)


class DrumMachineSkin(AmpSkin):
    def hardware_minimum_size(self,e):
        if e.kind is DisplayKind.LED_STRIP and e.orientation is DisplayOrientation.HORIZONTAL: return 156,76
        return super().hardware_minimum_size(e)

    def hardware_signal(self,image,theme,p,values,index):
        if p.element.kind is not DisplayKind.LED_STRIP or p.element.orientation is DisplayOrientation.VERTICAL:return super().hardware_signal(image,theme,p,values,index)
        b=p.box;rms,_=rms_peak(values);db=20*np.log10(max(rms,1e-6))
        self.artwork.indicator(image,theme,(b.x,b.y+22,b.width,44),db)
        self.artwork.meter(image,theme,(b.x+10,b.y+54,b.width-20,4),db,segments=0)


class BassSkin(GuitarSkin):
    pass


class ChromePedalSkin(EquipmentSkin):
    """Polished enclosure, cut-in lettering and recessed metal controls."""

    def paint_group(self,image,theme,group):
        from PIL import Image, ImageDraw, ImageColor

        box=group.box
        width,height=box.width,box.height
        # A hard change at the reflected horizon gives the metal a mirror finish.
        stops=(0,.07,.22,.42,.43,.68,.88,1)
        shades=('#6c7b8a','#e6edf3','#f4f8fb','#c3cdd7','#9eacba','#dae2ea','#f2f6fa','#9aabba')
        reflection=np.array([ImageColor.getrgb(color) for color in shades])
        rows=np.column_stack([np.interp(np.linspace(0,1,height),stops,channel)
                              for channel in reflection.T]).astype(np.uint8)
        surface=Image.fromarray(rows[:,None,:]).resize((width,height),Image.Resampling.NEAREST)
        mask=Image.new('L',(width,height))
        bounds=(0,0,width-1,height-1)
        ImageDraw.Draw(mask).rounded_rectangle(bounds,radius=12,fill=255)
        edge=ImageDraw.Draw(surface)
        edge.rounded_rectangle(bounds,radius=12,outline='#354350',width=2)
        edge.rounded_rectangle((2,2,width-3,height-3),radius=10,outline='#82909e',width=3)
        edge.rounded_rectangle((5,5,width-6,height-6),radius=7,outline='#f7fbff',width=1)
        edge.line((13,height-4,width-14,height-4),fill='#526171',width=2)
        image.paste(surface,(box.x,box.y),mask)

    def text(self,image,theme,xy,value,size=10,bold=False,color=None):
        x,y=xy
        super().text(image,theme,(x,y+1),value,size,bold,'#f3f8fc')
        super().text(image,theme,xy,value,size,bold,color)

    def element(self,image,theme,p):
        b,e=p.box,p.element
        numeric=e.numeric
        if numeric is None or numeric.control is not NumericControlKind.KNOB:
            return super().element(image,theme,p)
        from PIL import ImageDraw

        lines=textwrap.wrap(e.label,width=max(1,b.width//10))
        for index,line in enumerate(lines):
            self.text(image,theme,(b.x,b.y+index*12),line,10,True)
        x,y=b.x+25,b.y+len(lines)*12+28
        draw=ImageDraw.Draw(image)
        draw.ellipse((x-22,y-22,x+22,y+22),fill='#eff6fb')
        draw.ellipse((x-22,y-23,x+22,y+20),fill='#364350')
        draw.ellipse((x-19,y-19,x+19,y+19),fill='#778695')
        draw.ellipse((x-16,y-16,x+16,y+16),fill='#c8d3de',outline='#eef4fa',width=2)
        angle=math.radians(135+270*numeric.position)
        dx,dy=math.cos(angle),math.sin(angle)
        draw.line((x+5*dx,y+5*dy,x+13*dx,y+13*dy),fill='#263542',width=3)
        self.text(image,theme,(x+33,y-9),numeric.text,15,True)
        if numeric.unit:
            self.text(image,theme,(x+33,y+10),numeric.unit,9)

    def hardware_element(self,image,theme,p):
        super().hardware_element(image,theme,p)
        if p.element.kind is DisplayKind.WAVEFORM:
            from PIL import ImageDraw

            box=p.box
            top=box.y+len(self.hardware_text(p.element,box.width)[0])*10+4
            draw=ImageDraw.Draw(image)
            draw.rounded_rectangle((box.x,top,box.right-1,top+36),radius=5,
                                   fill='#1c2834',outline='#576b7d',width=2)
            draw.line((box.x+6,top+36,box.right-7,top+36),fill='#f6fbff')

    def port(self,image,theme,point,kind):
        from PIL import ImageDraw

        x,y=point
        draw=ImageDraw.Draw(image)
        draw.ellipse((x-6,y-6,x+6,y+6),fill='#f5f9fc',outline='#536374')
        draw.ellipse((x-4,y-5,x+4,y+3),fill='#253341')
        draw.ellipse((x-2,y-2,x+2,y+2),fill='#101720')


@dataclass(frozen=True)
class BoundSkin:
    definition: SkinDefinition
    renderer: EquipmentSkin

    def __post_init__(self):
        require(isinstance(self.definition,SkinDefinition) and isinstance(self.renderer,EquipmentSkin),'Expected a typed theme and equipment skin renderer')


class EquipmentSkinFactory:
    def __init__(self,atomcore: AtomcoreSkin,led_city: LedCitySkin,guitar: GuitarSkin,diagnostic: DiagnosticSkin,amp: AmpSkin,mixer: MixerSkin,drums: DrumMachineSkin,bass: BassSkin,chrome_pedal: ChromePedalSkin):
        self.atomcore,self.led_city,self.guitar,self.diagnostic=atomcore,led_city,guitar,diagnostic
        self.amp,self.mixer,self.drums,self.bass=amp,mixer,drums,bass
        self.chrome_pedal=chrome_pedal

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
        elif definition.style is SkinStyle.CHROME_PEDAL: renderer=self.chrome_pedal
        else: raise ValueError('Unsupported equipment skin renderer family')
        return BoundSkin(definition,renderer)
