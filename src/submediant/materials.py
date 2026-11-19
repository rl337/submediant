"""Procedural hardware materials for the optional top-down patchboard view.

All textures are deterministic and Pillow is imported only when video needs it.
Boxes are (x, y, width, height), in display pixels.
"""
from functools import lru_cache
from hashlib import blake2b
from math import cos, radians, sin
import random

import numpy as np


def _seed(value):
    return int.from_bytes(blake2b(repr(value).encode(), digest_size=8).digest(), 'big')


def _rgb(a):
    return tuple(np.clip(np.rint(a), 0, 255).astype(int))


@lru_cache(maxsize=4)
def _floor_data(size, tube):
    from PIL import Image, ImageDraw, ImageFilter

    w, h = size
    rng = np.random.default_rng(2476 if tube else 1994)

    def noise(dx, dy):
        raw = rng.integers(0, 256, (max(2, dy), max(2, dx)), dtype=np.uint8)
        expanded = Image.fromarray(raw).resize((w, h), Image.Resampling.BICUBIC)
        return (np.asarray(expanded, dtype=np.float32) - 127.5) / 48

    y, x = np.ogrid[:h, :w]
    light = 7 - 18 * ((x / w - .38) ** 2 + (y / h - .20) ** 2)
    fine = (rng.random((h, w), dtype=np.float32) - .5) * 7
    if tube:
        value = light + 5.0 * noise(w//74, h//74) + 3.2 * noise(w//16, h//16) + 1.5 * noise(w//5, h//5) + fine
        base = np.broadcast_to(np.array([111., 107., 101.]), (h, w, 3))
    else:
        # Evaluate the infinite vinyl pattern in rotated tile coordinates.
        # An inverse map gives a slight leftward lean, with no blank wedges
        # because every screen pixel is covered rather than rotating a crop.
        length = 160
        angle = radians(4)
        sx, sy = x - (w-1)/2, y - (h-1)/2
        u0 = sx*cos(angle) - sy*sin(angle) + (w-1)/2 + 44
        v0 = sx*sin(angle) + sy*cos(angle) + (h-1)/2 + 19
        u, v = u0 % length, v0 % length
        tile = (np.floor(u0/length) + np.floor(v0/length)) % 2 != 0
        base = np.where(tile[..., None], [125., 131., 122.], [157., 148., 124.])
        value = light + 1.6 * noise(w//81, h//31) + 2.8 * noise(w//14, h//45) + 1.0 * fine
        seam = np.minimum(np.minimum(u, length-u), np.minimum(v, length-v))
        value -= 13 * np.clip(1.5-seam, 0, 1)
        value += 6 * np.clip(1-abs(np.minimum(u,v)-2.5), 0, 1)

    raster = Image.fromarray(np.clip(base + value[..., None], 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(raster, 'RGBA')
    pr = random.Random(38422 if tube else 1994)
    for _ in range((w*h)//(360 if tube else 530)):
        xx, yy = pr.randrange(w), pr.randrange(h)
        rx = pr.choices((1, 2, 3, 4), (57, 32, 8, 3))[0]
        if tube:
            draw.ellipse((xx, yy, xx+rx, yy+max(1, rx//2)), fill=pr.choice(
                ((45, 42, 38, 37), (219, 212, 190, 25), (68, 63, 48, 25))))
        else:
            draw.line((xx, yy, xx+rx+2, yy+rx//2), fill=pr.choice(
                ((77, 85, 74, 36), (222, 213, 178, 41), (125, 104, 88, 30))), width=1)
    if tube:
        # Low-contrast, diffuse aggregate shadows avoid a keyboard-sized grid.
        haze = Image.new('RGBA', size)
        hd = ImageDraw.Draw(haze)
        for _ in range(10):
            xx, yy = pr.randrange(w), pr.randrange(h)
            rx = pr.randrange(19, 93)
            hd.ellipse((xx-rx, yy-rx//3, xx+rx, yy+rx//3), fill=(42, 40, 36, 15))
        raster.paste(haze, (0, 0), haze.filter(ImageFilter.GaussianBlur(13)).getchannel('A'))
    return raster


def floor(size, tube):
    """A fresh RGB image based on a cached, deterministic floor texture."""
    return _floor_data(tuple(size), tube).copy()


def surface(image, tube):
    """Replace an RGB canvas with the skin's floor material in-place."""
    image.paste(_floor_data(image.size, tube))


@lru_cache(maxsize=128)
def _shadow_mask(width, height, tube):
    from PIL import Image, ImageDraw, ImageFilter
    pad = 14
    rc = 7 if tube else 4
    dims = width+4*pad, height+4*pad
    def shadow(dx, dy, strength, radius):
        mask = Image.new('L', dims)
        ImageDraw.Draw(mask).rounded_rectangle((pad+dx, pad+dy, pad+width+dx, pad+height+dy), radius=rc, fill=strength)
        return mask.filter(ImageFilter.GaussianBlur(radius))

    from PIL import ImageChops
    return ImageChops.lighter(shadow(2, 3, 148, 2.6), shadow(7, 9, 108 if tube else 94, 6.0))


def paint_shadow(image, box, tube):
    """Composite the shadow onto the surface, before drawing cables/chassis."""
    x, y, w, h = map(int, box)
    if w < 4 or h < 4:
        return
    shade = (24, 20, 16) if tube else (22, 24, 26)
    mask = _shadow_mask(w, h, tube)
    image.paste(shade, (x-14, y-14, x-14+mask.width, y-14+mask.height), mask)


_PEDALS = ((105, 51, 37), (67, 86, 72), (127, 95, 47), (76, 72, 98),
           (118, 60, 54), (61, 86, 104), (101, 94, 69))


@lru_cache(maxsize=160)
def _shell_image(size, tube, kind, identity):
    from PIL import Image, ImageDraw

    w, h = size
    if w < 1 or h < 1:
        raise ValueError('Physical chassis must have positive dimensions')
    seed = _seed(identity)
    pr = random.Random(seed)
    rng = np.random.default_rng(seed)
    shell = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(shell)
    radius = min(8 if tube else 5, h//4, w//4)
    paint = _PEDALS[seed % len(_PEDALS)] if tube else (36, 40, 44)
    if kind == 'monitor':
        paint = (81, 72, 62) if tube else (32, 35, 40)
    if kind == 'bank':
        paint = (56, 65, 62) if tube else (32, 36, 40)

    # A narrow cast-aluminum lip and visible right/bottom wall, even from
    # overhead; the tighter contact shadow makes the weight feel plausible.
    d.rounded_rectangle((0, 1, w-1, h-1), radius, fill=(37, 34, 30) if tube else (17, 19, 23))
    if min(w,h) < 11:
        return shell
    inner = (1, 0, w-3, h-4)
    mask = Image.new('L', (w,h))
    ImageDraw.Draw(mask).rounded_rectangle(inner, radius, fill=255)
    yy,xx = np.ogrid[:h,:w]
    lighting = 11 - 14 * yy/max(h-1, 1) + 6 * (1-xx/max(w-1, 1))
    grain = (rng.random((h,w)) - .5) * (5.5 if tube else 3.2)
    brushed = (rng.random((h,1)) - .5) * (1.0 if tube else 3.0)
    field = np.clip(np.array(paint) + (lighting + grain + brushed)[...,None], 0, 255).astype(np.uint8)
    shell.paste(Image.fromarray(field), (0,0), mask)
    d = ImageDraw.Draw(shell)
    d.rounded_rectangle(inner, radius, outline=_rgb(np.array(paint)+34))
    d.line((radius, 1, w-radius-4, 1), fill=_rgb(np.array(paint)+48), width=1)
    d.line((radius, h-5, w-radius-4, h-5), fill=_rgb(np.array(paint)-24), width=1)

    if tube:
        # Wear outside readout: tiny interrupted chips and exposed metal.
        n = min(45, (w+h)//4)
        for _ in range(n):
            edge = pr.randrange(4)
            pos = pr.random()
            if edge < 2:
                x = int(10+pos*max(1,w-22)); y = 3 if not edge else h-7
                dx,dy = pr.randint(1,4), pr.choice((-1,0,1))
            else:
                x = 3 if edge == 2 else w-6; y = int(10+pos*max(1,h-24))
                dx,dy = pr.choice((-1,0,1)),pr.randint(1,3)
            d.line((x,y,x+dx,y+dy), fill=pr.choice(((145,133,109), (190,175,145), (60,53,43))), width=1)
        if w >= 64 and h >= 72 and kind=='pedal':
            # The footswitch is intentionally stubby and below the control
            # area. The owner can overlay an active tube/readout independently.
            cx,cy=w-14,h-13
            d.ellipse((cx-7,cy-6,cx+7,cy+7), fill=(41,35,29), outline=(25,23,22))
            d.ellipse((cx-6,cy-6,cx+6,cy+5), fill=(145,140,128), outline=(205,196,174))
            d.ellipse((cx-3,cy-4,cx+3,cy+2), fill=(170,163,147), outline=(222,213,190))
    elif h>=30 and w>=32:
        # Side-wall vents, brushed aluminum line, and no fake scratches.
        d.line((8,h-9,w-9,h-9), fill=(68,75,81))
        for xx in range(10,min(w-12, 40),4):
            d.line((xx,h-9,xx+1,h-6), fill=(23,25,28), width=1)

    if w>=29 and h>=26:
        for cx,cy in ((7,7),(w-9,7),(7,h-10),(w-9,h-10)):
            if tube and kind=='pedal' and w>=64 and h>=72 and cx==w-9 and cy==h-10:
                continue
            d.ellipse((cx-2,cy-2,cx+2,cy+2), fill=(32, 31, 30),
                      outline=(156,147,129) if tube else (89,95,102))
            d.line((cx-1,cy+1,cx+1,cy-1),fill=(123,113,101) if tube else (72,74,77))
    return shell


def paint_readout(draw, box, tube):
    """Add an inset surround and dark glass below a dynamic widget."""
    x,y,w,h = map(int,box)
    if w < 4 or h < 4:
        return
    d = draw
    rim = (101,81,56) if tube else (89,101,109)
    edge = (48,37,24) if tube else (26,32,39)
    d.rounded_rectangle((x-2,y-2,x+w+1,y+h+1), radius=4, fill=edge, outline=rim)
    d.rounded_rectangle((x,y,x+w-1,y+h-1), radius=3, fill=(22,17,13) if tube else (8,13,17))
    if h > 12 and w>12 and not tube:
        d.polygon(((x+2,y+2),(x+w-2,y+2),(x+w-2,y+5),(x+2,y+10)),
                  fill=(25,34,40))
        d.line((x+3,y+1,x+w-4,y+1),fill=(56,67,73),width=1)


def paint_chassis(image, box, tube, kind='pedal', identity='', display=None):
    """Paint a case; labels, trace, tube, and port sockets are separate layers."""
    from PIL import ImageDraw

    x,y,w,h = map(int,box)
    shell = _shell_image((w,h), bool(tube), kind, str(identity))
    image.paste(shell, (x,y), shell)
    if display:
        paint_readout(ImageDraw.Draw(image), display, bool(tube))


def pedal(draw, rect, tube, level=0., accent=None, unit_key='', kind='pedal'):
    """Draw-compatible wrapper for case artwork (not the shadow)."""
    # Signal activity belongs to the caller's front-panel widgets.
    del level, accent
    paint_chassis(draw._image, rect, tube, kind=kind, identity=unit_key)


def monitor(draw, rect, tube):
    paint_chassis(draw._image, rect, tube, kind='monitor', identity='master')
