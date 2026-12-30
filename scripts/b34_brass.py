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


if __name__ == '__main__':
    {'capture':capture, 'baseline':baseline}[sys.argv[1]]()
