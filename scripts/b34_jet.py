"""Paired RE52 replay and RE53 independent calibration on development attacks."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import subprocess
import sys

import numpy as np
from pyiv import get_injector

from acceptance import jetquality
from acceptance.config import AcceptanceConfig
from submediant.pressure_analysis import CurvatureSeparator


BASE = '7631e21c5c0b576fa727ff8029b8504da777eab808daa5764146024a72e580e3'
KEYS = tuple(product((0, 100), (17, 29), (8, 32)))


def controls(quality):
    clear = adverse = lag_error = pitch_error = 0
    for role, x, y, lag, truth in jetquality.controls((41, 53)):
        q = quality.assess(x, y)
        if role == 'clear':
            assert q.accepted
            clear += 1
            lag_error = max(lag_error, abs(q.reading.frames-lag))
            pitch_error = max(pitch_error, *abs(np.array(q.reading.carrier_hz)-truth))
        else:
            assert not q.accepted
            adverse += 1
            assert {'weak': q.weak, 'periodic': q.repeated, 'double': q.mixed,
                    'edge': q.lag_edge, 'outside': q.pitch_edge}[role]
    assert (clear,adverse,lag_error)==(12,60,0) and pitch_error<20
    print('controls', clear, adverse, lag_error, pitch_error)


def archived():
    return subprocess.check_output(['git','show','4a078b7:scripts/b33_air.py'])


def baseline(root, quality):
    root.mkdir(parents=True, exist_ok=False)
    driver = root/'b33_air.py'
    driver.write_bytes(archived())
    from runpy import run_path
    run_path(str(driver))['jet'](root, quality)
    assert sha256((root/'host/observations.json').read_bytes()).hexdigest()==BASE


def calibration(root, face):
    assert face in (4,6)
    original = (root/'capture.sh').read_text()
    source = (original.replace('ec_+4',f'ec_+{face}').replace('ec_+5',f'ec_+{face+1}')
              .replace('{-1,48,176}', '{-1,48,176,-48,-176}')
              .replace('calls==frame ? 0.1 : 0.',
                       'frame!=-1 && calls==std::abs(frame) ? (frame<0 ? -.1 : .1) : 0.')
              .replace('g++ -std=c++17', '''sed -i 's/cutoff=6[*]width/cutoff=8*width/' "$out/host.cc"
g++ -std=c++17'''))
    out = root/f'face{face}'
    script = root/f'calibrate{face}.sh'
    script.write_text(source)
    subprocess.run(['bash',script,out,root/'keys'],check=True)


def bracket(difference):
    peaks = []
    for n in (96,192):
        magnitude = abs(difference[:n+1])
        assert len(magnitude) == n+1
        peak = int(magnitude.argmax())
        if magnitude[peak] == 0 or np.sum(magnitude == magnitude[peak]) != 1:
            peak = -1
        peaks.append(peak)
    return peaks


def analyze(root, quality, separator):
    path = root/'host/observations.json'
    assert sha256(path.read_bytes()).hexdigest()==BASE
    base = json.loads(path.read_bytes())
    records = {f: json.loads((root/f'face{f}/observations.json').read_bytes()) for f in (4,6)}
    assert len(base)==24 and all(len(rows)==40 for rows in records.values())
    coverage = {key:0 for key in product((0,100),(8,32))}
    error = 0.
    for i,key in enumerate(KEYS):
        central = {}
        resolved = True
        for face, rows in records.items():
            observations = []
            for j,row in enumerate(rows[5*i:5*i+5]):
                assert tuple(row[:3]) == key
                data = np.array(row[9])
                jet, host = np.array(row[12:]).T
                assert data.shape == (384,3) and host.shape == (384,)
                if face==4 and j<3:
                    original = base[3*i+j]
                    assert original[:3]==row[:3] and original[8]==row[8]
                    np.testing.assert_array_equal(data[:288],original[9])
                    np.testing.assert_array_equal(row[12:300],original[12:])
                pressure = np.vstack(([0.,0.],data[:,:2]))
                waves = separator.separate(pressure,data[:,2],1.18*349.5/row[8])
                incoming = waves.incoming_pa
                error = max(error,float(max(abs(incoming-host))))
                assert error < 1e-10
                np.testing.assert_array_equal(jet,np.array(records[4][5*i+j][12:])[:,0])
                observations.append((jet,incoming))
            x,y = observations[0]
            if face==6:
                q = quality.assess(x[:288],y[:288])
                print('reading',key,q)
            for j,start in enumerate((48,176),1):
                signals = []
                for side,idx in ((1,j),(-1,j+2)):
                    v,p = observations[idx]
                    np.testing.assert_array_equal(v[:start],x[:start])
                    np.testing.assert_array_equal(p[:start],y[:start])
                    assert abs(v[start]-x[start]-.1*side) < 1e-12
                    signals.append(p[start:]-y[start:])
                plus,minus = signals
                peaks = [bracket(signal) for signal in (plus,minus,(plus-minus)/2)]
                print('peaks',key,face,start,peaks)
                resolved &= (all(0 < lag < bound for pair in peaks
                                 for lag,bound in zip(pair,(96,192),strict=True))
                             and np.ptp(peaks)<=1)
                central[face,start] = np.array(peaks[2])
        directional = all(np.all((diff>=1)&(diff<=3)) for diff in
                          (central[4,t]-central[6,t] for t in (48,176)))
        lags = [q.reading.frames,central[6,48][-1],central[6,176][-1]]
        supported = min(lags)>0 and max(lags)<32 and np.ptp(lags)<=1
        usable = q.accepted and resolved and directional and supported
        coverage[key[0],key[2]] += int(usable)
        print('gates',key,bool(resolved),directional,bool(supported),bool(usable))
    print('separator_max_pa',error,'coverage',coverage,'pass',all(coverage.values()))


if __name__ == '__main__':
    inject = get_injector(AcceptanceConfig()).inject
    reader = inject(jetquality.JetqualityActions)
    controls(reader)
    path = Path(sys.argv[1])
    mode = sys.argv[2]
    if mode == 'baseline':
        baseline(path,reader)
    elif mode in ('trial','audit'):
        if mode == 'trial':
            for face in (4,6):
                calibration(path,face)
        analyze(path, reader, inject(CurvatureSeparator))
    else:
        raise ValueError('Choose baseline, trial or audit')
