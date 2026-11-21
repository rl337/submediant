"""Onset-align and compare cymbal one-shots independently of overall level."""
from __future__ import annotations

from functools import lru_cache
from math import gcd
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile


def load(path: str | Path, rate: int) -> np.ndarray:
    sr, raw = wavfile.read(path)
    x = raw.astype(np.float64)
    if raw.dtype == np.uint8:
        x = (x - 128) / 128
    elif raw.dtype.kind == "i":
        x /= 2 ** (8 * raw.dtype.itemsize - 1)
    if x.ndim == 2:
        x = x.mean(axis=1)
    if sr != rate:
        g = gcd(sr, rate)
        x = signal.resample_poly(x, rate // g, sr // g)
    return x


def align(x: np.ndarray, rate: int) -> tuple[np.ndarray, int]:
    # One ms power distinguishes pre-roll / noise from the actual hit. Keep
    # at most one ms ahead of threshold; avoid attack-normalization by peak.
    step = round(rate / 1000)
    pad = (-len(x)) % step
    rms = np.sqrt(np.mean(np.pad(x, (0, pad)).reshape(-1, step) ** 2, axis=1))
    early = rms[: max(1, min(len(rms), 140))]
    peak = np.max(early)
    if not np.isfinite(peak) or peak <= 1e-12:
        raise ValueError("silent, nonfinite or leading silence >140 ms")
    ix = max(0, int(np.argmax(early >= peak * 0.07)) - 1) * step
    return x[ix:], ix


def prepare(x: np.ndarray, rate: int, dur: float) -> np.ndarray:
    length = int(round(rate * dur))
    x, _ = align(x, rate)
    return np.pad(x[:length], (0, max(0, length - len(x))))


def db(x, floor=1e-12):
    return 10 * np.log10(np.maximum(x, floor))


@lru_cache(maxsize=16)
def bank(rate: int, n: int) -> np.ndarray:
    hz = np.fft.rfftfreq(n, d=1 / rate)
    edges = np.array([150, 300, 600, 1100, 2000, 2900, 4000, 5400,
                      7000, 8900, 11000, 11900, 13500, 16500, 19500, 21400])
    edges = edges[edges <= rate / 2]
    centers = np.sqrt(edges[:-1] * edges[1:])
    return np.vstack([
        np.maximum(0, np.minimum((hz - lo) / (mid - lo),
                                 (hi - hz) / (hi - mid)))
        for lo, mid, hi in zip(edges[:-1], centers, edges[1:])
    ])


def describe(x: np.ndarray, rate: int) -> dict:
    # Fixed bandwidth windows capture attack, body, and sparse decaying tail;
    # separate fine-grained time envelopes avoid optimizing phase/noise seeds.
    n = 512 if rate <= 24000 else 1024
    hop = round(rate * .01)
    w = np.hanning(n)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, (n // 2, n // 2)), n)[::hop]
    p = abs(np.fft.rfft(frames * w, axis=-1)) ** 2
    bands = bank(rate, n)
    profiles = np.einsum("tf,bf->tb", p, bands, optimize=False)
    total_t = profiles.sum(axis=1)
    tt = np.arange(len(total_t)) * hop / rate
    cuts = [.02, .06, .15, .33, .7, 1.35, 2.5, 4.5] 
    i_windows = np.searchsorted(tt, [0, *cuts])
    windows = [profiles[a:b].sum(axis=0) for a, b in zip(i_windows[:-1], i_windows[1:]) if b > a]
    windows = np.asarray(windows)
    spec = np.sum(windows, axis=0)
    mass = windows.sum(axis=1)
    energy = np.r_[0, np.cumsum(x ** 2)]
    micro = np.unique(np.clip(np.round(rate * np.array([0, .001, .003,
                  .006, .012, .024, .045, .08, .14, .24, .4, .7,
                  1.2, 1.8, 2.7, 4, 5.])), 0, len(x)).astype(int))
    micro_power = np.diff(energy[micro])
    eps = max(np.max(mass), 1e-24) * 1e-8
    return dict(
        spec=np.clip(db(spec / max(spec.sum(), eps)), -56, 0),
        time=np.clip(db(micro_power / max(micro_power.max(), 1e-24)), -48, 0),
        motion=np.clip(db(windows / np.maximum(mass[:, None], eps)), -47, 0),
        weights=np.maximum(0, 1 + db(mass / max(np.max(mass), eps)) / 42),
        e50_ms=1000*np.searchsorted(energy, energy[-1] * .5)/rate,
        e90_ms=1000*np.searchsorted(energy, energy[-1] * .9)/rate,
        e99_ms=1000*np.searchsorted(energy, energy[-1] * .99)/rate,
        centroid_hz=float(np.sum(p * np.fft.rfftfreq(n, 1/rate)) / max(p.sum(), eps)),
        bass_pct=100 * float(p[:, :int(150 / (rate/n)) + 1].sum()) / max(p.sum(), eps),
    )


def score(a: dict, b: dict) -> dict:
    # a=generated, b=target. Joint spectral timing uses the target
    # weights so a missing wash cannot escape that component.
    spectrum = float(np.mean(np.abs(a["spec"] - b["spec"])))
    envelope = float(np.mean(np.abs(a["time"] - b["time"])))
    evolves = float(np.average(np.mean(np.abs(a["motion"] - b["motion"]), axis=1),
                               weights=b["weights"] + .05))
    return {
        "weighted_distance": .42 * spectrum + .38 * envelope + .20 * evolves,
        "spectrum_db_mae": spectrum,
        "envelope_db_mae": envelope,
        "evolving_spectrum_db_mae": evolves,
    }


if __name__ == "__main__":
    import argparse
    import json

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio", nargs="+")
    p.add_argument("--rate", type=int, default=48000)
    p.add_argument("--seconds", type=float, default=4.5)
    args = p.parse_args()
    x = [describe(prepare(load(p, args.rate), args.rate, args.seconds), args.rate) for p in args.audio]
    for i, (p, d) in enumerate(zip(args.audio, x)):
        q = {k: v for k, v in d.items() if np.isscalar(v)}
        if i > 0:
            q.update(score(d, x[0]))
        print(p, json.dumps(q))
