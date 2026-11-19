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


_WAVE_DETENTS = ('sine', 'triangle', 'square', 'sawtooth', 'noise')
_SEGMENTS = {
    '0': 'abcdef', '1': 'bc', '2': 'abdeg', '3': 'abcdg', '4': 'bcfg',
    '5': 'acdfg', '6': 'acdefg', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg',
    '-': 'g', '+': '',
}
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
    cx,cy = center
    r = max(3,radius)
    for i in range(7):
        a=math.radians(140 + 260*i/6)
        reach=r+2.5
        inner=r+1.0 if i in (0,3,6) else r+1.5
        draw.line((cx+inner*math.cos(a),cy+inner*math.sin(a),
                   cx+reach*math.cos(a),cy+reach*math.sin(a)),fill=_PRINT)
    draw.ellipse((cx-r,cy-r+1,cx+r+1,cy+r+1),fill='#8c7955')
    draw.ellipse((cx-r,cy-r,cx+r,cy+r), fill='#28251e',outline='#574835')
    draw.arc((cx-r+1,cy-r+1,cx+r-1,cy+r-1),start=186,end=325,fill='#86755d')
    draw.arc((cx-r+1,cy-r+1,cx+r-1,cy+r-1),start=18,end=155,fill='#161711')
    a=math.radians(140+260*position)
    p=(cx+(r-1)*math.cos(a),cy+(r-1)*math.sin(a))
    draw.line((cx,cy,p[0],p[1]),fill='#fff3cb',width=1 if r<7 else 2)


def _travel(draw, x, y, width, position, detents=False):
    # A five-stop switch and continuous fader use real parameter positions.
    draw.rounded_rectangle((x,y-2,x+width,y+2),radius=2,fill='#61523f')
    draw.line((x+1,y-1,x+width-1,y-1),fill='#2c281f')
    for i in range(5 if detents else 3):
        at=x+i*width/(4 if detents else 2)
        draw.line((at,y-4,at,y-3),fill=_PRINT)
    at=x+position*width
    draw.rounded_rectangle((at-3,y-4,at+3,y+4),radius=1,
                           fill='#28251e',outline='#574835')
    draw.line((at-2,y-2,at+2,y-2),fill='#e6d1a6')


def _readout(draw, x, y, width, printed, font):
    """Optional bezel: numeric content is drawn as seven segments, not text."""
    m=_NUMBER.fullmatch(printed)
    if not m:
        return False
    number=m[1].lstrip('+')
    unit=m[2].upper()
    digit_w, digit_h=5, 9
    sizes=[3 if k=='.' else digit_w+1 for k in number]
    unitw=math.ceil(draw.textlength(unit,font=font))+3 if unit else 0
    real_width=sum(sizes)+unitw+5
    if width<real_width:
        return False
    on,off='#efad4b','#432e1c'
    draw.rounded_rectangle((x,y,x+real_width-1,y+digit_h+3),radius=2,
                           fill='#221b15',outline='#705438')
    xx=x+3
    yy=y+2
    for char,glyph in zip(number,sizes):
        if char=='.':
            draw.point((xx,yy+digit_h-1),fill=on)
        else:
            w=digit_w-1
            h=digit_h-1
            draw_specs=(
                ('a',(1,0,w-1,0)), ('b',(w,1,w,h//2-1)),
                ('c',(w,h//2+1,w,h-1)), ('d',(1,h,w-1,h)),
                ('e',(0,h//2+1,0,h-1)), ('f',(0,1,0,h//2-1)),
                ('g',(1,h//2,w-1,h//2)),
            )
            for segment,line in draw_specs:
                x1,y1,x2,y2=line
                draw.line((xx+x1,yy+y1,xx+x2,yy+y2),
                          fill=on if segment in _SEGMENTS[char] else off)
        xx+=glyph
    if unit:
        draw.text((xx+1,yy+2),unit,font=font,fill='#bd9259',anchor='lt')
    return True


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
    tiny=f(7,False)
    _plate(draw,(x,y,w,h))
    lamp=(x+w-9,y+7)
    if h>=20 and w>=48 and node is not None:
        paint_analog_lamp(draw,lamp,level,3)
    title=_fit(draw,label.upper(),w-24 if w>=48 else w-12,labels)
    if h>=20 and title:
        draw.text((x+7,y+3),title,font=labels,fill=_INK,anchor='lt')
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
                              fill=_INK,anchor='lt')
                continue
        draw.text((sx+16,ny-3),_fit(draw,markup,rest,tiny),font=tiny,
                  fill=_INK,anchor='lt')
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
    r=min(w*.44,h-8)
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
