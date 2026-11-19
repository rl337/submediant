"""Hand-laid floor labels, independent of installed fonts and the audio clock."""
from functools import lru_cache
from hashlib import blake2b
import random
import unicodedata


# Loose, single-stroke uppercase lettering on a 6×8 grid. Each pair is x,y.
_STROKES = {
    'A':'08 30 68/16 55', 'B':'08 00 40 51 53 44 04/44 65 67 58 08',
    'C':'61 40 20 02 06 28 58 67', 'D':'08 00 30 51 63 66 48 08',
    'E':'60 00 08 68/04 44', 'F':'08 00 60/04 44',
    'G':'61 40 20 02 06 28 58 67 65 35', 'H':'00 08/60 68/04 64',
    'I':'10 50/30 38/18 58', 'J':'20 60 66 48 28 07',
    'K':'00 08/60 04 68', 'L':'00 08 68',
    'M':'08 00 34 60 68', 'N':'08 00 68 60',
    'O':'20 40 62 66 48 28 06 02 20', 'P':'08 00 40 61 63 44 04',
    'Q':'20 40 62 66 48 28 06 02 20/45 69', 'R':'08 00 40 61 63 44 04/34 68',
    'S':'61 40 20 01 03 24 55 66 58 18 07', 'T':'00 60/30 38',
    'U':'00 06 28 48 66 60', 'V':'00 38 60',
    'W':'00 18 34 58 60', 'X':'00 68/60 08',
    'Y':'00 34 60/34 38', 'Z':'00 60 08 68',
    '0':'20 40 62 66 48 28 06 02 20', '1':'13 30 38/18 58',
    '2':'02 20 50 62 54 16 08 68', '3':'01 20 50 62 44 64 66 48 18 07',
    '4':'40 04 64/50 58', '5':'60 10 04 44 65 67 48 18 07',
    '6':'51 30 12 06 28 48 66 55 25 05', '7':'00 60 28',
    '8':'20 40 61 63 44 24 03 01 20/24 05 07 28 48 67 65 44',
    '9':'67 48 28/66 62 40 20 02 04 25 45 65',
    '-':'14 54', '/':'09 60', '.':'38 39', ':':'33 34/37 38',
    '+':'14 54/32 36', '&':'68 05 02 20 40 52 23 05 07 28 48 65',
    '(':'50 32 26 48', ')':'10 32 46 28', '?':'02 20 50 62 53 35/38 39',
}


@lru_cache(maxsize=160)
def _label(text, size, tape):
    rng = random.Random(int.from_bytes(blake2b(text.encode(), digest_size=8).digest(), 'big'))
    text = unicodedata.normalize('NFKD', text.upper())
    s = size / 8
    out = []
    pen = 0.
    for char in text:
        if unicodedata.combining(char):
            continue
        if char.isspace():
            pen += size * .51
            continue
        glyph = _STROKES.get(char, _STROKES['?'])
        rise = rng.uniform(-.65, .65)
        height = rng.uniform(.90, 1.02)
        slant = rng.uniform(-.13, .10)
        for path in glyph.split('/'):
            out.append(tuple(
                (round(pen + s*(int(x) + slant*int(y) + rng.uniform(-.19,.19)), 2),
                 round(s*(rise + int(y)*height + rng.uniform(-.19,.19)) + pen*(-.025 if tape else -.043), 2))
                for x,y in path.split()
            ))
        pen += s*rng.uniform(6.9, 7.75)
    return pen, tuple(out)


def _draw(draw, xy, text, size, anchor, tape):
    width, strokes = _label(text, size, tape)
    if not strokes:
        return
    x, y = xy
    if anchor == 'rt':
        x -= width
    elif anchor == 'mt':
        x -= width/2
    elif anchor != 'lt':
        raise ValueError('Expected a top anchor for a floor label')
    y += width*(.025 if tape else .043)
    if tape:
        left, right = x-7, x+width+5
        top, bottom = y-5, y+size+5
        dy = width*.025
        ragged = [(left,top+1), (right,top-dy), (right-2,top+3-dy),
                  (right+2,top+8-dy), (right,top+12-dy),
                  (right+1,bottom-dy), (left,bottom+1), (left+2,bottom-4),
                  (left-1,top+7)]
        draw.polygon([(a+1,b+2) for a,b in ragged], fill='#827963')
        draw.polygon(ragged, fill='#ddcca0')
        draw.line((left+3,top+2,right-3,top+1-dy),fill='#eddfb8',width=1)
        draw.line((left+4,bottom-1,right-3,bottom-2-dy),fill='#bfaa7b',width=1)
    for j,path in enumerate(strokes):
        path = [(x+a,y+b) for a,b in path]
        if tape:
            draw.line(path, fill=('#353238' if j%3 else '#413941'), width=1 if size<13 else 2)
        else:
            draw.line(path, fill='#786f60', width=3 if size>=13 else 2)
            color = ('#c7bca5','#c1b8a7','#a89f8f','#d5c9b2')[j%4]
            draw.line(path, fill=color, width=1)
            for k,(a,b) in enumerate(path):
                if (k+j)%3 == 0:
                    draw.point((a+1,b+1),fill='#b2a995')


