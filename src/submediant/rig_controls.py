"""Small printed controls reflecting real, serialized Wiggle settings.

These are read-only controls in the video artist's vocabulary. Layout choices
must never write an engine value or imply a parameter unsupported by its node.
"""
from dataclasses import dataclass
from functools import lru_cache
import math


@dataclass(frozen=True)
class PanelControl:
    name: str
    key: str
    text: str
    mode: str
    position: float | None = None


_SHAPES = {
    'sine': 'SIN', 'square': 'SQR', 'triangle': 'TRI',
    'sawtooth': 'SAW', 'noise': 'NOISE',
}


def _number(value, unit=''):
    v = f'{value:.3f}'.rstrip('0').rstrip('.')
    return f'{v}{unit}' if len(v) < 7 else f'{value:.3g}{unit}'


def controls_for(node):
    """Return each visible physical control tied to canonical node fields."""
    p = node.get('params', {})
    op = node.get('op')
    q = []

    def scale(key, label, lo, hi, fmt, *, mode='dial'):
        n = p.get(key)
        if type(n) not in (int, float) or not math.isfinite(n):
            return
        if mode == 'time':
            pos = math.log1p(max(0, n-lo))/math.log1p(hi-lo)
            mode = 'dial'
        elif mode == 'frequency':
            pos = math.log(max(n,lo)/lo)/math.log(hi/lo)
            mode = 'dial'
        else:
            pos = (n-lo)/(hi-lo)
        q.append(PanelControl(label, key, fmt(n), mode, min(1, max(0, pos))))

    ms = lambda v: _number(v/1000, 's') if v >= 1000 else _number(v, 'ms')
    percent = lambda v: _number(v/10, '%')
    def hz(v):
        n = v/1000
        if n >= 1000:
            return _number(n/1000, 'kHz')
        return _number(n, 'Hz')

    if op in _SHAPES:
        q.append(PanelControl('WAVE', 'op', _SHAPES[op], 'selector'))
        if op != 'noise':
            scale('frequencyMilliHz','RATE',1,12000000,hz,mode='frequency')
        scale('amplitudeMilli','LVL',0,1000,percent,mode='fader')
    elif op == 'envelope':
        scale('attackMs','ATK',0,10000,ms,mode='time')
        scale('releaseMs','REL',0,10000,ms,mode='time')
    elif op == 'lowpass':
        # Alpha is a coefficient in the real integer DSP, not a frequency
        # or traditional resonance value. The silk-screen names it directly.
        scale('alphaMilli','ALPHA',1,1000,percent)
        scale('tailMs','TAIL',0,2000,ms,mode='time')
    elif op == 'delay':
        scale('delayMs','TIME',1,2000,ms,mode='time')
    elif op == 'gain':
        scale('gainMilli','GAIN',0,2000,percent,mode='fader')
    elif op == 'tune':
        scale('semitones','SHIFT',-24,24,lambda v:f'{v:+g}st')
        scale('durationMs','SPAN',1,10000,ms,mode='time')
    elif op == 'transport':
        scale('durationMs','SPAN',1,10000,ms,mode='time')
        points = p.get('points')
        if isinstance(points,list) and points:
            q.append(PanelControl('CURVE','points',f'{len(points)}pts','readout'))
    elif op == 'mix':
        weights = p.get('weights', {})
        if isinstance(weights,dict):
            for name, gain in list(weights.items())[:3]:
                if isinstance(name,str) and type(gain) is int:
                    q.append(PanelControl(name[:8].upper(),f'weights.{name}',percent(gain),'fader',min(1,max(0,gain/2000))))
    return tuple(q)


@lru_cache(maxsize=12)
def _font(size,bold=False):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('DejaVuSansMono'+('-Bold' if bold else '')+'.ttf',size)
    except OSError:
        return ImageFont.load_default(size=size)


def paint_controls(draw, box, node, tube=False, font=None):
    """Paint real controls in a compact faceplate strip; return drawn names."""
    x,y,w,h = map(int, box)
    _f=font or _font
    controls=controls_for(node)
    if not controls or w<32 or h<17:
        return ()
    cap=max(1,w//33)
    controls=controls[:cap]
    sx=w/len(controls)
    fill=(37,29,23) if tube else (13,18,22)
    rim=(111,94,76) if tube else (79,93,101)
    text=(231,213,183) if tube else (189,216,221)
    value=(255,229,175) if tube else (160,255,226)
    marker=(246,201,141) if tube else (95,228,204)
    draw.rounded_rectangle((x,y,x+w-1,y+h-1),radius=3,fill=fill,outline=rim)
    for i, c in enumerate(controls):
        left=int(x+i*sx)
        right=int(x+(i+1)*sx)
        pad=4
        if i:
            draw.line((left,y+4,left,y+h-5),fill=rim)
        label=c.name[:max(2,int((sx-10)/5))]
        draw.text((left+pad,y+2),label,font=_f(8,True),fill=text)
        bottom=y+h-3
        vfont=_f(8)
        area=right-left-2*pad
        val=c.text
        if draw.textlength(val,font=vfont)>area:
            vfont=_f(7)
        vwidth=draw.textlength(val,font=vfont)
        if vwidth>area:
            val=val[:max(1,int(area/4))]
            vwidth=draw.textlength(val,font=vfont)
        if c.mode=='dial' and area-vwidth >= 13 and h>=24:
            cx,cy=left+9,bottom-5
            draw.ellipse((cx-5,cy-5,cx+5,cy+5),fill=(73,67,62) if tube else (54,65,71),outline=rim)
            a=math.radians(132+(c.position or 0)*276)
            draw.line((cx,cy,cx+math.cos(a)*4,cy+math.sin(a)*4),fill=marker,width=1)
        elif c.mode=='fader' and h>=26:
            ay=y+13
            a0,a1=left+pad,right-pad-1
            ax=a0+(a1-a0)*(c.position or 0)
            draw.line((a0,ay,a1,ay),fill=rim,width=1)
            draw.rectangle((ax-2,ay-2,ax+2,ay+2),fill=marker)
        elif c.mode=='selector' and area-vwidth >= 13 and h>=24:
            ax=left+5
            draw.rounded_rectangle((ax,bottom-9,ax+8,bottom),radius=2,fill=(91,78,63) if tube else (40,57,65),outline=rim)
            draw.line((ax+3,bottom-6,ax+6,bottom-8),fill=marker,width=2)
        draw.text((right-pad,bottom),val,font=vfont,anchor='rd',fill=value)
    return tuple(c.name for c in controls)
