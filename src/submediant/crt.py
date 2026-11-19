"""Period-style CRT diagnostics for the post-mix signal, not an audio effect."""
from functools import lru_cache

import numpy as np

SAMPLE_RATE = 24000
FFT_SIZE = 4096
MIN_HZ = 20
MAX_HZ = SAMPLE_RATE / 2
FLOOR_DBFS = -72


@lru_cache(maxsize=16)
def _sweep_bins(columns):
    frequencies = np.fft.rfftfreq(FFT_SIZE, 1 / SAMPLE_RATE)
    edges = np.geomspace(MIN_HZ, MAX_HZ, columns + 1)
    bounds = np.searchsorted(frequencies, edges)
    bounds[-1] = len(frequencies)  # Include actual Nyquist.
    return tuple((int(a), int(b)) for a, b in zip(bounds[:-1], bounds[1:]))


@lru_cache(maxsize=24)
def _window(count):
    return np.hanning(count)


def spectrum_sweep(samples, columns=128):
    """Log-frequency peak trace, calibrated to full-scale sine in dBFS.

    A display column includes the maximum of bins that map there; a column
    narrower than one FFT bin interpolates neighboring bin magnitudes. Zero
    padding stabilizes frequency coordinates during the first video frames.
    """
    x = np.asarray(samples[-FFT_SIZE:], dtype=np.float64) / 32768.0
    if len(x) < 8:
        return np.full(columns, FLOOR_DBFS, dtype=np.float64)
    window = _window(len(x))
    amplitude = np.abs(np.fft.rfft(x * window, n=FFT_SIZE)) * (2 / window.sum())
    amplitude[-1] *= .5
    curve = np.interp(np.geomspace(MIN_HZ, MAX_HZ, columns),
                      np.fft.rfftfreq(FFT_SIZE, 1 / SAMPLE_RATE), amplitude)
    for i, (lo, hi) in enumerate(_sweep_bins(columns)):
        if hi > lo:
            curve[i] = amplitude[lo:hi].max()
    return np.clip(20 * np.log10(np.maximum(curve, 1e-10)), FLOOR_DBFS, 0)


def _triggered_window(samples, count=432):
    samples = np.asarray(samples[-768:], dtype=np.float64) / 32768.0
    if len(samples) <= count:
        return samples
    n = len(samples) - count
    edges = np.flatnonzero((samples[:n] < 0) & (samples[1:n+1] >= 0))
    start = int(edges[-1]) + 1 if len(edges) else n
    return samples[start:start+count]


def _caption(draw, ink, xy, label, font=None, anchor='lt'):
    if font is not None:
        draw.text(xy, label, font=font(8, True), fill=ink, anchor=anchor)


def _grid(draw, box, *, divisions):
    x, y, w, h = box
    draw.rounded_rectangle((x-3, y-3, x+w+3, y+h+3), radius=5,
                           fill='#081410', outline='#26382a')
    draw.rounded_rectangle((x, y, x+w, y+h), radius=3, fill='#112319')
    for i in range(1, divisions):
        a = x + i*w/divisions
        draw.line((a,y+1,a,y+h-1), fill='#284333')
    for i in range(1, 4):
        b = y + i*h/4
        draw.line((x+1,b,x+w-1,b), fill='#3c5742' if i==2 else '#284333')


def _beam(draw, points):
    if len(points) > 1:
        draw.line(points, fill='#224b34', width=5, joint='curve')
        draw.line(points, fill='#468963', width=3, joint='curve')
        draw.line(points, fill='#b4f7a8', width=1)


def paint_crt_monitor(draw, box, history, *, font=None):
    """Paint a split CRT panel: triggered time trace and a swept frequency trace."""
    x,y,w,h = map(int,box)
    if w < 126 or h < 38:
        return
    draw.rounded_rectangle((x,y,x+w-1,y+h-1), radius=9,
                           fill='#151c15', outline='#827352', width=2)
    left=x+8
    top=y+17
    pair_h=h-24
    gap=17
    a=(w-16-gap)//2
    b=w-16-gap-a
    right=left+a+gap
    _grid(draw,(left,top,a,pair_h),divisions=8)
    _grid(draw,(right,top,b,pair_h),divisions=8)
    _caption(draw,'#aaa18b',(left,y+5),'TIME / TRIGGER',font)
    _caption(draw,'#aaa18b',(right,y+5),'FREQUENCY / LOG',font)
    _caption(draw,'#aaa18b',(right+b,y+5),'20 Hz - 12 kHz',font,anchor='rt')
    wave = _triggered_window(history)
    if len(wave)>1:
        steps=min(a-7,len(wave))
        interpolated=np.interp(np.linspace(0,len(wave)-1,steps),np.arange(len(wave)),wave)
        points=[(left+4+i*(a-8)/max(1,steps-1),
                 top+pair_h/2-np.clip(v,-1,1)*max(1,pair_h/2-3))
                for i,v in enumerate(interpolated)]
        _beam(draw,points)
    levels = spectrum_sweep(history, min(180,b-7))
    points=[(right+4+i*(b-8)/(len(levels)-1),
             top+pair_h-3-(v-FLOOR_DBFS)/(0-FLOOR_DBFS)*(pair_h-6))
            for i,v in enumerate(levels)]
    _beam(draw,points)
