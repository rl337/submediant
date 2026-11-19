"""Opaque, tactile control faces for the optional analog instrument rig."""
from functools import lru_cache
import math

from .rig_controls import controls_for


@lru_cache(maxsize=16)
def _font(size, bold=False):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(
            'DejaVuSans' + ('-Bold' if bold else '') + '.ttf', size)
    except OSError:
        return ImageFont.load_default(size=size)


_INK = '#3c3021'
_PRINT = '#67563d'
_PAPER = '#d9c69d'


def _fit(draw, value, width, font):
    # Never print through a panel's screw, adjacent dial, or outer brass rim.
    while value and draw.textlength(value, font=font) > width:
        value = value[:-1]
    return value


def paint_analog_lamp(draw, center, level, size=4):
    """An inset amber jewel and restrained heat halo, independent of DSP."""
    x, y = center
    level = min(1., max(0., float(level)))
    r = max(2, int(size))
    if level > .36:
        f = min(1, (level-.36)/.64)
        for extra in (4,3,2):
            color = (int(113+f*(35-extra*5)), int(74+f*(20-extra*3)), 42)
            draw.ellipse((x-r-extra,y-r-extra,x+r+extra,y+r+extra), fill=color)
    draw.ellipse((x-r-1,y-r-1,x+r+1,y+r+1),fill='#6f4d2a',outline='#e0bf85')
    lamp = (int(85+168*level), int(49+119*level), int(26+44*level))
    draw.ellipse((x-r,y-r,x+r,y+r),fill=lamp,outline='#493225')
    if level > .3:
        draw.ellipse((x-r+2,y-r+1,x+r-1,y+r-3),
                     fill=(int(167+83*level),int(104+110*level),int(49+58*level)))


def _knob(draw, center, radius, position, style):
    cx,cy = center
    r = max(3,radius)
    for i in range(7):
        a=math.radians(140 + 260*i/6)
        rad=r+3
        mid=r+2 if i in (0,3,6) else r+2.5
        draw.line((cx+mid*math.cos(a),cy+mid*math.sin(a),
                   cx+rad*math.cos(a),cy+rad*math.sin(a)),fill=_PRINT)
    draw.ellipse((cx-r-1,cy-r+1,cx+r+2,cy+r+2),fill='#8c7955')
    draw.ellipse((cx-r,cy-r,cx+r,cy+r), fill='#28251e',outline='#574835')
    draw.arc((cx-r+1,cy-r+1,cx+r-1,cy+r-1),start=186,end=325,fill='#6e6453')
    draw.arc((cx-r+1,cy-r+1,cx+r-1,cy+r-1),start=18,end=155,fill='#161711')
    turn= .25 if style == 'selector' else float(position or 0.)
    a=math.radians(140+260*turn)
    p=(cx+(r-2)*math.cos(a),cy+(r-2)*math.sin(a))
    draw.line((cx,cy,p[0],p[1]),fill='#efe0b9',width=1 if r<7 else 2)


def _plate(draw, box, cream=True):
    x,y,w,h=box
    rr=3 if h<36 else 4
    draw.rounded_rectangle((x,y+1,x+w-1,y+h-1),radius=rr,fill='#786247')
    paper=_PAPER if cream else '#b7a884'
    draw.rounded_rectangle((x+1,y,x+w-2,y+h-3),radius=rr,fill=paper,outline='#675741')
    if w>26:
        draw.line((x+5,y+2,x+w-6,y+2),fill='#efdfbb')
    if h>=22 and w>=36:
        for xx in (x+4,x+w-6):
            cy=y+h-6
            draw.ellipse((xx-1,cy-1,xx+1,cy+1),fill='#937b52',outline='#6c5c46')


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
    numbers=f(8,False) if h>=26 else f(7,False)
    _plate(draw,(x,y,w,h))
    lamp=(x+w-9,y+7)
    if h>=20 and w>=48:
        paint_analog_lamp(draw,lamp,level,3)
    title=_fit(draw,label.upper(),w-24 if h>=20 else w-12,labels)
    if title:
        draw.text((x+7,y+3),title,font=labels,fill=_INK,anchor='lt')
    controls=controls_for(node or {})
    if h<21 or w<47:
        return ()
    controls=controls[:max(1,(w-12)//40)]
    if not controls:
        return ()
    cw=(w-14)/len(controls)
    ny=y+h-5
    for i,c in enumerate(controls):
        sx=x+7+i*cw
        show_knob=h>=32 and c.mode!='readout'
        if show_knob:
            _knob(draw,(round(sx+5),ny-6),4 if h<40 else 5,c.position,c.mode)
        indent=13 if show_knob else 0
        printed=f'{c.name} {c.text}'
        if draw.textlength(printed,font=numbers)>cw-indent-1:
            printed=c.text if show_knob else f'{c.name[:3]} {c.text}'
        v=_fit(draw,printed,cw-indent-1,numbers)
        draw.text((sx+indent,max(y+12,ny-8)),v,font=numbers,fill=_INK,anchor='lt')
    return tuple(c.key for c in controls)


def paint_analog_meter(draw, box, level, label='VU', *, font=None):
    """Physical cream VU face, etched tick arc, and a moving needle."""
    x,y,w,h=map(int,box)
    if w<25 or h<15:
        return
    level=min(1.,max(0.,float(level)))
    f=font or _font
    draw.rounded_rectangle((x,y,x+w-1,y+h-1),radius=4,fill='#3d3427',outline='#ad9267')
    draw.rounded_rectangle((x+2,y+2,x+w-3,y+h-3),radius=3,fill='#e0c99b',outline='#695434')
    cx=x+w*.5
    cy=y+h-4
    r=min(w*.48,h*1.2)
    for i in range(11):
        a=math.radians(220+100*i/10)
        es=r*.88 if i%2 else r*.76
        draw.line((cx+math.cos(a)*es,cy+math.sin(a)*es,
                   cx+math.cos(a)*r,cy+math.sin(a)*r),
                  fill='#a14535' if i>7 else '#5e4d36')
    angle=math.radians(220+100*level)
    draw.line((cx,cy,cx+math.cos(angle)*r*.96,cy+math.sin(angle)*r*.96),fill='#883526',width=1 if h<30 else 2)
    draw.ellipse((cx-2,cy-2,cx+2,cy+2),fill='#57432d')
    if w>=60 and h>=27:
        draw.text((x+7,cy-4),label,font=f(7,True),anchor='ld',fill='#473a2b')
    if w>=69 and h>=32:
        draw.line((x+8,y+4,x+w-9,y+4),fill='#f3dfb6')