def chalk_label(draw, xy, text, *, size=14, anchor='lt'):
    """Scribble a stable, dusty chalk label straight onto the concrete."""
    _draw(draw, xy, text, size, anchor, False)


def tape_label(draw, xy, text, *, size=14, anchor='lt'):
    """Letter a slightly skewed, torn strip of masking tape with marker."""
    _draw(draw, xy, text, size, anchor, True)


@lru_cache(maxsize=160)
def _painter_layout(text, size):
    """Stable but independent tilts/tears, without disturbing the LED tape."""
    from math import cos, radians, sin

    width, strokes = _label(text, size, True)
    if not strokes:
        return 0, (), (), (), ()
    key = int.from_bytes(blake2b(('painters:'+text).encode(),digest_size=8).digest(),'big')
    rng = random.Random(key)
    # Angle the actual torn strip and ink together; the hand lettering's
    # existing slight rise remains too, like a quickly lettered cable label.
    angle = radians((-1 if key & 1 else 1)*rng.uniform(3.2, 5.6))
    ca, sa = cos(angle), sin(angle)
    left, right = -7, width+7
    top, bottom = -6, size+5
    strip = [
        (left+1,top+1), (right-1,top), (right+1,top+3),
        (right-2,top+6), (right+2,top+10), (right,top+13),
        (right+1,bottom-3), (right-1,bottom),
        (left+1,bottom-1), (left-2,bottom-4), (left+1,bottom-7),
        (left-1,top+11), (left+2,top+7), (left-2,top+4),
    ]
    center = width / 2
    transformed = [((a-center)*ca-b*sa, (a-center)*sa+b*ca) for a,b in strip]
    min_x, max_x = min(a for a,_ in transformed),max(a for a,_ in transformed)
    min_y = min(b for _,b in transformed)

    def point(a,b):
        return ((a-center)*ca-b*sa-min_x, (a-center)*sa+b*ca-min_y)

    outline = tuple(point(a,b) for a,b in strip)
    ink = tuple(tuple(point(a,b+width*.014) for a,b in path) for path in strokes)
    edge = (point(left+4,top+2),point(right-4,top+2),
            point(left+4,bottom-2),point(right-4,bottom-2))
    fibers = []
    for _ in range(max(3,int(width//4))):
        a = rng.uniform(left+3,right-3)
        b = rng.uniform(top+3,bottom-3)
        fibers.append((point(a,b),point(a+rng.uniform(.5,1.6),b)))
    return max_x-min_x, outline, ink, edge, tuple(fibers)


def painter_tape_label(draw, xy, text, *, size=14, anchor='lt'):
    """Letter a torn, angled strip of blue painter's tape in black marker."""
    width, border, ink, edge, fibers = _painter_layout(text, size)
    if not border:
        return
    x,y=xy
    if anchor=='rt':
        x-=width
    elif anchor=='mt':
        x-=width/2
    elif anchor!='lt':
        raise ValueError('Expected a top anchor for a floor label')
    # Keep the ink near the prior chalk anchor, not the outer tape margin.
    if anchor=='lt':
        x-=5
    elif anchor=='rt':
        x+=5
    y-=3

    def move(points, dx=0, dy=0):
        return [(x+a+dx,y+b+dy) for a,b in points]

    draw.polygon(move(border,1,2),fill='#435358')
    draw.polygon(move(border),fill='#528aca')
    draw.line(move(edge[:2]),fill='#70a3d8',width=1)
    draw.line(move(edge[2:]),fill='#3e6ea7',width=1)
    for j,fiber in enumerate(fibers):
        draw.line(move(fiber),fill='#588dca' if j%3 else '#4e85c3')
    for j,path in enumerate(ink):
        draw.line(move(path),fill='#15171a' if j%3 else '#202023',
                  width=1 if size<13 else 2)
