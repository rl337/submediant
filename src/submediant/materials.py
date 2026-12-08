"""Floor materials and contact shadows for the optional top-down patchboard view.

All textures are deterministic and Pillow is imported only when video needs it.
Boxes are (x, y, width, height), in display pixels.
"""
from functools import lru_cache
from math import cos, radians, sin
import random

import numpy as np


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

