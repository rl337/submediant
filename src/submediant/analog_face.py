"""Opaque, tactile control faces for the optional analog instrument rig."""
from dataclasses import replace
from functools import lru_cache
import math
import re

from .rig_controls import controls_for


@lru_cache(maxsize=16)
def _font(size, bold=False):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(
            'DejaVuSans' + ('-Bold' if bold else '') + '.ttf', size)
    except OSError:
        return ImageFont.load_default(size=size)


def _fit(draw, value, width, font):
    # Never print through a panel's screw, adjacent dial, or outer brass rim.
    while value and draw.textlength(value, font=font) > width:
        value = value[:-1]
    return value


def paint_analog_lamp(draw, center, level, size=4):
    x,y=center;r=max(2,int(size))
    draw.indicator((x-r,y-r,2*r,2*r),min(1,max(0,float(level))))


_WAVE_DETENTS = ('sine', 'triangle', 'square', 'sawtooth', 'noise')
_NUMBER = re.compile(r'([+-]?(?:[0-9]+(?:[.][0-9]+)?|[.][0-9]+))([A-Za-z%]*)$')


def analog_controls_for(node):
    """Only controls with a direct serialized value (not derived counters)."""
    controls = []
    for control in controls_for(node):
        if control.mode == 'selector':
            # The op is a real discrete parameter: the selector's physical
            # path is stable, not a decorative switch stuck at one position.
            detent = _WAVE_DETENTS.index(node['op'])
            control = replace(control, position=detent/(len(_WAVE_DETENTS)-1))
        if control.mode not in ('dial', 'selector', 'fader') or control.position is None:
            continue
        controls.append(control)
    return tuple(controls)


def _knob(draw, center, radius, position):
    x,y=center;r=max(3,radius)
    draw.control((x-r,y-r,2*r,2*r),position)


def _travel(draw,x,y,width,position,detents=False):
    draw.control((x,y-4,width,8),position,'slider')


def _readout(draw,x,y,width,printed,font):
    m=_NUMBER.fullmatch(printed)
    if not m:return False
    number,unit=m[1],m[2].upper()
    digit_width=sum(3 if c=='.' else 6 for c in number)
    unit_width=math.ceil(draw.textlength(unit,font=font))+3 if unit else 0
    if width<digit_width+unit_width+5:return False
    draw.symbol((x,y,digit_width+unit_width+5,12),'readout')
    draw.digits((x+3,y+2,digit_width,9),number,'#efad4b')
    if unit:draw.text((x+digit_width+4,y+4),unit,font=font,fill='#bd9259',anchor='lt')
    return True


def _plate(draw,box,cream=True):
    draw.symbol(box,'readout')


def paint_face_analog(draw, box, node=None, level=0.0, *, label=None, font=None):
    """Paint a compact silk-screened stage with actual printed values and knobs.

    A box as narrow as 74 pixels can show one control. Taller/wider ones
    reveal up to three. No faux rotary is shown for a read-only field.
    Returns the identifiers of the true parameters shown.
    """
    x,y,w,h=map(int,box)
    if w<24 or h<13:
        return ()
    f=font or _font
    if label is None:
        label=(node or {}).get('op','').replace('lowpass','low pass').upper()
    labels=f(8,True) if h>=25 else f(7,True)
    tiny=f(7,False)
    _plate(draw,(x,y,w,h))
    lamp=(x+w-9,y+7)
    if h>=20 and w>=48 and node is not None:
        paint_analog_lamp(draw,lamp,level,3)
    title=_fit(draw,label.upper(),w-24 if w>=48 else w-12,labels)
    if h>=20 and title:
        draw.text((x+7,y+3),title,font=labels,fill=draw.theme.excerpt.ink,anchor='lt')
    controls=analog_controls_for(node or {})
    if h<21 or w<46:
        return ()
    controls=controls[:max(1,(w-12)//31)]
    if not controls:
        return ()
    cw=(w-14)/len(controls)
    compact = h < 32
    ny=y+h-(7 if compact else 10)
    for i,c in enumerate(controls):
        sx=int(x+7+i*cw)
        rest=max(0,int(cw)-16)
        if c.mode=='dial':
            radius=3 if compact else min(7,max(4,int(cw/11)))
            _knob(draw,(sx+5,ny),radius,c.position)
        else:
            _travel(draw,sx+3,ny,11,c.position,detents=c.mode=='selector')
        # Every value printed has a corresponding physical control. In the
        # tiny plates, the needle/throw alone is preferable to fake digits.
        markup = c.text if c.mode=='selector' else c.name
        if not compact and c.mode!='selector':
            if _readout(draw,sx+16,ny-6,rest,c.text,tiny):
                if h>=39:
                    draw.text((sx+17,ny-15),_fit(draw,c.name,rest,tiny),font=tiny,
                              fill=draw.theme.excerpt.ink,anchor='lt')
                continue
        draw.text((sx+16,ny-3),_fit(draw,markup,rest,tiny),font=tiny,
                  fill=draw.theme.excerpt.ink,anchor='lt')
    return tuple(c.key for c in controls)


def paint_analog_meter(draw,box,level,label='VU',*,font=None):
    x,y,w,h=map(int,box)
    if w<25 or h<15:return
    draw.control(box,min(1,max(0,float(level))),'gauge')
    if w>=60 and h>=27:draw.text((x+7,y+h-4),label,font=(font or _font)(7,True),anchor='ld',fill=draw.theme.excerpt.edge)
