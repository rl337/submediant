"""One-off measurements. Use the batch 33 driver at the revision in the report."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import subprocess
import sys
import numpy as np
from pyiv import get_injector
from prev import (BrassMeter, BrassVoices, BellShelf, DiodeLowpass, GuideBreath,
                  RegisterMeter, RetryLab, VentGuide, VentTransfer, branches, colored,
                  cylinder, qualify, register_ok, starts)

ROOT = Path('build/luthier2/brass34')
BRAZZ = Path('build/luthier2/starts/brazz')
PITCH = 440*2**(-9/12)
LEVELS = (.2, .8, .5, .35, .65, .28, .71)
LAB = get_injector(RetryLab())


def capture():
    original = (BRAZZ/'br_engine.h').read_text()
    assert sha256(original.encode()).hexdigest() == 'dbb51dfe1b329230ede3dbba39dfe8d01c8115669ec5fdf7977058509307b316'
    assert sha256((BRAZZ/'br_params.h').read_bytes()).hexdigest() == '57fc59340c70ae7cf61460f834f55b370be87961123872d069d22a73ccbab4bb'
    host = (Path('build/luthier2/drive33')/'host.cpp').read_text().replace('0.65f}', '0.65f, 0.28f, 0.71f}')
    for probes in (False, True):
        folder = ROOT/('tapped' if probes else 'plain')
        folder.mkdir(exist_ok=True)
        header = original
        if probes:
            anchor = 'const float outSample = filtOut * aEnv * velAmp * 0.58f;'
            assert header.count(anchor) == 1
            header = header.replace(anchor, anchor + """
            const float taps[] = {horn, diodeHz, diodeQ, filtOut, aEnv * velAmp * 0.58f * panL};
            fwrite(taps,sizeof(float),5,stderr);""")
        (folder/'br_engine.h').write_text(header)
        (folder/'host.cpp').write_text(host)
        subprocess.run(['g++','-std=c++17','-O2','-ffp-contract=off','-I'+str(BRAZZ),
                        str(folder/'host.cpp'),'-o',str(folder/'host')],check=True)
        first, second = [subprocess.run([folder/'host'],capture_output=True,check=True) for _ in range(2)]
        assert first.stdout == second.stdout and first.stderr == second.stderr
        assert first.stdout[:480000] == Path('build/luthier2/drive33/a').read_bytes()
        for name,data in [('output',first.stdout), ('taps',first.stderr)]:
            (folder/name).write_bytes(data)
            print(folder,name,len(data),sha256(data).hexdigest())
    assert (ROOT/'plain/output').read_bytes() == (ROOT/'tapped/output').read_bytes()


def rows():
    targets = np.fromfile(ROOT/'tapped/output','<f4').reshape(7,24000)
    taps = np.fromfile(ROOT/'tapped/taps','<f4').reshape(7,24000,5)
    for level, target, table in zip(LEVELS, targets, taps, strict=True):
        horn, cutoff, q, filtered, gain = table.T.astype(float)
        assert np.isfinite(table).all() and np.all(q == q[0])
        assert np.all(np.ptp(cutoff.reshape(-1,48),axis=1)==0) and np.ptp(cutoff)>0
        assert np.max(abs(filtered*gain-target)) < 1e-6
        yield level, target, horn, cutoff[::48], q[0], filtered, gain


def compare(name, level, target, signal):
    meter = LAB.inject(BrassMeter)
    a,b = (meter.attack(x,48000,PITCH,2000) for x in (target,signal))
    valid = all(register_ok(list(r.registers)) for r in (a,b))
    aligned = sum(x==y for x,y in zip(a.registers[:5], b.registers[:5]))
    onset = b.onset_ms-a.onset_ms
    error = b.high_fraction-a.high_fraction
    print(name,level,a.onset_ms,a.high_fraction,onset,error,aligned,valid)
    return abs(onset)<=10 and abs(error)<=.05 and aligned>=4 and valid


def baseline():
    qualify(LAB.inject(VentTransfer))
    branches(LAB)
    starts(LAB,colored(LAB,True))
    for level, target, horn, cutoff, q, filtered, gain in rows():
        print('taps',level,cutoff.min(),cutoff.max(),q)
        compare('RE37-fixed',level,target,colored(LAB,True)(level,PITCH,48000,24000))



def continuation():
    voice = LAB.inject(GuideBreath)
    meter = LAB.inject(RegisterMeter)
    starts = {}
    pairs = []
    groups = {}
    for lip, vent, pressure in product((50,95,145), (0.,.5), (2400,4600,7800)):
        guide = VentGuide(cylinder(),48000,vent,.9997247107409202,.37)
        steady = voice.blow(guide,pressure,lip,72000)
        hz = []
        for start in (lip,50,145):
            tuning = np.r_[np.full(12000,start), np.linspace(start,lip,12000,endpoint=False),
                           np.full(48000,lip)]
            wave = voice.follow(guide,pressure,tuning)
            if start == lip:
                assert np.max(abs(wave-steady)) < 1e-9
            prefix = starts.setdefault((start,vent,pressure), wave[:12000])
            assert np.max(abs(prefix-wave[:12000])) < 1e-8
            measured = meter.read(wave,48000,12000,band=(20.,450.))
            ok = [meter.periodic(x,48000,12000,band=(20.,450.)) for x in (wave,wave[-48000:])]
            print('path',lip,vent,pressure,start,*ok,measured.last_hz,
                  measured.minimum_db,measured.change_db)
            hz.append(measured.last_hz if all(ok) else 0.)
        retained = [v for v in hz[1:] if v]
        groups.setdefault((lip,vent),[]).extend(retained)
        spread = 1200*np.log2(max(retained)/min(retained)) if len(retained)==2 else None
        pairs.append(spread is not None and spread>=700)
        print('RE54',lip,vent,pressure,*hz,spread)
    for key, hz in groups.items():
        print('supply',*key,len(hz),1200*np.log2(max(hz)/min(hz)) if hz else None)
    print('RE54 pairs',sum(pairs))



def attack():
    diode, shelf, voice = map(LAB.inject, (DiodeLowpass,BellShelf,BrassVoices))
    success=[]
    for level, target, horn, cutoff, q, filtered, gain in rows():
        fixed = np.full_like(cutoff,3800.)
        def apply(x,schedule,mix=True):
            gains = dict(low_gain=.74,band_gain=.52) if mix else {}
            return diode.modulated(x,48000,schedule,48,float(q),level,**gains)
        matched = apply(horn,cutoff)
        def relative(x): return np.linalg.norm(x-filtered)/np.linalg.norm(filtered)
        quiet = relative(apply(horn,fixed))
        error = relative(matched)
        print('tapped',level,error,quiet,relative(apply(horn,cutoff,False)))
        assert error < 1e-5 and quiet > .01
        compare('host-replay',level,target,matched*gain)
        dry = np.arctanh(voice.hybrid(0.,PITCH,48000,24000))
        native = shelf.radiate(dry,.56)
        np.testing.assert_array_equal(diode.modulated(native,48000,fixed,48,.65+11.5*.26**2,level),colored(LAB,True)(level,PITCH,48000,24000))
        compare('fixed-mix',level,target,apply(native,fixed))
        compare('moving-LP',level,target,apply(native,cutoff,False))
        candidate = apply(native,cutoff)
        np.testing.assert_array_equal(candidate,apply(native,cutoff))
        success.append(compare('RE58',level,target,candidate))
    print('RE58 passed',sum(success))


if __name__ == '__main__':
    {'capture':capture, 'baseline':baseline, 'continuation':continuation, 'attack':attack}[sys.argv[1]]()
