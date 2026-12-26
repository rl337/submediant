import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.special import jv
from pyiv import get_injector
from submediant.brass_attack import BrassAttackConfig, BrassMeter
from submediant.wind_excitation import WindExcitationConfig


class Root(BrassAttackConfig, WindExcitationConfig):
    pass


def capture():
    meter = get_injector(Root()).inject(BrassMeter)
    f = 440*2**(-9/12)
    for multiple, label in enumerate(('intended','octave','twelfth'),1):
        tone = np.sin(2*np.pi*f*multiple*np.arange(24000)/48000)
        tone[:1200] = 0
        read = meter.attack(tone, 48000, f, 2000)
        assert read.registers == ('quiet',)+(label,)*19 and read.onset_ms == 25
        assert read.high_fraction < 1e-7
    angle = np.arange(1024)*2*np.pi/1024
    assert np.allclose(meter.cycle(np.sin(angle)+.1*np.cos(2*angle)), (256,.1))
    data = dict(cycles=[])
    for pa in (100,2000,4000):
        ratios = []
        for x in (0,.5,1,2):
            sigma = 2*np.pi*500*pa*x/343**3
            ratio = float(jv(2,2*sigma)/(2*jv(1,sigma))) if x else 0.
            data['cycles'].append(dict(pa=pa,x=x,crest=256-sigma*1024/(2*np.pi),ratio=ratio))
            ratios.append(ratio)
        bright = np.sin(angle)+ratios[-1]*np.sin(2*angle)
        for signal in (bright,np.sin(angle)):
            measured = meter.cycle(signal)[1]
            assert all(abs(measured-r)>1e-4 for r in ratios[1:3])
    folder = Path('build/luthier2/starts')
    for name, levels, dtype, channels in [('openhorn',[64,96,80],'<f8',2),('brazz',[.2,.8,.5],'<f4',1)]:
        raw = (folder/name).with_suffix('.raw').read_bytes()
        assert raw == (folder/name).with_suffix('.repeat').read_bytes()
        rows = []
        for level, pair in zip(levels,np.frombuffer(raw,dtype).reshape(3,24000,channels)):
            row = dict(level=level, sha256=sha256(pair.tobytes()).hexdigest(),
                       **asdict(meter.attack(pair[:,0],48000,f,2000)))
            if channels == 2:
                row['pressure_pa'] = float(pair[-6000:,1].mean())
            rows.append(row)
        data[name] = rows
    a,b,h = [r['pressure_pa'] for r in data['openhorn']]
    assert 0 < a < h < b
    Path('tests/fixtures/wind/brass-starts.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


capture()
