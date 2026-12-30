"""Replay batch 33 against the single pinned Brazz voice attack host."""
from hashlib import sha256
from pathlib import Path
from itertools import product
import sys

import numpy as np
from pyiv import get_injector
from scipy.signal import find_peaks

from submediant.register_tracks import RegisterTracksConfig, RegisterMeter, VentTransfer, VentGuide, GuideBreath
from submediant.reed_motion import ReedMotionConfig, TonguedReed
from submediant.brass_color import BrassColorConfig, DiodeLowpass, BellShelf
from submediant.wind_excitation import WindExcitationConfig
from submediant.brass_attack import BrassVoices, BrassMeter
from submediant.string_ports import StringPortsConfig, BridgeTransfer
from submediant.string_release import BridgeMode, ForcePulse, BridgeAttack
from acceptance.branches import runs, BranchesActions
from acceptance.vents import cylinder
from acceptance.starts import register_ok, targets
from acceptance.stringports import taps, relative


class Lab(RegisterTracksConfig, ReedMotionConfig, BrassColorConfig, WindExcitationConfig, StringPortsConfig):
    pass


def branches(lab):
    voice, reed, meter = map(lab.inject, (GuideBreath, TonguedReed, RegisterMeter))
    result = BranchesActions(voice, reed, meter).map_branches()
    assert result["controls"] and result["reed_pairs"] == 2
    print("RE51", result)
    for key, wave, rate, band in runs(voice, reed):
        r = meter.read(wave, rate, rate//4, band=band)
        ok = meter.periodic(wave, rate, rate//4, band=band)
        print(*key, r.state, r.last_hz, ok, r.minimum_db, r.change_db)


def starts(lab, render):
    meter = lab.inject(BrassMeter)
    raw = Path("build/luthier2/drive33/a").read_bytes()
    assert sha256(raw).hexdigest() == "1977b97e309569b35b74754acb1ba83c9f05a4b9b3b17a5cea5c9b40e70e2270"
    pitch = 440 * 2**(-9/12)
    for level, x in zip((.2, .8, .5, .35, .65), np.frombuffer(raw, "<f4").reshape(-1, 24000), strict=True):
        target = meter.attack(x, 48000, pitch, 2000)
        for row in targets()["brazz"]:
            if row["level"] == level:
                assert target.onset_ms == row["onset_ms"] and list(target.registers) == row["registers"]
                assert abs(target.high_fraction - row["high_fraction"]) < 1e-12
        y = render(level, pitch, 48000, 24000)
        assert np.array_equal(y, render(level, pitch, 48000, 24000))
        r = meter.attack(y, 48000, pitch, 2000)
        valid = register_ok(list(r.registers)) and register_ok(list(target.registers))
        aligned = sum(a == b for a,b in zip(target.registers[:5], r.registers[:5]))
        print("RE37", level, target.onset_ms, target.high_fraction, r.onset_ms-target.onset_ms,
              r.high_fraction-target.high_fraction, aligned, valid)


def centroid(x):
    power = np.abs(np.fft.rfft(x))**2
    return np.average(np.fft.rfftfreq(len(x), 1/48000), weights=power)


def releases(lab, receiver=None):
    attack, bridge = map(lab.inject, (BridgeAttack, BridgeTransfer))
    with taps() as archive:
        cases = [(n, level, n, n) for n,level in [(96,1.),(144,1.3),(120,1.15),(168,1.45)]]
        for frame, level, sample in zip((240,324),(1.,1.3),archive["harp"], strict=True):
            events = bridge.events(sample[:,3:].T)
            assert events == (frame, frame)
            y = bridge.response(archive["kernel"], sample[:,:2].T)
            assert relative(y,sample[:,2]) < 1e-8
            assert relative(np.r_[0.,y[:-1]],sample[:,2]) > 1e-4
            cases.append((frame, level, *events))
        kernel = archive["kernel"][0]
    t = np.arange(960)/48000
    w = np.sqrt((2*np.pi*220)**2-25**2)
    green = np.exp(-25*t)*(np.cos(w*t)-25/w*np.sin(w*t))/(.02*48000)
    for n, level, wood, nail in cases:
        pull = np.zeros(960)
        pull[:n] = level*np.sin(np.pi*np.arange(n)/n)
        hz = []
        for use_board, use_nail in ((False,False),(True,False),(False,True),(True,True)):
            pulses = ()
            exact = pull.copy()
            if use_board:
                pulses += (ForcePulse(wood,24,-.0001),)
                exact[wood:wood+24] -= .2
            if use_nail:
                pulses += (ForcePulse(nail,2,.00004),)
                exact[nail:nail+2] += .96
            base = attack.trace(BridgeMode(.02,220,25), 48000, pull, pulses)
            assert abs(base.impulse_ns - (pull.sum()/48000 - .0001*use_board + .00004*use_nail)) < 1e-10
            if receiver:
                measured = centroid(receiver(bridge,kernel,base.force_n))
                target = centroid(np.convolve(kernel, exact)[:960])
            else:
                measured = base.centroid_hz
                target = centroid(np.convolve(green, exact)[:960])
            print("contact", n, use_board, use_nail, base.impulse_ns, measured, measured-target)
            assert abs(measured-target) <= .01
            hz.append(measured)
        print("RE47", n, hz[0], *np.subtract(hz[1:], hz[0]))


def baseline():
    lab = get_injector(Lab())
    branches(lab)
    starts(lab,lab.inject(BrassVoices).hybrid)
    releases(lab)


if __name__ == '__main__':
    baseline()
