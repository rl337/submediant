"""Replay batch 33 against the single pinned Brazz voice attack host."""
from hashlib import sha256
from pathlib import Path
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


def releases(lab, receiver=None, port=0):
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
        kernel = archive["kernel"][port]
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


class Stepped(VentTransfer):
    """Scattering at the vent and area change, pressure reflection at the bell."""
    def response(self, guide, hz):
        cell = self.speed / guide.rate
        pipe = guide.pipe
        count = round(pipe.length_m / cell)
        first = round(pipe.position_m / cell) + 1
        q = np.exp(-2j*np.pi*hz/guide.rate)
        step = np.exp(-.04*cell)*q
        through = step**(count-first)
        end = -.98*through**2
        load = 2.25*(1-end)/(1+end)
        if guide.opening:
            pole = np.exp(-self.speed*guide.opening*(pipe.hole_m/pipe.radius_m)**2 /
                          (2*guide.rate*(pipe.chimney_m+1.5*pipe.hole_m)))
            pole_term = pole*(1-q)
            pressure = 2*pole_term/((1+load)*pole_term + 2*(1-pole))
        else:
            pressure = 2/(1+load)
        return (step**(2*first)*(pressure-1),
                step**first*pressure*through*.02/(1+end))


class RetryLab(Lab):
    def get_vent_transfer_class(self):
        return Stepped


def qualify(load):
    # Independent pressure and volume flow chain, normalized to one Pa at the outlet.
    f = np.arange(200, 4501)/10
    cell = load.speed / 48000
    first = round(2.8/3/cell)+1
    second = round(2.8/cell)-first
    phase = .04*cell + 2j*np.pi*f/48000
    def propagate(p,u,cells,area):
        c,s = np.cosh(phase*cells),np.sinh(phase*cells)
        return (p*c + u*s/area, u*c + area*p*s)
    for opening in (0., .5):
        guide = VentGuide(cylinder(), 48000, opening, .9997247107409202, .37)
        p,u = propagate(1, 2.25*99, second, 2.25)
        if opening:
            inverse = np.exp(cell*opening*(.004/.00695)**2/(2*(.006+1.5*.004)))
            u += p*2*(inverse-1)/(1-np.exp(-2j*np.pi*f/48000))
        p,u = propagate(p,u,first,1.)
        reflected, radiated = load.response(guide,f)
        error = max(abs(reflected-(p-u)/(p+u)).max(), abs(radiated-2/(p+u)).max())
        impedance = abs(p/u)
        peaks = find_peaks(impedance, height=2)[0]
        print("load",opening, error, abs(reflected).max(), f[peaks], impedance[peaks])
        assert error <= 1e-9 and abs(reflected).max() <= 1
        assert len(peaks) >= 2 and 1200*np.log2(f[peaks[-1]]/f[peaks[0]]) >= 700


def colored(lab, diode):
    voice, shelf, low = map(lab.inject, (BrassVoices, BellShelf, DiodeLowpass))
    def render(level, pitch, rate, frames):
        # Recover the unchanged pre-saturator tap from the zero-drive render.
        fixed = voice.hybrid(0., pitch, rate, frames)
        assert np.max(abs(fixed)) < 1.
        tap = np.arctanh(fixed)
        assert np.max(abs(np.tanh((1+level)*tap)-voice.hybrid(level,pitch,rate,frames))) < 1e-12
        horn = shelf.radiate(tap, .56)
        return low.filter(horn, rate, 3800., .65+11.5*.26**2, level) if diode else horn
    return render


def candidate():
    lab = get_injector(RetryLab())
    qualify(lab.inject(VentTransfer))
    branches(lab)
    starts(lab, colored(lab,False))
    starts(lab, colored(lab,True))
    releases(lab, lambda bridge,kernel,x: bridge.response(kernel[None,:],x[None,:]))


if __name__ == '__main__':
    if sys.argv[1] == "explore":
        releases(get_injector(Lab()), lambda bridge,kernel,x: bridge.response(kernel[None,:],x[None,:]), port=1)
    elif sys.argv[1] == "baseline":
        baseline()
    elif sys.argv[1] == "candidate":
        candidate()
    else:
        raise ValueError("Expected baseline or candidate")
