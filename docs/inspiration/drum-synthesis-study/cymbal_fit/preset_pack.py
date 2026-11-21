"""Package and render four compatible band-probe presets, without references."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from fit_band_probe import BANDS, Probe, RATE, SECONDS

NAMES={"hhc":"closed-hat", "hho":"open-hat", "crash":"crash", "ride":"ride"}
KEYS=["fast_rt60_s","slow_base_rt60_s","fast_rise_s","slow_rise_s","slow_gain","tick_gain",
      "soft_knock_gain","ring_gain",*[f"band_{lo}_{hi}_db" for lo,hi in BANDS],"slow_spectral_tilt_octaves"]

def make(folder):
    return {
        "schema": "submediant-band-probe-v1",
        "sample_rate": RATE,
        "model": "fixed overlapping bandpasses; short excitation, longer wash with spectral decay tilt, transient and modal ring",
        "production_integrated": False,
        "source_pcm_needed": False,
        "presets": {NAMES[key]: {"voice":key, "duration":SECONDS[key], "parameters":json.loads(
                       (folder/f"{key}-band-probe.json").read_text())["parameters"]}
                    for key in NAMES}
    }

def synthesize(kit, name, seed=338, velocity=0.8, choke=None):
    preset=kit["presets"][name]
    out=Probe(preset["voice"],seed).synthesize([preset["parameters"][k] for k in KEYS])*(velocity/.8)
    if choke is not None:
        if choke < 0:
            raise ValueError("choke must be a nonnegative time in seconds")
        i=round(choke*RATE)
        m=min(round(.005*RATE),len(out)-i)
        if m>0:
            out[i:i+m]*=.5*(1+np.cos(np.linspace(0,np.pi,m)))
            out[i+m:]=0
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    c=sub.add_parser("create")
    c.add_argument("reports",type=Path)
    c.add_argument("pack",type=Path)
    c.add_argument("--closed-hat-report",type=Path)
    r=sub.add_parser("render")
    r.add_argument("pack",type=Path)
    r.add_argument("voice",choices=NAMES.values())
    r.add_argument("wav",type=Path)
    r.add_argument("--seed",type=int,default=338)
    r.add_argument("--velocity",type=float,default=.8)
    r.add_argument("--choke",type=float)
    a=p.parse_args()
    if a.action=="create":
        kit=make(a.reports)
        if a.closed_hat_report:
            kit["presets"]["closed-hat"]["parameters"]=json.loads(a.closed_hat_report.read_text())["parameters"]
            kit["presets"]["closed-hat"]["calibration"]="balanced mid and matched overhead target"
        a.pack.write_text(json.dumps(kit,indent=2)+"\n")
    else:
        kit=json.loads(a.pack.read_text())
        wavfile.write(a.wav,RATE,synthesize(kit,a.voice,a.seed,a.velocity,a.choke).astype(np.float32))
